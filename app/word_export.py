from io import BytesIO
from typing import Any, Dict, List
from docx import Document
from docx.shared import Pt, RGBColor


def _add_heading(doc: Document, text: str, level: int) -> None:
    h = doc.add_heading(text, level=level)
    run = h.runs[0] if h.runs else h.add_run("")
    run.font.size = Pt(14 if level == 1 else 12)


def _add_paragraph(doc: Document, text: str, red: bool) -> None:
    p = doc.add_paragraph(text)
    run = p.runs[0] if p.runs else p.add_run("")
    if red:
        run.font.color.rgb = RGBColor(255, 0, 0)


def export_docx(result: Dict[str, Any], title: str | None = None, columns: int = 1) -> bytes:
    def normalize(res: Dict[str, Any]) -> Dict[str, Any]:
        cats = res.get("categories") or []
        out_cats = []
        for c in cats:
            name = str(c.get("name", "分类"))
            highlight = bool(c.get("highlight", False))
            items = c.get("items") or []
            if not isinstance(items, list):
                items = [items]
            norm_items = []
            for it in items:
                if not isinstance(it, dict):
                    it = {"title": str(it), "is_key": False, "confidence": 1.0}
                it.setdefault("is_key", False)
                it.setdefault("confidence", 1.0)
                norm_items.append(it)
            out_cats.append({"name": name, "highlight": highlight, "items": norm_items})
        summary = res.get("summary") or {}
        summary.setdefault("重点", [])
        summary.setdefault("glossary", [])
        return {"categories": out_cats, "summary": summary}

    result = normalize(result)
    doc = Document()
    if title:
        _add_heading(doc, title, 0)
    for cat in result.get("categories", []):
        name = cat.get("name", "分类")
        highlight = bool(cat.get("highlight", False))
        _add_heading(doc, name, 1)
        for item in cat.get("items", []):
            is_key = bool(item.get("is_key", False)) or highlight
            if "title" in item:
                _add_heading(doc, str(item.get("title")), 2)
                for b in item.get("bullets", []) or []:
                    _add_paragraph(doc, str(b), is_key)
            elif "problem" in item:
                _add_heading(doc, str(item.get("problem")), 2)
                for step in item.get("steps", []) or []:
                    _add_paragraph(doc, str(step), is_key)
                if item.get("result"):
                    _add_paragraph(doc, str(item.get("result")), is_key)
            elif "expression" in item:
                _add_heading(doc, str(item.get("expression")), 2)
                if item.get("conditions"):
                    _add_paragraph(doc, str(item.get("conditions")), is_key)
            elif "technique" in item:
                _add_heading(doc, str(item.get("technique")), 2)
                for step in item.get("steps", []) or []:
                    _add_paragraph(doc, str(step), is_key)
            elif "point" in item:
                _add_heading(doc, str(item.get("point")), 2)
                if item.get("reason"):
                    _add_paragraph(doc, str(item.get("reason")), True)
            elif "concept_a" in item and "concept_b" in item:
                _add_heading(doc, f"{item.get('concept_a')} vs {item.get('concept_b')}", 2)
                if item.get("diff"):
                    _add_paragraph(doc, str(item.get("diff")), is_key)
            elif "term" in item:
                _add_heading(doc, str(item.get("term")), 2)
                if item.get("definition"):
                    _add_paragraph(doc, str(item.get("definition")), is_key)
            else:
                _add_heading(doc, "条目", 2)
                for v in item.values():
                    _add_paragraph(doc, str(v), is_key)
    summary = result.get("summary", {})
    glossary = summary.get("glossary") or []
    if glossary:
        _add_heading(doc, "术语表", 1)
        for g in glossary:
            term = g.get("term")
            definition = g.get("definition")
            if term:
                _add_heading(doc, str(term), 2)
            if definition:
                _add_paragraph(doc, str(definition), False)
    bio = BytesIO()
    doc.save(bio)
    return bio.getvalue()
