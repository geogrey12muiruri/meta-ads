"""Build validated Meta Ads MCP tool payloads."""

from __future__ import annotations

from typing import Any

from apps.accounts.models import MetaConnection

from .campaigns import campaign_schedule, normalize_special_ad_categories
from .mcp_payload import deserialize_mcp_json_dict, serialize_mcp_json_value


def require_fields(arguments: dict[str, Any], *keys: str) -> None:
    missing = [key for key in keys if not arguments.get(key)]
    if missing:
        raise KeyError(", ".join(missing))


def build_campaign_payload(
    *,
    ad_account_id: str,
    arguments: dict[str, Any],
) -> dict[str, Any]:
    require_fields(arguments, "campaign_name", "objective")

    lifetime_budget = arguments.get("lifetime_budget_cents")
    daily_budget = arguments.get("daily_budget_cents")
    run_days = int(arguments.get("run_days") or 0)
    if not lifetime_budget and daily_budget and run_days > 0:
        lifetime_budget = int(daily_budget) * run_days

    payload: dict[str, Any] = {
        "ad_account_id": ad_account_id,
        "campaign_name": arguments["campaign_name"],
        "objective": arguments["objective"],
        "buying_type": "AUCTION",
        "special_ad_categories": normalize_special_ad_categories(
            arguments.get("special_ad_categories")
        ),
    }
    payload.update(campaign_schedule(run_days))

    if daily_budget and not lifetime_budget:
        payload["campaign_daily_budget"] = int(daily_budget)
    if lifetime_budget:
        payload["campaign_lifetime_budget"] = int(lifetime_budget)

    return payload


def build_ad_set_payload(
    *,
    ad_account_id: str,
    connection: MetaConnection,
    arguments: dict[str, Any],
) -> dict[str, Any]:
    require_fields(
        arguments,
        "campaign_id",
        "ad_set_name",
        "billing_event",
        "optimization_goal",
        "targeting",
    )

    targeting = deserialize_mcp_json_dict(arguments.get("targeting"))
    for block in targeting.get("flexible_spec") or []:
        for interest in block.get("interests") or []:
            if not interest.get("id"):
                raise ValueError(
                    "Interest entries must include Meta interest id from search_interests"
                )

    payload: dict[str, Any] = {
        "ad_account_id": ad_account_id,
        "campaign_id": arguments["campaign_id"],
        "ad_set_name": arguments["ad_set_name"],
        "billing_event": arguments["billing_event"],
        "optimization_goal": arguments["optimization_goal"],
        "targeting": serialize_mcp_json_value(targeting),
    }

    if arguments.get("daily_budget_cents"):
        payload["daily_budget"] = int(arguments["daily_budget_cents"])
    if arguments.get("lifetime_budget_cents"):
        payload["lifetime_budget"] = int(arguments["lifetime_budget_cents"])
    if connection.facebook_page_id:
        payload["promoted_object"] = serialize_mcp_json_value(
            {"page_id": connection.facebook_page_id}
        )

    return payload
