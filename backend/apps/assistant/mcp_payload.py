"""Serialize complex values for Meta Ads MCP tool calls."""

from __future__ import annotations

import json
from typing import Any


def mcp_json(value: Any, *, default: str = "{}") -> str:
    """Meta Ads MCP expects several fields as JSON strings, not objects."""
    if value is None:
        return default
    if isinstance(value, str):
        raw = value.strip()
        if not raw:
            return default
        try:
            json.loads(raw)
            return raw
        except json.JSONDecodeError:
            return json.dumps(value)
    return json.dumps(value)


def parse_mcp_json(value: Any) -> dict[str, Any]:
    if isinstance(value, dict):
        return value
    if isinstance(value, str):
        try:
            parsed = json.loads(value)
            return parsed if isinstance(parsed, dict) else {}
        except json.JSONDecodeError:
            return {}
    return {}


def prepare_mcp_arguments(arguments: dict[str, Any]) -> dict[str, Any]:
    """Convert known complex MCP fields to JSON strings."""
    prepared = dict(arguments)
    for key in ("targeting", "promoted_object", "budget_schedule_specs", "adlabels"):
        if key in prepared:
            prepared[key] = mcp_json(prepared[key])
    if "special_ad_categories" in prepared:
        from .campaigns import normalize_special_ad_categories

        prepared["special_ad_categories"] = normalize_special_ad_categories(
            prepared["special_ad_categories"]
        )
    return prepared
