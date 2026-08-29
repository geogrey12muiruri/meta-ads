"""Serialize Meta Ads MCP tool arguments.

Meta's Ads MCP rejects nested objects for several fields and expects JSON strings
instead (e.g. ``targeting`` must be ``'{"geo_locations":...}'``, not a dict).
"""

from __future__ import annotations

import json
from typing import Any

from .campaigns import normalize_special_ad_categories

# Tool argument keys that must be sent as JSON strings to Ads MCP.
MCP_JSON_STRING_FIELDS: frozenset[str] = frozenset(
    {
        "targeting",
        "promoted_object",
        "budget_schedule_specs",
        "adlabels",
        "special_ad_categories",
    }
)


def serialize_mcp_json_value(value: Any, *, default: str = "{}") -> str:
    """Encode a Python value as a JSON string for Ads MCP tool arguments."""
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


def deserialize_mcp_json_dict(value: Any) -> dict[str, Any]:
    """Decode an MCP JSON-string field (or dict) into a Python dict."""
    if isinstance(value, dict):
        return value
    if isinstance(value, str):
        try:
            parsed = json.loads(value)
            return parsed if isinstance(parsed, dict) else {}
        except json.JSONDecodeError:
            return {}
    return {}


def serialize_mcp_tool_arguments(arguments: dict[str, Any]) -> dict[str, Any]:
    """Return a copy of tool arguments with known complex fields JSON-stringified."""
    prepared = dict(arguments)
    for key in MCP_JSON_STRING_FIELDS:
        if key not in prepared:
            continue
        if key == "special_ad_categories":
            prepared[key] = normalize_special_ad_categories(prepared[key])
        else:
            prepared[key] = serialize_mcp_json_value(prepared[key])
    return prepared


# Backward-compatible aliases (prefer the serialize_/deserialize_ names above).
mcp_json = serialize_mcp_json_value
parse_mcp_json = deserialize_mcp_json_dict
prepare_mcp_arguments = serialize_mcp_tool_arguments
