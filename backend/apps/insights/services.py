"""Dashboard metrics from Meta Marketing API insights."""

from __future__ import annotations

from typing import Any

from apps.accounts.models import MetaConnection
from apps.accounts.oauth import normalize_ad_account_id
from apps.campaigns.mappers import extract_entity_list
from apps.campaigns.services import CampaignServiceError
from apps.meta_graph import MetaGraphAuthError, MetaGraphClient, MetaGraphError

DATE_PRESET_BY_RANGE = {
    7: "last_7d",
    14: "last_14d",
    30: "last_30d",
}


def _to_float(value: Any) -> float:
    try:
        if value is None or value == "":
            return 0.0
        if isinstance(value, list) and value:
            return float(value[0].get("value", 0))
        return float(value)
    except (TypeError, ValueError):
        return 0.0


def _extract_purchases(item: dict[str, Any]) -> int:
    results = item.get("results")
    if results is not None:
        return int(_to_float(results))
    actions = item.get("actions") or []
    if isinstance(actions, list):
        for action in actions:
            if action.get("action_type") in {
                "purchase",
                "offsite_conversion.fb_pixel_purchase",
                "lead",
            }:
                return int(_to_float(action.get("value")))
    return 0


def aggregate_dashboard_metrics(entities: list[dict[str, Any]]) -> dict[str, Any]:
    spend = sum(_to_float(e.get("spend")) for e in entities)
    results = sum(_extract_purchases(e) for e in entities)
    cost_per = spend / results if results else 0.0

    roas_values = []
    for e in entities:
        roas = e.get("purchase_roas") or e.get("roas")
        value = _to_float(roas)
        if value:
            roas_values.append(value)
    roas = sum(roas_values) / len(roas_values) if roas_values else 0.0

    return {
        "spend": round(spend, 2),
        "results": results,
        "costPerResult": round(cost_per, 2),
        "roas": round(roas, 2),
    }


def get_dashboard_metrics(connection: MetaConnection, *, range_days: int = 7) -> dict[str, Any]:
    ad_account_id = normalize_ad_account_id(connection.ad_account_id)
    if not ad_account_id:
        raise CampaignServiceError("Ad account is not configured on this connection", status=400)
    if not connection.access_token:
        raise CampaignServiceError("Meta account is not connected", status=400)

    date_preset = DATE_PRESET_BY_RANGE.get(range_days, "last_7d")
    try:
        with MetaGraphClient(connection.access_token) as client:
            payload = client.get_insights(ad_account_id, date_preset=date_preset)
    except MetaGraphAuthError as exc:
        raise CampaignServiceError(str(exc), status=401) from exc
    except MetaGraphError as exc:
        raise CampaignServiceError(str(exc), status=502) from exc

    entities = extract_entity_list(payload)
    return aggregate_dashboard_metrics(entities)


def get_performance_series(
    connection: MetaConnection,
    *,
    range_days: int = 7,
) -> list[dict[str, Any]]:
    ad_account_id = normalize_ad_account_id(connection.ad_account_id)
    if not ad_account_id:
        raise CampaignServiceError("Ad account is not configured on this connection", status=400)
    if not connection.access_token:
        raise CampaignServiceError("Meta account is not connected", status=400)

    date_preset = DATE_PRESET_BY_RANGE.get(range_days, "last_7d")
    try:
        with MetaGraphClient(connection.access_token) as client:
            payload = client.get_insights(ad_account_id, date_preset=date_preset)
    except MetaGraphAuthError as exc:
        raise CampaignServiceError(str(exc), status=401) from exc
    except MetaGraphError as exc:
        raise CampaignServiceError(str(exc), status=502) from exc

    series = []
    for item in extract_entity_list(payload):
        series.append(
            {
                "date": item.get("date_start") or item.get("name") or "",
                "spend": round(_to_float(item.get("spend")), 2),
                "results": _extract_purchases(item),
            }
        )
    return series
