"""Server-side campaign playbooks (audience → campaign → ad set)."""

from __future__ import annotations

from typing import Any

from apps.accounts.models import MetaConnection
from apps.accounts.oauth import normalize_ad_account_id
from apps.meta_graph import MetaGraphClient
from apps.meta_graph.payloads import build_graph_ad_set_payload, build_graph_campaign_payload

from .audience import suggest_audience
from .errors import ToolExecutionError
from .mcp_builder import require_fields

_DEFAULT_OBJECTIVES = {
    "OUTCOME_SALES": "OFFSITE_CONVERSIONS",
    "OUTCOME_TRAFFIC": "LINK_CLICKS",
    "OUTCOME_ENGAGEMENT": "POST_ENGAGEMENT",
    "OUTCOME_LEADS": "LEAD_GENERATION",
    "OUTCOME_AWARENESS": "REACH",
    "OUTCOME_APP_PROMOTION": "APP_INSTALLS",
}


def infer_optimization_goal(objective: str) -> str:
    return _DEFAULT_OBJECTIVES.get(objective, "LINK_CLICKS")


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


def create_local_campaign(
    connection: MetaConnection,
    arguments: dict[str, Any],
    *,
    access_token: str | None = None,
) -> dict[str, Any]:
    """
    End-to-end playbook: suggest audience → create PAUSED campaign → create PAUSED ad set.

    Budget is applied at campaign level (CBO). The ad set inherits schedule from the campaign.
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
    objective = arguments.get("objective") or "OUTCOME_SALES"
    ad_set_name = (arguments.get("ad_set_name") or f"{campaign_name} Ad Set").strip()
    billing_event = arguments.get("billing_event") or "IMPRESSIONS"
    optimization_goal = arguments.get("optimization_goal") or infer_optimization_goal(objective)
    budget = resolve_playbook_budget(arguments)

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

    campaign_args: dict[str, Any] = {
        "campaign_name": campaign_name,
        "objective": objective,
        **budget,
    }
    campaign_payload = build_graph_campaign_payload(campaign_args)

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
                "billing_event": billing_event,
                "optimization_goal": optimization_goal,
                "targeting": audience["targeting"],
                **budget,
            },
        )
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
        "campaign": {
            "id": campaign_id,
            "name": campaign_name,
            "objective": objective,
            "status": extract_entity_id(campaign_result, "status") or "PAUSED",
            "budget": budget,
        },
        "ad_set": {
            "id": ad_set_id,
            "name": ad_set_name,
            "status": extract_entity_id(ad_set_result, "status") or "PAUSED",
            "bid_amount": ad_set_payload.get("bid_amount"),
        },
        "audience": {
            "summary": audience.get("summary"),
            "interests": audience.get("interests"),
            "targeting": audience.get("targeting"),
            "demographics": audience.get("demographics"),
        },
    }


# Backward-compatible alias
extract_mcp_entity_id = extract_entity_id
