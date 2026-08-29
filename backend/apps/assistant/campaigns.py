"""Normalize Meta Ads MCP campaign arguments."""

from __future__ import annotations

import json
from typing import Any

_NO_SPECIAL = frozenset({"", "none", "no", "no special", "normal", "[]"})


def normalize_special_ad_categories(value: Any) -> str:
    """Meta Ads MCP expects special_ad_categories as a JSON string, not an array."""
    if value is None:
        return "[]"

    if isinstance(value, str):
        raw = value.strip()
        if raw.lower() in _NO_SPECIAL:
            return "[]"
        if raw.startswith("["):
            try:
                parsed = json.loads(raw)
            except json.JSONDecodeError:
                return json.dumps([raw.upper()])
            return json.dumps(_clean_category_list(parsed))
        return json.dumps([raw.upper()])

    if isinstance(value, list):
        return json.dumps(_clean_category_list(value))

    return "[]"


def _clean_category_list(items: list[Any]) -> list[str]:
    cleaned: list[str] = []
    for item in items:
        token = str(item).strip().upper()
        if not token or token in {"NONE", "NO", "NO SPECIAL", "NORMAL"}:
            continue
        if token not in cleaned:
            cleaned.append(token)
    return cleaned
