from __future__ import annotations
import json
import re
from typing import Any


def safe_json_loads(text: str) -> dict[str, Any]:
    """安全解析 JSON 字符串，兼容模型输出的非标准格式。"""
    try:
        clean_text = text.strip()
        clean_text = re.sub(r"//.*?$|/\*.*?\*/", "", clean_text, flags=re.S | re.M)
        json_match = re.search(r"\{[\s\S]*\}", clean_text)
        if not json_match:
            raise ValueError("未找到有效的 JSON 块")
        json_str = json_match.group(0)

        # 常见修复：单引号->双引号、键名补引号、末尾多逗号
        json_str = re.sub(r"(?<!\\)'", '"', json_str)
        json_str = re.sub(r"([{,]\s*)(\w+)(\s*:)", r'\1"\2"\3', json_str)
        json_str = re.sub(r",\s*}", "}", json_str)
        json_str = re.sub(r",\s*]", "]", json_str)

        return json.loads(json_str)
    except Exception as e:
        return {
            "next_agent": "summary_agent",
            "manager_advice": f"JSON解析失败：{type(e).__name__}: {e}",
            "error": f"JSON解析失败：{type(e).__name__}: {e}",
        }
