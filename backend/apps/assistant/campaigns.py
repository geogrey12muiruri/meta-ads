"""Normalize Meta Ads MCP campaign arguments."""

from __future__ import annotations

import json
from datetime import datetime, timedelta, timezone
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


def campaign_schedule(run_days: int) -> dict[str, str]:
    """Return MCP campaign start/stop timestamps for a fixed run length."""
    if run_days <= 0:
        return {}
    start = datetime.now(timezone.utc).replace(microsecond=0)
    stop = start + timedelta(days=run_days)
    return {
        "campaign_start_time": start.isoformat().replace("+00:00", "Z"),
        "campaign_stop_time": stop.isoformat().replace("+00:00", "Z"),
    }


def graph_campaign_schedule(run_days: int) -> dict[str, str]:
    """Marketing API campaign schedule fields (not MCP names)."""
    schedule = campaign_schedule(run_days)
    mapped: dict[str, str] = {}
    if schedule.get("campaign_start_time"):
        mapped["start_time"] = schedule["campaign_start_time"]
    if schedule.get("campaign_stop_time"):
        mapped["stop_time"] = schedule["campaign_stop_time"]
    return mapped
