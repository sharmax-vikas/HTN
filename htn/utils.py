from __future__ import annotations

import json
from typing import Any, Optional

import orjson


def pretty_json(data: Any) -> str:
    try:
        return orjson.dumps(data, option=orjson.OPT_INDENT_2).decode()
    except Exception:
        try:
            return json.dumps(data, indent=2, ensure_ascii=False)
        except Exception:
            return str(data)


def parse_json_maybe(text: str) -> Optional[dict]:
    # Try to parse strict JSON; fall back to extracting code block if needed
    for candidate in [text]:
        try:
            return orjson.loads(candidate)
        except Exception:
            pass
    # Try simple brace slicing
    start = text.find("{")
    end = text.rfind("}")
    if start != -1 and end != -1 and end > start:
        try:
            return orjson.loads(text[start : end + 1])
        except Exception:
            pass
    return None
