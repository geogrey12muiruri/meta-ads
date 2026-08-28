"""Map Meta Ads MCP campaign payloads to Ad Assistant API shapes."""

from __future__ import annotations

from typing import Any


STATUS_MAP = {
    "ACTIVE": "active",
    "PAUSED": "paused",
    "DELETED": "completed",
    "ARCHIVED": "completed",
    "CAMPAIGN_PAUSED": "paused",
    "WITH_ISSUES": "active",
}

OBJECTIVE_MAP = {
    "OUTCOME_LEADS": "lead_generation",
    "LEAD_GENERATION": "lead_generation",
    "OUTCOME_SALES": "conversions",
    "CONVERSIONS": "conversions",
    "OUTCOME_TRAFFIC": "traffic",
    "LINK_CLICKS": "traffic",
    "OUTCOME_AWARENESS": "awareness",
    "BRAND_AWARENESS": "awareness",
    "REACH": "awareness",
}


def map_status(raw: str | None) -> str:
    if not raw:
        return "draft"
    return STATUS_MAP.get(raw.upper(), raw.lower())


def map_objective(raw: str | None) -> str:
    if not raw:
        return "conversions"
    return OBJECTIVE_MAP.get(raw.upper(), "conversions")


def _to_float(value: Any, default: float = 0.0) -> float:
    try:
        if value is None or value == "":
            return default
        return float(value)
    except (TypeError, ValueError):
        return default


def _budget_to_major(cents_or_minor: Any) -> float:
    """Meta often returns budgets in the account's smallest currency unit."""
    amount = _to_float(cents_or_minor)
    if amount >= 100:
        return amount / 100.0
    return amount


def normalize_campaign(raw: dict[str, Any]) -> dict[str, Any]:
    spend = _to_float(raw.get("spend"))
    results = int(_to_float(raw.get("results") or raw.get("conversions") or 0))
    if results == 0 and isinstance(raw.get("actions"), list):
        for action in raw["actions"]:
            if action.get("action_type") in {"purchase", "offsite_conversion.fb_pixel_purchase"}:
                results = int(_to_float(action.get("value")))
                break

    cost_per = spend / results if results else 0.0
    roas = _to_float(raw.get("roas") or raw.get("purchase_roas"))
    if not roas and isinstance(raw.get("purchase_roas"), list) and raw["purchase_roas"]:
        roas = _to_float(raw["purchase_roas"][0].get("value"))

    daily = raw.get("daily_budget") or raw.get("lifetime_budget") or 0

    return {
        "id": str(raw.get("id", "")),
        "name": raw.get("name") or "Untitled",
        "status": map_status(raw.get("status") or raw.get("effective_status")),
        "objective": map_objective(raw.get("objective")),
        "spend": spend,
        "results": results,
        "costPerResult": round(cost_per, 2),
        "roas": round(roas, 2),
        "trend": "flat",
        "trendPercent": 0,
        "dailyBudget": _budget_to_major(daily),
        "startDate": (raw.get("start_time") or raw.get("startDate") or "")[:10],
        "endDate": (raw.get("stop_time") or raw.get("endDate") or None),
    }


def extract_entity_list(payload: Any) -> list[dict[str, Any]]:
    if payload is None:
        return []
    if isinstance(payload, list):
        return [p for p in payload if isinstance(p, dict)]
    if isinstance(payload, dict):
        for key in ("data", "campaigns", "entities", "items"):
            if isinstance(payload.get(key), list):
                return [p for p in payload[key] if isinstance(p, dict)]
        if "id" in payload:
            return [payload]
    return []
