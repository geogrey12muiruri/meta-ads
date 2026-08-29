"""Build Marketing API payloads (objects, not MCP JSON-string fields)."""

from __future__ import annotations

import json
from typing import Any

from apps.accounts.models import MetaConnection

from apps.assistant.campaigns import graph_campaign_schedule, normalize_special_ad_categories
from apps.assistant.mcp_builder import require_fields
from apps.assistant.mcp_payload import deserialize_mcp_json_dict
from apps.meta_graph.bidding import infer_default_bid_amount
from apps.meta_graph.objectives import (
    MESSAGING_DESTINATIONS,
    build_promoted_object,
    normalize_destination_type,
    resolve_optimization_goal,
)
from apps.meta_graph.placements import apply_placements


def prepare_graph_targeting(targeting: dict[str, Any]) -> dict[str, Any]:
    """Strip fields that Graph ad set targeting rejects or handles differently."""
    cleaned = dict(targeting)
    cleaned.pop("targeting_automation", None)
    return cleaned


def _special_ad_categories_list(value: Any) -> list[str]:
    parsed = json.loads(normalize_special_ad_categories(value))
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

    # Campaign budget optimization owns the bid strategy; ad sets then inherit it
    # and must not send bid_strategy/bid_amount of their own.
    if payload.get("daily_budget") or payload.get("lifetime_budget"):
        payload["bid_strategy"] = arguments.get("bid_strategy") or "LOWEST_COST_WITHOUT_CAP"

    return payload


def build_graph_ad_set_payload(
    *,
    connection: MetaConnection,
    arguments: dict[str, Any],
) -> dict[str, Any]:
    """
    Marketing API ad set create payload for POST /act_<id>/adsets.

    Returns the payload with a `_notes` key holding any automatic corrections
    (for example a performance goal swapped for one the objective allows).
    """
    require_fields(arguments, "campaign_id", "ad_set_name", "targeting")

    targeting = prepare_graph_targeting(
        deserialize_mcp_json_dict(arguments.get("targeting"))
    )
    for block in targeting.get("flexible_spec") or []:
        for interest in block.get("interests") or []:
            if not interest.get("id"):
                raise ValueError(
                    "Interest entries must include Meta interest id from search_interests"
                )
    targeting = apply_placements(targeting, arguments.get("placements"))

    destination_type = normalize_destination_type(arguments.get("destination_type"))
    page_id = connection.facebook_page_id or ""
    pixel_id = connection.pixel_id or ""

    optimization_goal, note = resolve_optimization_goal(
        arguments.get("objective") or "",
        requested_goal=arguments.get("optimization_goal") or "",
        destination_type=destination_type,
        has_pixel=bool(pixel_id),
        has_page=bool(page_id),
    )

    payload: dict[str, Any] = {
        "name": arguments["ad_set_name"],
        "campaign_id": arguments["campaign_id"],
        "billing_event": arguments.get("billing_event") or "IMPRESSIONS",
        "optimization_goal": optimization_goal,
        "targeting": targeting,
        "status": "PAUSED",
    }

    if destination_type:
        payload["destination_type"] = destination_type

    promoted_object = build_promoted_object(
        optimization_goal=optimization_goal,
        destination_type=destination_type,
        page_id=page_id,
        pixel_id=pixel_id,
        custom_event_type=arguments.get("custom_event_type") or "PURCHASE",
    )
    if promoted_object:
        payload["promoted_object"] = promoted_object
    elif destination_type in MESSAGING_DESTINATIONS:
        raise ValueError(
            "A Facebook Page is required for messaging destinations. "
            "Connect a Page in Settings before creating a WhatsApp or Messenger ad set."
        )

    daily_budget = arguments.get("daily_budget_cents")
    lifetime_budget = arguments.get("lifetime_budget_cents")
    campaign_budget_optimization = bool(arguments.get("campaign_budget_optimization"))

    if not campaign_budget_optimization:
        if daily_budget:
            payload["daily_budget"] = int(daily_budget)
        if lifetime_budget:
            payload["lifetime_budget"] = int(lifetime_budget)

        bid_amount = arguments.get("bid_amount") or arguments.get("bid_amount_cents")
        if bid_amount:
            payload["bid_strategy"] = "LOWEST_COST_WITH_BID_CAP"
            payload["bid_amount"] = int(bid_amount)
        elif daily_budget or lifetime_budget:
            payload["bid_strategy"] = "LOWEST_COST_WITHOUT_CAP"

    if note:
        payload["_notes"] = [note]

    return payload


def split_ad_set_notes(payload: dict[str, Any]) -> tuple[dict[str, Any], list[str]]:
    """Separate internal `_notes` from the payload sent to Meta."""
    cleaned = dict(payload)
    notes = cleaned.pop("_notes", []) or []
    return cleaned, list(notes)


__all__ = [
    "build_graph_ad_set_payload",
    "build_graph_campaign_payload",
    "infer_default_bid_amount",
    "prepare_graph_targeting",
    "split_ad_set_notes",
]
