"""OpenAI agent loop that calls Meta Ads MCP tools."""

from __future__ import annotations

import json
from typing import Any

from django.conf import settings
from openai import OpenAI

from apps.accounts.models import MetaConnection

from .errors import ToolExecutionError, map_tool_exception
from .readiness import assess_connection_readiness, readiness_prompt_block
from .tools import TOOL_DEFINITIONS, execute_tool, tool_error_json, tool_result_json

SYSTEM_PROMPT = """You are Ad Assistant for Meta (Facebook/Instagram) advertising.
You manage ads through the Meta Marketing API (Graph) and must follow these rules:

## Reliability
1. NEVER invent Meta interest IDs — call search_interests or suggest_audience first.
2. NEVER ask for ad_account_id, page_id, or pixel_id — they are injected from the connected workspace.
3. If a tool returns error/recoverable=false, explain the blocker and tell the user how to fix it in Settings.
4. If suggest_audience fails or returns zero interests, broaden keywords or geo — do not proceed to create_ad_set.

## Campaign workflow (multi-step)
For "create a campaign" requests with enough detail:
- Prefer **create_local_campaign** when you have brief + campaign name + budget (runs audience → campaign → ad set in one tool).
- Otherwise run manually:
  1. suggest_audience (or search_interests) → get targeting with real IDs
  2. create_campaign (PAUSED) → capture campaign_id from tool result data
  3. create_ad_set (PAUSED) → pass targeting from step 1; set ad-set budget if campaign has no CBO budget

Infer defaults when the user omits them:
- campaign name: short slug from the offer (e.g. "Fort Jesus Experience")
- objective: OUTCOME_SALES for bookings/sales, OUTCOME_TRAFFIC for site visits, OUTCOME_AWARENESS for reach
- budget: total over N days → total_budget_cents = total in account currency minor units, run_days = N
- bid_amount and bid_strategy: NEVER ask the user — budget sits on the campaign (CBO) and Meta uses lowest cost

## Destination, placement, and location
- "WhatsApp messages" / "DM us" → destination_type WHATSAPP (or MESSENGER / INSTAGRAM_DIRECT). This needs a connected Page.
- "only Facebook" → placements ["facebook"]. Omit placements for automatic placements.
- A named city ("Nairobi", "posh areas of Nairobi") → pass locations: ["Nairobi"]; the tool resolves real Meta geo keys.
  Meta has no "posh areas" targeting, so approximate affluence with interests and say so.

## Performance goals
- NEVER set optimization_goal unless the user names one; it is derived from objective + destination + available assets.
- OFFSITE_CONVERSIONS / VALUE need a Pixel. Without one the tool downgrades the goal and returns a note — surface that note.
- If a tool returns `notes`, repeat them to the user under ### Next steps.

## Meta constraints
- special_ad_categories: only for housing/employment/credit/political — normal tourism/sales use none (omit field).
- New campaigns/ad sets are PAUSED. Only activate_campaign when the user explicitly asks to go live.
- targeting.flexible_spec interests must be {"id","name"} objects from tool results.
- A campaign + ad set is only a shell. Creative (ad copy, image, WhatsApp message template) is still needed in Ads Manager before it can run.

## Response format
Use markdown sections:
### Plan
### Audience
### Campaign
### Next steps

Summarize tool results in plain language. Do not dump raw JSON unless asked.
"""


class AssistantError(Exception):
    def __init__(self, message: str, *, status: int = 400):
        super().__init__(message)
        self.status = status


def run_assistant(
    connection: MetaConnection,
    message: str,
    *,
    history: list[dict[str, str]] | None = None,
    max_iterations: int = 12,
) -> dict[str, Any]:
    if not settings.OPENAI_API_KEY:
        raise AssistantError("OPENAI_API_KEY is not configured", status=503)

    readiness = assess_connection_readiness(connection)
    if not readiness["ready"]:
        raise AssistantError(
            " ".join(readiness["blockers"]),
            status=400,
        )

    client = OpenAI(api_key=settings.OPENAI_API_KEY)
    system = f"{SYSTEM_PROMPT}\n\n{readiness_prompt_block(readiness)}"
    messages: list[dict[str, Any]] = [{"role": "system", "content": system}]
    for item in history or []:
        if item.get("role") in {"user", "assistant"} and item.get("content"):
            messages.append({"role": item["role"], "content": item["content"]})
    messages.append({"role": "user", "content": message})

    tool_trace: list[dict[str, Any]] = []

    for _ in range(max_iterations):
        try:
            response = client.chat.completions.create(
                model=settings.OPENAI_MODEL,
                messages=messages,
                tools=TOOL_DEFINITIONS,
                tool_choice="auto",
                temperature=0.2,
            )
        except Exception as exc:  # noqa: BLE001
            raise AssistantError(f"OpenAI request failed: {exc}", status=502) from exc

        choice = response.choices[0]
        msg = choice.message

        if msg.tool_calls:
            messages.append(
                {
                    "role": "assistant",
                    "content": msg.content,
                    "tool_calls": [
                        {
                            "id": tc.id,
                            "type": "function",
                            "function": {
                                "name": tc.function.name,
                                "arguments": tc.function.arguments,
                            },
                        }
                        for tc in msg.tool_calls
                    ],
                }
            )
            for tc in msg.tool_calls:
                try:
                    args = json.loads(tc.function.arguments or "{}")
                except json.JSONDecodeError:
                    args = {}
                try:
                    result = execute_tool(connection, tc.function.name, args)
                    payload = tool_result_json(result, tool_name=tc.function.name)
                    tool_trace.append(
                        {"tool": tc.function.name, "arguments": args, "ok": True}
                    )
                except ToolExecutionError as exc:
                    payload = tool_error_json(exc, tool_name=tc.function.name)
                    tool_trace.append(
                        {
                            "tool": tc.function.name,
                            "arguments": args,
                            "ok": False,
                            "error": str(exc),
                            "code": exc.code,
                            "recoverable": exc.recoverable,
                        }
                    )
                except Exception as exc:  # noqa: BLE001
                    mapped = map_tool_exception(exc)
                    payload = tool_error_json(mapped, tool_name=tc.function.name)
                    tool_trace.append(
                        {
                            "tool": tc.function.name,
                            "arguments": args,
                            "ok": False,
                            "error": str(mapped),
                            "code": mapped.code,
                            "recoverable": mapped.recoverable,
                        }
                    )
                messages.append(
                    {
                        "role": "tool",
                        "tool_call_id": tc.id,
                        "content": payload,
                    }
                )
            continue

        return {
            "reply": msg.content or "",
            "tool_trace": tool_trace,
            "model": settings.OPENAI_MODEL,
            "readiness": {
                "warnings": readiness.get("warnings") or [],
            },
        }

    raise AssistantError("Assistant exceeded tool-call iterations", status=502)
