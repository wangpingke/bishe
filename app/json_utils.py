import json
import re
from typing import Any


def try_parse_json_strict(s: str) -> Any:
    return json.loads(s)


def repair_json(s: str) -> Any:
    t = s.strip()
    t = re.sub(r"```+json", "", t, flags=re.IGNORECASE)
    t = re.sub(r"```+", "", t)
    start = t.find("{")
    end = t.rfind("}")
    if start == -1 or end == -1 or end <= start:
        raise ValueError("no_json_object_found")
    trimmed = t[start : end + 1]
    fixed = trimmed
    fixed = fixed.replace("\r\n", "\n")
    fixed = re.sub(r"\\'", "'", fixed)
    fixed = re.sub(r"'", '"', fixed)
    fixed = re.sub(r",\s*([}\]])", r"\1", fixed)
    fixed = re.sub(r'\\(?!["\\/bfnrtu])', '', fixed)
    return json.loads(fixed)
