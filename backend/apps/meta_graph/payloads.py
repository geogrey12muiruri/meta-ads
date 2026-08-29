"""Build Marketing API payloads (objects, not MCP JSON-string fields)."""

from __future__ import annotations

from typing import Any

from apps.accounts.models import MetaConnection

from apps.assistant.campaigns import graph_campaign_schedule, normalize_special_ad_categories
from apps.meta_graph.bidding import infer_default_bid_amount
from apps.assistant.mcp_builder import require_fields
from apps.assistant.mcp_payload import deserialize_mcp_json_dict


def prepare_graph_targeting(targeting: dict[str, Any]) -> dict[str, Any]:
    """Strip fields that Graph ad set targeting rejects or handles differently."""
    cleaned = dict(targeting)
    cleaned.pop("targeting_automation", None)
    return cleaned


def _special_ad_categories_list(value: Any) -> list[str]:
    raw = normalize_special_ad_categories(value)
    import json

    parsed = json.loads(raw)
    return parsed if isinstance(parsed, list) else []


def build_graph_campaign_payload(arguments: dict[str, Any]) -> dict[str, Any]:
    """Marketing API campaign create payload for POST /act_<id>/campaigns."""
    require_fields(arguments, "campaign_name", "objective")

    lifetime_budget = arguments.get("lifetime_budget_cents")
    daily_budget = arguments.get("daily_budget_cents")
    run_days = int(arguments.get("run_days") or 0)
    if not lifetime_budget and daily_budget and run_days > 0:
        lifetime_budget = int(daily_budget) * run_days

    payload: dict[str, Any] = {
        "name": arguments["campaign_name"],
        "objective": arguments["objective"],
        "status": "PAUSED",
        "buying_type": "AUCTION",
        "special_ad_categories": _special_ad_categories_list(
            arguments.get("special_ad_categories")
        ),
    }
    payload.update(graph_campaign_schedule(run_days))

    if daily_budget and not lifetime_budget:
        payload["daily_budget"] = int(daily_budget)
    if lifetime_budget:
        payload["lifetime_budget"] = int(lifetime_budget)

    return payload


def build_graph_ad_set_payload(
    *,
    connection: MetaConnection,
    arguments: dict[str, Any],
) -> dict[str, Any]:
    """Marketing API ad set create payload for POST /act_<id>/adsets."""
    require_fields(
        arguments,
        "campaign_id",
        "ad_set_name",
        "billing_event",
        "optimization_goal",
        "targeting",
    )

    targeting = prepare_graph_targeting(
        deserialize_mcp_json_dict(arguments.get("targeting"))
    )
    for block in targeting.get("flexible_spec") or []:
        for interest in block.get("interests") or []:
            if not interest.get("id"):
                raise ValueError(
                    "Interest entries must include Meta interest id from search_interests"
                )

    payload: dict[str, Any] = {
        "name": arguments["ad_set_name"],
        "campaign_id": arguments["campaign_id"],
        "billing_event": arguments["billing_event"],
        "optimization_goal": arguments["optimization_goal"],
        "targeting": targeting,
        "status": "PAUSED",
    }

    bid_amount = arguments.get("bid_amount") or arguments.get("bid_amount_cents")
    if not bid_amount:
        bid_amount = infer_default_bid_amount(
            lifetime_budget=arguments.get("lifetime_budget_cents"),
            daily_budget=arguments.get("daily_budget_cents"),
            run_days=int(arguments.get("run_days") or 0),
            currency=connection.ad_account_currency,
        )

    payload["bid_strategy"] = "LOWEST_COST_WITH_BID_CAP"
    payload["bid_amount"] = int(bid_amount)

    if arguments.get("daily_budget_cents"):
        payload["daily_budget"] = int(arguments["daily_budget_cents"])
    if arguments.get("lifetime_budget_cents"):
        payload["lifetime_budget"] = int(arguments["lifetime_budget_cents"])
    if connection.facebook_page_id:
        payload["promoted_object"] = {"page_id": connection.facebook_page_id}

    return payload
