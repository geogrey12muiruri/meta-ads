"""OpenAI tool schemas + executors that call Meta Ads MCP / Graph."""

from __future__ import annotations

import json
from typing import Any

from apps.accounts.models import MetaConnection
from apps.accounts.oauth import normalize_ad_account_id
from apps.campaigns.services import (
    CampaignServiceError,
    activate_campaign,
    list_campaigns,
    pause_campaign,
)
from apps.insights.services import get_dashboard_metrics
from apps.mcp_client import MetaAdsMCPAuthError, MetaAdsMCPClient, MetaAdsMCPError

from .audience import suggest_audience
from .campaigns import campaign_schedule, normalize_special_ad_categories
from .formatting import format_tool_payload
from .interests import InterestSearchError, search_ad_interests
from .mcp_payload import mcp_json, parse_mcp_json

TOOL_DEFINITIONS: list[dict[str, Any]] = [
    {
        "type": "function",
        "function": {
            "name": "search_interests",
            "description": "Search Meta ad interests and return real interest IDs. Always call this before using interests in targeting.",
            "parameters": {
                "type": "object",
                "properties": {
                    "query": {"type": "string"},
                    "limit": {"type": "integer", "default": 8},
                },
                "required": ["query"],
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "suggest_audience",
            "description": "Generate demographics + resolve interest keywords to Meta interest IDs for a campaign brief.",
            "parameters": {
                "type": "object",
                "properties": {
                    "brief": {
                        "type": "string",
                        "description": "Product, geo, goal, and audience intent",
                    }
                },
                "required": ["brief"],
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "list_campaigns",
            "description": "List campaigns for the connected ad account via Ads MCP.",
            "parameters": {"type": "object", "properties": {}},
        },
    },
    {
        "type": "function",
        "function": {
            "name": "get_dashboard_metrics",
            "description": "Get account dashboard metrics for the last N days.",
            "parameters": {
                "type": "object",
                "properties": {"range_days": {"type": "integer", "enum": [7, 14, 30]}},
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "create_campaign",
            "description": "Create a PAUSED Meta campaign via Ads MCP.",
            "parameters": {
                "type": "object",
                "properties": {
                    "campaign_name": {"type": "string"},
                    "objective": {
                        "type": "string",
                        "enum": [
                            "OUTCOME_AWARENESS",
                            "OUTCOME_TRAFFIC",
                            "OUTCOME_ENGAGEMENT",
                            "OUTCOME_LEADS",
                            "OUTCOME_SALES",
                            "OUTCOME_APP_PROMOTION",
                        ],
                    },
                    "daily_budget_cents": {
                        "type": "integer",
                        "description": "Optional CBO daily budget in account currency minor units (cents)",
                    },
                    "lifetime_budget_cents": {
                        "type": "integer",
                        "description": "Optional CBO lifetime budget in account currency minor units (cents)",
                    },
                    "run_days": {
                        "type": "integer",
                        "description": "Optional schedule length in days (used with lifetime budget)",
                    },
                },
                "required": ["campaign_name", "objective"],
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "create_ad_set",
            "description": "Create a PAUSED ad set. targeting.flexible_spec.interests MUST use real IDs from search_interests/suggest_audience.",
            "parameters": {
                "type": "object",
                "properties": {
                    "campaign_id": {"type": "string"},
                    "ad_set_name": {"type": "string"},
                    "daily_budget_cents": {"type": "integer"},
                    "billing_event": {
                        "type": "string",
                        "enum": ["IMPRESSIONS", "LINK_CLICKS", "POST_ENGAGEMENT", "VIDEO_VIEWS"],
                    },
                    "optimization_goal": {"type": "string"},
                    "targeting": {
                        "type": "object",
                        "description": "Meta targeting JSON with geo_locations and optional flexible_spec interests with ids",
                    },
                },
                "required": [
                    "campaign_id",
                    "ad_set_name",
                    "billing_event",
                    "optimization_goal",
                    "targeting",
                ],
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "pause_campaign",
            "description": "Pause a campaign by id.",
            "parameters": {
                "type": "object",
                "properties": {"campaign_id": {"type": "string"}},
                "required": ["campaign_id"],
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "activate_campaign",
            "description": "Activate a paused campaign (starts spend).",
            "parameters": {
                "type": "object",
                "properties": {"campaign_id": {"type": "string"}},
                "required": ["campaign_id"],
            },
        },
    },
]


def _require_connection(connection: MetaConnection) -> str:
    if not connection.connected or not connection.access_token:
        raise CampaignServiceError("Meta account is not connected", status=400)
    if not connection.has_ads_mcp_management:
        raise CampaignServiceError("Missing ads_mcp_management scope", status=403)
    ad_account_id = normalize_ad_account_id(connection.ad_account_id)
    if not ad_account_id:
        raise CampaignServiceError("Ad account is not configured", status=400)
    return ad_account_id


def execute_tool(connection: MetaConnection, name: str, arguments: dict[str, Any]) -> Any:
    token = connection.access_token
    ad_account_id = normalize_ad_account_id(connection.ad_account_id)

    if name == "search_interests":
        return {
            "interests": search_ad_interests(
                arguments["query"],
                access_token=token,
                limit=int(arguments.get("limit") or 8),
            )
        }

    if name == "suggest_audience":
        return suggest_audience(arguments["brief"], access_token=token)

    if name == "list_campaigns":
        return {"results": list_campaigns(connection)}

    if name == "get_dashboard_metrics":
        return get_dashboard_metrics(
            connection,
            range_days=int(arguments.get("range_days") or 7),
        )

    if name == "create_campaign":
        ad_account_id = _require_connection(connection)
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
        try:
            with MetaAdsMCPClient(token) as client:
                return client.create_campaign(payload)
        except (MetaAdsMCPAuthError, MetaAdsMCPError) as exc:
            raise CampaignServiceError(str(exc), status=502) from exc

    if name == "create_ad_set":
        ad_account_id = _require_connection(connection)
        targeting = parse_mcp_json(arguments.get("targeting"))
        # Guard: reject interest entries without ids
        for block in targeting.get("flexible_spec") or []:
            for interest in block.get("interests") or []:
                if not interest.get("id"):
                    raise CampaignServiceError(
                        "Interest entries must include Meta interest id from search_interests",
                        status=400,
                    )
        payload: dict[str, Any] = {
            "ad_account_id": ad_account_id,
            "campaign_id": arguments["campaign_id"],
            "ad_set_name": arguments["ad_set_name"],
            "billing_event": arguments["billing_event"],
            "optimization_goal": arguments["optimization_goal"],
            "targeting": mcp_json(targeting),
        }
        if arguments.get("daily_budget_cents"):
            payload["daily_budget"] = int(arguments["daily_budget_cents"])
        if arguments.get("lifetime_budget_cents"):
            payload["lifetime_budget"] = int(arguments["lifetime_budget_cents"])
        if connection.facebook_page_id:
            payload["promoted_object"] = mcp_json({"page_id": connection.facebook_page_id})
        try:
            with MetaAdsMCPClient(token) as client:
                return client.call_tool("ads_create_ad_set", payload)
        except (MetaAdsMCPAuthError, MetaAdsMCPError) as exc:
            raise CampaignServiceError(str(exc), status=502) from exc

    if name == "pause_campaign":
        return pause_campaign(connection, arguments["campaign_id"])

    if name == "activate_campaign":
        return activate_campaign(connection, arguments["campaign_id"])

    raise CampaignServiceError(f"Unknown tool: {name}", status=400)


def tool_result_json(result: Any, *, tool_name: str | None = None) -> str:
    if tool_name:
        return format_tool_payload(tool_name, result)
    return json.dumps(result, default=str)
