"""HTTP JSON-RPC client for Meta's Ads MCP server (ads_mcp_management).

Server: https://mcp.facebook.com/ads
Auth: Authorization: Bearer <user_access_token>
"""

from __future__ import annotations

import itertools
from typing import Any

import httpx
from django.conf import settings

from apps.assistant.mcp_payload import serialize_mcp_tool_arguments

from .exceptions import MetaAdsMCPAuthError, MetaAdsMCPError, MetaAdsMCPTransportError

# Known tool names used by Ad Assistant (subset of Ads MCP inventory)
TOOL_GET_AD_ACCOUNTS = "ads_get_ad_accounts"
TOOL_GET_AD_ENTITIES = "ads_get_ad_entities"
TOOL_UPDATE_ENTITY = "ads_update_entity"
TOOL_CREATE_CAMPAIGN = "ads_create_campaign"


class MetaAdsMCPClient:
    """Thin client around Meta Ads MCP JSON-RPC tools/list and tools/call."""

    def __init__(
        self,
        access_token: str,
        *,
        base_url: str | None = None,
        timeout: float = 30.0,
        transport: httpx.BaseTransport | None = None,
    ):
        if not access_token:
            raise MetaAdsMCPAuthError("Access token is required for Ads MCP")
        self.access_token = access_token
        self.base_url = (base_url or settings.META_ADS_MCP_URL).rstrip("/")
        self._id_counter = itertools.count(1)
        self._client = httpx.Client(
            base_url=self.base_url,
            timeout=timeout,
            transport=transport,
            headers={
                "Authorization": f"Bearer {access_token}",
                "Content-Type": "application/json",
                "Accept": "application/json",
            },
        )

    def close(self) -> None:
        self._client.close()

    def __enter__(self) -> MetaAdsMCPClient:
        return self

    def __exit__(self, *args) -> None:
        self.close()

    def _next_id(self) -> int:
        return next(self._id_counter)

    def _rpc(self, method: str, params: dict[str, Any] | None = None) -> Any:
        payload = {
            "jsonrpc": "2.0",
            "method": method,
            "id": self._next_id(),
            "params": params or {},
        }
        try:
            response = self._client.post("", json=payload)
        except httpx.HTTPError as exc:
            raise MetaAdsMCPTransportError(f"Ads MCP transport error: {exc}") from exc

        if response.status_code == 401:
            raise MetaAdsMCPAuthError(
                "Ads MCP rejected the token (need ads_mcp_management + valid user token)",
                code=401,
            )
        if response.status_code >= 400:
            raise MetaAdsMCPTransportError(
                f"Ads MCP HTTP {response.status_code}: {response.text[:300]}",
                code=response.status_code,
            )

        data = response.json()
        if "error" in data:
            err = data["error"]
            raise MetaAdsMCPError(
                err.get("message", "Ads MCP error"),
                code=err.get("code"),
                raw=err,
            )
        return data.get("result")

    def list_tools(self) -> list[dict[str, Any]]:
        result = self._rpc("tools/list")
        if isinstance(result, dict):
            return list(result.get("tools", []))
        return list(result or [])

    def call_tool(self, name: str, arguments: dict[str, Any] | None = None) -> Any:
        prepared = serialize_mcp_tool_arguments(arguments or {})
        result = self._rpc(
            "tools/call",
            {"name": name, "arguments": prepared},
        )
        return self._unwrap_tool_result(result)

    @staticmethod
    def _unwrap_tool_result(result: Any) -> Any:
        """Normalize MCP tool results (content blocks or structured payloads)."""
        if result is None:
            return None
        if isinstance(result, dict):
            if "structuredContent" in result:
                return result["structuredContent"]
            content = result.get("content")
            if isinstance(content, list) and content:
                texts = []
                for block in content:
                    if isinstance(block, dict) and block.get("type") == "text":
                        texts.append(block.get("text", ""))
                if texts:
                    # Prefer JSON-parsed text when possible
                    joined = "\n".join(texts)
                    try:
                        import json

                        return json.loads(joined)
                    except (json.JSONDecodeError, TypeError):
                        return joined if len(texts) == 1 else texts
            return result
        return result

    # Convenience wrappers for Ad Assistant

    def get_ad_accounts(self) -> Any:
        return self.call_tool(TOOL_GET_AD_ACCOUNTS)

    def get_campaigns(self, ad_account_id: str, fields: list[str] | None = None) -> Any:
        return self.call_tool(
            TOOL_GET_AD_ENTITIES,
            {
                "ad_account_id": ad_account_id,
                "level": "campaign",
                "fields": fields
                or [
                    "id",
                    "name",
                    "status",
                    "objective",
                    "daily_budget",
                    "lifetime_budget",
                    "start_time",
                    "stop_time",
                ],
            },
        )

    def get_insights(
        self,
        ad_account_id: str,
        *,
        level: str = "campaign",
        fields: list[str] | None = None,
        date_preset: str = "last_7d",
    ) -> Any:
        return self.call_tool(
            TOOL_GET_AD_ENTITIES,
            {
                "ad_account_id": ad_account_id,
                "level": level,
                "fields": fields
                or [
                    "id",
                    "name",
                    "spend",
                    "impressions",
                    "clicks",
                    "actions",
                    "purchase_roas",
                ],
                "date_preset": date_preset,
            },
        )

    def update_entity(
        self,
        *,
        ad_account_id: str,
        entity_id: str,
        entity_type: str,
        status: str | None = None,
        fields: dict[str, Any] | None = None,
        **extra: Any,
    ) -> Any:
        payload_fields: dict[str, Any] = dict(fields or {})
        if status is not None:
            payload_fields["status"] = status
        payload_fields.update(extra)
        args: dict[str, Any] = {
            "ad_account_id": ad_account_id,
            "entity_id": entity_id,
            "entity_type": entity_type,
            "fields": payload_fields,
        }
        return self.call_tool(TOOL_UPDATE_ENTITY, args)

    def create_campaign(self, arguments: dict[str, Any]) -> Any:
        return self.call_tool(TOOL_CREATE_CAMPAIGN, arguments)
