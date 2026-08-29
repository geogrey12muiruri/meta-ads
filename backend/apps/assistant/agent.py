"""OpenAI agent loop that calls Meta Ads MCP tools."""

from __future__ import annotations

from typing import Any

from django.conf import settings
from openai import OpenAI

from apps.accounts.models import MetaConnection
from apps.campaigns.services import CampaignServiceError

from .tools import TOOL_DEFINITIONS, execute_tool, tool_result_json

SYSTEM_PROMPT = """You are Ad Assistant for Meta (Facebook/Instagram) advertising.
You manage ads through Meta Ads MCP tools and must follow these rules:

1. NEVER invent Meta interest IDs. Always call search_interests or suggest_audience first.
2. When building targeting.flexible_spec.interests, each item needs {"id": "...", "name": "..."}.
3. New campaigns/ad sets are created PAUSED. Only activate_campaign when the user explicitly asks.
4. Prefer suggest_audience for audience generation from a brief — it returns ready targeting JSON.
5. NEVER ask the user for ad_account_id — it is injected automatically from the connected workspace.
6. If the user gives enough info (product, location, budget, duration), infer sensible defaults and proceed:
   - campaign name: short slug from the offer (e.g. "Fort Jesus Experience")
   - objective: OUTCOME_SALES for sales/bookings, OUTCOME_TRAFFIC for website visits, OUTCOME_AWARENESS for reach
   - budget: total amount over N days → lifetime_budget_cents = total * 100, run_days = N
7. For create_campaign, do NOT set special_ad_categories unless legally required (housing/employment/credit/political).
8. After suggest_audience succeeds, call create_campaign then create_ad_set using the returned targeting object.
9. Format every user-facing reply with clear sections and bullet lists:
   ### Plan
   ### Audience
   ### Campaign
   ### Next steps
10. Summarize tool results in plain language; do not dump raw JSON unless asked.
11. Be concise and action-oriented.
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
    max_iterations: int = 8,
) -> dict[str, Any]:
    if not settings.OPENAI_API_KEY:
        raise AssistantError("OPENAI_API_KEY is not configured", status=503)
    if not connection.connected or not connection.access_token:
        raise AssistantError("Connect a Meta account before using the assistant", status=400)

    client = OpenAI(api_key=settings.OPENAI_API_KEY)
    messages: list[dict[str, Any]] = [{"role": "system", "content": SYSTEM_PROMPT}]
    for item in history or []:
        if item.get("role") in {"user", "assistant"} and item.get("content"):
            messages.append({"role": item["role"], "content": item["content"]})
    messages.append({"role": "user", "content": message})

    tool_trace: list[dict[str, Any]] = []

    for _ in range(max_iterations):
        response = client.chat.completions.create(
            model=settings.OPENAI_MODEL,
            messages=messages,
            tools=TOOL_DEFINITIONS,
            tool_choice="auto",
            temperature=0.2,
        )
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
                import json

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
                except (CampaignServiceError, AssistantError) as exc:
                    payload = tool_result_json({"error": str(exc)})
                    tool_trace.append(
                        {
                            "tool": tc.function.name,
                            "arguments": args,
                            "ok": False,
                            "error": str(exc),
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
        }

    raise AssistantError("Assistant exceeded tool-call iterations", status=502)
