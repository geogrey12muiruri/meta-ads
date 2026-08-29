"""Server-side campaign playbooks (audience → campaign → ad set)."""

from __future__ import annotations

from typing import Any

from apps.accounts.models import MetaConnection
from apps.accounts.oauth import normalize_ad_account_id
from apps.meta_graph import MetaGraphClient
from apps.meta_graph.geo import merge_geo_locations, resolve_locations
from apps.meta_graph.objectives import (
    infer_optimization_goal as _infer_goal_for_objective,
    normalize_destination_type,
)
from apps.meta_graph.payloads import (
    build_graph_ad_set_payload,
    build_graph_campaign_payload,
    split_ad_set_notes,
)

from .audience import suggest_audience
from .errors import ToolExecutionError
from .mcp_builder import require_fields


def infer_optimization_goal(
    objective: str,
    *,
    destination_type: str = "",
    has_pixel: bool = False,
    has_page: bool = False,
) -> str:
    return _infer_goal_for_objective(
        objective,
        destination_type=destination_type,
        has_pixel=has_pixel,
        has_page=has_page,
    )


def extract_entity_id(result: Any, *keys: str) -> str:
    """Pull an entity id from Graph API or legacy MCP response shapes."""
    lookup = keys or ("id", "campaign_id", "ad_set_id")
    if not isinstance(result, dict):
        return ""
    for key in lookup:
        value = result.get(key)
        if value:
            return str(value)
    for nested_key in ("data", "campaign", "ad_set", "adset"):
        nested = result.get(nested_key)
        if isinstance(nested, dict):
            found = extract_entity_id(nested, *lookup)
            if found:
                return found
    return ""


def resolve_playbook_budget(arguments: dict[str, Any]) -> dict[str, int]:
    """Normalize budget fields for create_local_campaign."""
    total = arguments.get("total_budget_cents") or arguments.get("lifetime_budget_cents")
    daily = arguments.get("daily_budget_cents")
    run_days = int(arguments.get("run_days") or 0)

    if total:
        resolved = {"lifetime_budget_cents": int(total)}
        if run_days > 0:
            resolved["run_days"] = run_days
        return resolved

    if daily and run_days > 0:
        return {
            "daily_budget_cents": int(daily),
            "run_days": run_days,
        }

    if daily:
        return {"daily_budget_cents": int(daily)}

    raise ToolExecutionError(
        "Budget is required: provide total_budget_cents or daily_budget_cents (+ optional run_days).",
        status=400,
        code="missing_budget",
    )


def normalize_locations(value: Any) -> list[str]:
    if not value:
        return []
    if isinstance(value, str):
        return [part.strip() for part in value.split(",") if part.strip()]
    if isinstance(value, (list, tuple)):
        return [str(part).strip() for part in value if str(part).strip()]
    return []


def create_local_campaign(
    connection: MetaConnection,
    arguments: dict[str, Any],
    *,
    access_token: str | None = None,
) -> dict[str, Any]:
    """
    End-to-end playbook: suggest audience → create PAUSED campaign → create PAUSED ad set.

    Budget lives on the campaign (CBO), so the ad set inherits budget, schedule,
    and bid strategy from it.
    """
    require_fields(arguments, "brief", "campaign_name")
    token = access_token or connection.access_token
    ad_account_id = normalize_ad_account_id(connection.ad_account_id)
    if not ad_account_id:
        raise ToolExecutionError(
            "Ad account is not configured on this workspace",
            status=400,
            code="missing_ad_account",
        )

    brief = arguments["brief"].strip()
    campaign_name = arguments["campaign_name"].strip()
    objective = (arguments.get("objective") or "OUTCOME_SALES").strip().upper()
    ad_set_name = (arguments.get("ad_set_name") or f"{campaign_name} Ad Set").strip()
    billing_event = arguments.get("billing_event") or "IMPRESSIONS"
    destination_type = normalize_destination_type(arguments.get("destination_type"))
    placements = arguments.get("placements")
    budget = resolve_playbook_budget(arguments)
    notes: list[str] = []

    audience = suggest_audience(brief, access_token=token)
    if not audience.get("ok"):
        raise ToolExecutionError(
            audience.get("error") or "Audience suggestion failed",
            status=502,
            code="audience_failed",
            details={"plan": audience.get("plan")},
        )
    if not (audience.get("interests") or []):
        raise ToolExecutionError(
            "No Meta interests could be resolved for this brief. Try broader keywords or a different geo.",
            status=400,
            code="audience_empty",
        )

    targeting: dict[str, Any] = dict(audience["targeting"])
    location_names = normalize_locations(arguments.get("locations"))
    resolved_locations: list[dict[str, Any]] = []
    if location_names:
        geo, resolved_locations = resolve_locations(
            location_names,
            access_token=token,
            radius_miles=int(arguments.get("radius_miles") or 15),
        )
        if geo:
            targeting["geo_locations"] = merge_geo_locations(
                targeting.get("geo_locations") or {}, geo
            )
        missing = [
            name
            for name in location_names
            if not any(
                (match.get("name") or "").lower() == name.lower()
                for match in resolved_locations
            )
        ]
        if missing:
            notes.append(
                "Could not resolve these places to Meta locations: " + ", ".join(missing)
            )

    campaign_payload = build_graph_campaign_payload(
        {
            "campaign_name": campaign_name,
            "objective": objective,
            "special_ad_categories": arguments.get("special_ad_categories"),
            **budget,
        }
    )

    with MetaGraphClient(token) as client:
        campaign_result = client.create_campaign(ad_account_id, campaign_payload)
        campaign_id = extract_entity_id(campaign_result, "id", "campaign_id")
        if not campaign_id:
            raise ToolExecutionError(
                "Campaign was created but no id was returned from Meta Graph API.",
                status=502,
                code="missing_campaign_id",
                details={"campaign_result": campaign_result},
            )

        ad_set_payload = build_graph_ad_set_payload(
            connection=connection,
            arguments={
                "campaign_id": campaign_id,
                "ad_set_name": ad_set_name,
                "objective": objective,
                "billing_event": billing_event,
                "optimization_goal": arguments.get("optimization_goal"),
                "destination_type": destination_type,
                "placements": placements,
                "targeting": targeting,
                "campaign_budget_optimization": True,
                **budget,
            },
        )
        ad_set_payload, payload_notes = split_ad_set_notes(ad_set_payload)
        notes.extend(payload_notes)
        ad_set_result = client.create_ad_set(ad_account_id, ad_set_payload)

    ad_set_id = extract_entity_id(ad_set_result, "id", "ad_set_id")
    if not ad_set_id:
        raise ToolExecutionError(
            "Ad set was created but no id was returned from Meta Graph API.",
            status=502,
            code="missing_ad_set_id",
            details={
                "campaign_id": campaign_id,
                "ad_set_result": ad_set_result,
            },
        )

    return {
        "ok": True,
        "api": "graph",
        "summary": audience.get("summary"),
        "notes": notes,
        "campaign": {
            "id": campaign_id,
            "name": campaign_name,
            "objective": objective,
            "status": extract_entity_id(campaign_result, "status") or "PAUSED",
            "budget": budget,
            "bid_strategy": campaign_payload.get("bid_strategy"),
        },
        "ad_set": {
            "id": ad_set_id,
            "name": ad_set_name,
            "status": extract_entity_id(ad_set_result, "status") or "PAUSED",
            "optimization_goal": ad_set_payload.get("optimization_goal"),
            "destination_type": ad_set_payload.get("destination_type"),
            "placements": (ad_set_payload.get("targeting") or {}).get("publisher_platforms"),
            "promoted_object": ad_set_payload.get("promoted_object"),
        },
        "audience": {
            "summary": audience.get("summary"),
            "interests": audience.get("interests"),
            "targeting": targeting,
            "demographics": audience.get("demographics"),
            "locations": resolved_locations,
        },
    }


# Backward-compatible alias
extract_mcp_entity_id = extract_entity_id
