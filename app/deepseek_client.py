import os
from typing import Any, Dict, List
from openai import OpenAI


def build_system_prompt(taxonomy: List[Dict[str, Any]], subject: str | None) -> str:
    names = ", ".join([c["name"] for c in taxonomy])
    highlights = ", ".join([c["name"] for c in taxonomy if c.get("highlight")])
    base = (
        "你是学习笔记整理助手。严格只输出JSON，顶层键为 categories 与 summary。"
        "categories 为数组，元素包含 name、highlight、items；items 为该类的条目列表。"
        "所有条目都需包含 is_key(boolean) 与 confidence(0~1)。"
        "分类名称使用传入的 taxonomy，未匹配内容归入 '其他' 类。"
    )
    guide = (
        f"分类列表：{names}。高亮类：{highlights if highlights else '无'}。"
        "各类建议字段："
        "知识点:{title,bullets}; 例题:{problem,steps,result}; 公式与定理:{expression,conditions}; "
        "方法技巧:{technique,steps}; 易错点:{point,reason}; 概念辨析:{concept_a,concept_b,diff}; "
        "课后题:{index,source}; 术语表:{term,definition}; 其他:{title,bullets}."
    )
    extra = f"学科：{subject}" if subject else ""
    return " ".join([base, guide, extra]).strip()


def call_deepseek(text: str, taxonomy: List[Dict[str, Any]], subject: str | None) -> str:
    key = os.environ.get("DEEPSEEK_API_KEY")
    if not key:
        raise RuntimeError("DEEPSEEK_API_KEY not set")
    client = OpenAI(api_key=key, base_url="https://api.deepseek.com")
    system_prompt = build_system_prompt(taxonomy, subject)
    try:
        resp = client.chat.completions.create(
            model=os.environ.get("MODEL", "deepseek-chat"),
            messages=[
                {"role": "system", "content": system_prompt + " 只输出一个合法的JSON对象，无任何解释或Markdown。"},
                {"role": "user", "content": text},
            ],
            stream=False,
            temperature=0,
        )
    except Exception as e:
        raise RuntimeError(f"DeepSeek call error: {e}")
    return resp.choices[0].message.content


def reformat_to_json(raw: str, taxonomy: List[Dict[str, Any]], subject: str | None) -> str:
    key = os.environ.get("DEEPSEEK_API_KEY")
    if not key:
        raise RuntimeError("DEEPSEEK_API_KEY not set")
    client = OpenAI(api_key=key, base_url="https://api.deepseek.com")
    names = ", ".join([c["name"] for c in taxonomy])
    sys = (
        "你是JSON修复器。把用户给出的文本转换为一个合法的JSON对象，顶层键只有 categories 与 summary。"
        "categories为数组，元素包含name、highlight(boolean)、items(list)，所有items条目包含is_key与confidence。"
        f"分类名称来自：{names}，未匹配归入'其他'。严格输出JSON，无任何解释或Markdown。"
    )
    try:
        resp = client.chat.completions.create(
            model=os.environ.get("MODEL", "deepseek-chat"),
            messages=[
                {"role": "system", "content": sys},
                {"role": "user", "content": raw},
            ],
            stream=False,
            temperature=0,
        )
    except Exception as e:
        raise RuntimeError(f"DeepSeek call error: {e}")
    return resp.choices[0].message.content
