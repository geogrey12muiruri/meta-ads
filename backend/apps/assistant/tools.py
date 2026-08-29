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

from .audience import suggest_audience
from .errors import ToolExecutionError, map_tool_exception
from .formatting import format_tool_payload
from .interests import search_ad_interests
from apps.meta_graph import MetaGraphClient
from apps.meta_graph.geo import search_ad_geolocations
from apps.meta_graph.payloads import (
    build_graph_ad_set_payload,
    build_graph_campaign_payload,
    split_ad_set_notes,
)
from .mcp_builder import require_fields
from .playbook import create_local_campaign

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
            "name": "search_locations",
            "description": (
                "Search Meta ad geolocations (cities, regions, countries) and return real geo keys. "
                "Call this before targeting a specific city such as Nairobi."
            ),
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
            "name": "create_local_campaign",
            "description": (
                "One-shot playbook: suggest_audience → create_campaign (PAUSED) → create_ad_set (PAUSED). "
                "Prefer this when the user wants a full campaign shell from a brief and budget."
            ),
            "parameters": {
                "type": "object",
                "properties": {
                    "brief": {
                        "type": "string",
                        "description": "Product, geo, goal, and audience intent",
                    },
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
                    "total_budget_cents": {
                        "type": "integer",
                        "description": "Total budget in account currency minor units (e.g. 7000 KES → 700000)",
                    },
                    "daily_budget_cents": {"type": "integer"},
                    "run_days": {"type": "integer"},
                    "ad_set_name": {"type": "string"},
                    "billing_event": {
                        "type": "string",
                        "enum": ["IMPRESSIONS", "LINK_CLICKS", "POST_ENGAGEMENT", "VIDEO_VIEWS"],
                    },
                    "optimization_goal": {
                        "type": "string",
                        "description": "Optional. Auto-selected from the objective, destination, and available Pixel/Page if omitted.",
                    },
                    "destination_type": {
                        "type": "string",
                        "enum": [
                            "WHATSAPP",
                            "MESSENGER",
                            "INSTAGRAM_DIRECT",
                            "WEBSITE",
                            "PHONE_CALL",
                            "ON_AD",
                        ],
                        "description": "Where the ad sends people. Use WHATSAPP for 'WhatsApp messages'.",
                    },
                    "placements": {
                        "type": "array",
                        "items": {
                            "type": "string",
                            "enum": [
                                "facebook",
                                "instagram",
                                "audience_network",
                                "messenger",
                                "threads",
                            ],
                        },
                        "description": "Publisher platforms. Omit for automatic placements.",
                    },
                    "locations": {
                        "type": "array",
                        "items": {"type": "string"},
                        "description": "City/region names to target, e.g. ['Nairobi']. Resolved to Meta geo keys.",
                    },
                    "radius_miles": {
                        "type": "integer",
                        "description": "Radius around each resolved city (default 15).",
                    },
                },
                "required": ["brief", "campaign_name"],
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "create_campaign",
            "description": "Create a PAUSED Meta campaign via Ads MCP. ad_account_id is injected automatically.",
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
                        "description": "CBO daily budget in account currency minor units",
                    },
                    "lifetime_budget_cents": {
                        "type": "integer",
                        "description": "CBO lifetime budget in account currency minor units",
                    },
                    "run_days": {
                        "type": "integer",
                        "description": "Schedule length in days (sets start/stop timestamps)",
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
                    "lifetime_budget_cents": {"type": "integer"},
                    "billing_event": {
                        "type": "string",
                        "enum": ["IMPRESSIONS", "LINK_CLICKS", "POST_ENGAGEMENT", "VIDEO_VIEWS"],
                    },
                    "objective": {
                        "type": "string",
                        "description": "Parent campaign objective, used to pick a compatible performance goal.",
                    },
                    "optimization_goal": {
                        "type": "string",
                        "description": "Optional. Corrected automatically if incompatible with the objective.",
                    },
                    "destination_type": {
                        "type": "string",
                        "enum": [
                            "WHATSAPP",
                            "MESSENGER",
                            "INSTAGRAM_DIRECT",
                            "WEBSITE",
                            "PHONE_CALL",
                            "ON_AD",
                        ],
                    },
                    "placements": {
                        "type": "array",
                        "items": {"type": "string"},
                        "description": "Publisher platforms, e.g. ['facebook']. Omit for automatic placements.",
                    },
                    "targeting": {
                        "type": "object",
                        "description": "Meta targeting JSON with geo_locations and optional flexible_spec interests with ids",
                    },
                    "bid_amount_cents": {
                        "type": "integer",
                        "description": "Optional bid cap. Omit to let Meta use lowest cost.",
                    },
                },
                "required": [
                    "campaign_id",
                    "ad_set_name",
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
            "description": "Activate a paused campaign (starts spend). Only when user explicitly requests.",
            "parameters": {
                "type": "object",
                "properties": {"campaign_id": {"type": "string"}},
                "required": ["campaign_id"],
            },
        },
    },
]

_WRITE_TOOLS = frozenset({"create_campaign", "create_ad_set", "create_local_campaign", "activate_campaign"})


def _require_connection(connection: MetaConnection) -> str:
    if not connection.connected or not connection.access_token:
        raise ToolExecutionError("Meta account is not connected", status=400, code="not_connected")
    if not connection.can_write_ads:
        raise ToolExecutionError(
            "Missing ads_management scope (Marketing API). Reconnect Facebook in Settings.",
            status=403,
            code="missing_scope",
        )
    ad_account_id = normalize_ad_account_id(connection.ad_account_id)
    if not ad_account_id:
        raise ToolExecutionError(
            "Ad account is not configured on this workspace",
            status=400,
            code="missing_ad_account",
        )
    return ad_account_id


def execute_tool(connection: MetaConnection, name: str, arguments: dict[str, Any]) -> Any:
    token = connection.access_token

    try:
        return _execute_tool(connection, name, arguments, token=token)
    except Exception as exc:  # noqa: BLE001 — boundary converts to structured tool errors
        raise map_tool_exception(exc) from exc


def _execute_tool(
    connection: MetaConnection,
    name: str,
    arguments: dict[str, Any],
    *,
    token: str,
) -> Any:
    if name in _WRITE_TOOLS:
        ad_account_id = _require_connection(connection)
    else:
        ad_account_id = normalize_ad_account_id(connection.ad_account_id)

    if name == "search_interests":
        require_fields(arguments, "query")
        return {
            "interests": search_ad_interests(
                arguments["query"],
                access_token=token,
                limit=int(arguments.get("limit") or 8),
            )
        }

    if name == "search_locations":
        require_fields(arguments, "query")
        return {
            "locations": search_ad_geolocations(
                arguments["query"],
                access_token=token,
                limit=int(arguments.get("limit") or 8),
            )
        }

    if name == "suggest_audience":
        require_fields(arguments, "brief")
        result = suggest_audience(arguments["brief"], access_token=token)
        if not result.get("ok"):
            raise ToolExecutionError(
                result.get("error") or "Audience suggestion failed",
                status=502,
                code="audience_failed",
                details={"plan": result.get("plan")},
            )
        if not (result.get("interests") or []):
            raise ToolExecutionError(
                "No Meta interests could be resolved for this brief. Try broader keywords or a different geo.",
                status=400,
                code="audience_empty",
            )
        return result

    if name == "list_campaigns":
        return {"results": list_campaigns(connection)}

    if name == "get_dashboard_metrics":
        return get_dashboard_metrics(
            connection,
            range_days=int(arguments.get("range_days") or 7),
        )

    if name == "create_local_campaign":
        return create_local_campaign(connection, arguments, access_token=token)

    if name == "create_campaign":
        payload = build_graph_campaign_payload(arguments)
        with MetaGraphClient(token) as client:
            return client.create_campaign(ad_account_id, payload)

    if name == "create_ad_set":
        payload, notes = split_ad_set_notes(
            build_graph_ad_set_payload(connection=connection, arguments=arguments)
        )
        with MetaGraphClient(token) as client:
            result = client.create_ad_set(ad_account_id, payload)
        if notes and isinstance(result, dict):
            result = {**result, "notes": notes}
        return result

    if name == "pause_campaign":
        require_fields(arguments, "campaign_id")
        return pause_campaign(connection, arguments["campaign_id"])

    if name == "activate_campaign":
        require_fields(arguments, "campaign_id")
        return activate_campaign(connection, arguments["campaign_id"])

    raise ToolExecutionError(f"Unknown tool: {name}", status=400, code="unknown_tool")


def tool_result_json(result: Any, *, tool_name: str | None = None) -> str:
    if tool_name:
        return format_tool_payload(tool_name, result)
    return json.dumps(result, default=str)


def tool_error_json(error: ToolExecutionError, *, tool_name: str | None = None) -> str:
    payload = error.to_tool_payload()
    if tool_name:
        return format_tool_payload(tool_name, payload)
    return json.dumps(payload, default=str)
