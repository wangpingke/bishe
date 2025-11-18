import os
import uuid
from typing import Any, Dict
from fastapi import FastAPI, UploadFile, File, Form, HTTPException
from fastapi.responses import StreamingResponse, JSONResponse, Response, FileResponse
from fastapi.staticfiles import StaticFiles
from .schemas import Taxonomy, TaxonomyItem, ImportResponse, OrganizeRequest, OrganizeResult, ExportRequest
from .taxonomy import default_taxonomy
from .deepseek_client import call_deepseek, reformat_to_json
from .json_utils import try_parse_json_strict, repair_json
from .word_export import export_docx


app = FastAPI()


NOTES: Dict[str, str] = {}
RESULTS: Dict[str, Dict[str, Any]] = {}
CURRENT_TAXONOMY: Taxonomy = default_taxonomy()


@app.get("/taxonomy")
def get_taxonomy():
    return CURRENT_TAXONOMY.model_dump()


@app.post("/taxonomy")
def set_taxonomy(taxonomy: Taxonomy):
    global CURRENT_TAXONOMY
    CURRENT_TAXONOMY = taxonomy
    return CURRENT_TAXONOMY.model_dump()


@app.post("/import", response_model=ImportResponse)
async def import_text(text: str = Form(None), file: UploadFile = File(None)):
    content = text
    if file is not None:
        if not file.filename.lower().endswith(".txt"):
            raise HTTPException(status_code=400, detail="仅支持TXT文件")
        b = await file.read()
        content = b.decode("utf-8", errors="ignore")
    if not content or not content.strip():
        raise HTTPException(status_code=400, detail="文本为空")
    note_id = str(uuid.uuid4())
    NOTES[note_id] = content
    return ImportResponse(note_id=note_id)


@app.post("/organize")
def organize(req: OrganizeRequest):
    if not req.text and not req.note_id:
        raise HTTPException(status_code=400, detail="必须提供 text 或 note_id")
    text = req.text or NOTES.get(req.note_id or "")
    if not text:
        raise HTTPException(status_code=404, detail="未找到笔记")
    tax = req.taxonomy or CURRENT_TAXONOMY
    taxonomy_payload = [c.model_dump() for c in tax.categories]
    try:
        raw = call_deepseek(text, taxonomy_payload, req.subject)
    except RuntimeError as e:
        raise HTTPException(status_code=503, detail=str(e))
    try:
        parsed = try_parse_json_strict(raw)
    except Exception:
        try:
            parsed = repair_json(raw)
        except Exception:
            try:
                reformatted = reformat_to_json(raw, taxonomy_payload, req.subject)
                parsed = try_parse_json_strict(reformatted)
            except Exception:
                raise HTTPException(status_code=422, detail="LLM输出非JSON，修复失败")
    if req.confidence_threshold > 0:
        for cat in parsed.get("categories", []):
            items = cat.get("items", [])
            cat["items"] = [x for x in items if float(x.get("confidence", 1.0)) >= req.confidence_threshold]
    rid = req.note_id or str(uuid.uuid4())
    RESULTS[rid] = parsed
    return JSONResponse(parsed)


@app.get("/result/{note_id}")
def get_result(note_id: str):
    r = RESULTS.get(note_id)
    if not r:
        raise HTTPException(status_code=404, detail="未找到整理结果")
    return JSONResponse(r)


@app.post("/export")
def export(req: ExportRequest):
    try:
        result = req.result.model_dump() if isinstance(req.result, OrganizeResult) else req.result
        if not result and req.note_id:
            result = RESULTS.get(req.note_id)
        if not result:
            raise HTTPException(status_code=404, detail="未找到可导出的结果")
        data = export_docx(result, title=req.title, columns=req.columns)
        return Response(content=data, media_type="application/vnd.openxmlformats-officedocument.wordprocessingml.document")
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"export_error: {e}")


@app.get("/")
def root_page():
    return FileResponse("frontend/index.html")


app.mount("/web", StaticFiles(directory="frontend", html=True), name="web")
