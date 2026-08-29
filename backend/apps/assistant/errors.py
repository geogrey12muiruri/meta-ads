"""Structured errors for assistant tool execution."""

from __future__ import annotations

from typing import Any

from apps.campaigns.services import CampaignServiceError
from apps.mcp_client import MetaAdsMCPAuthError, MetaAdsMCPError

from .interests import InterestSearchError
from apps.meta_graph import MetaGraphAuthError, MetaGraphError


class ToolExecutionError(CampaignServiceError):
    """Tool failed in a way the agent can recover from."""

    def __init__(
        self,
        message: str,
        *,
        status: int = 400,
        code: str = "tool_error",
        recoverable: bool = True,
        details: dict[str, Any] | None = None,
    ):
        super().__init__(message, status=status)
        self.code = code
        self.recoverable = recoverable
        self.details = details or {}

    def to_tool_payload(self) -> dict[str, Any]:
        return {
            "error": str(self),
            "code": self.code,
            "recoverable": self.recoverable,
            "details": self.details,
        }


def map_tool_exception(exc: Exception) -> ToolExecutionError:
    if isinstance(exc, ToolExecutionError):
        return exc
    if isinstance(exc, CampaignServiceError):
        return ToolExecutionError(str(exc), status=exc.status, code="campaign_service")
    if isinstance(exc, InterestSearchError):
        return ToolExecutionError(
            str(exc),
            status=502,
            code="interest_search_failed",
            recoverable=True,
        )
    if isinstance(exc, MetaAdsMCPAuthError):
        return ToolExecutionError(
            "Meta rejected the access token. Reconnect Facebook in Settings.",
            status=401,
            code="meta_auth",
            recoverable=False,
        )
    if isinstance(exc, MetaGraphAuthError):
        return ToolExecutionError(
            "Meta Graph API rejected the access token. Reconnect Facebook in Settings.",
            status=401,
            code="meta_auth",
            recoverable=False,
        )
    if isinstance(exc, MetaGraphError):
        details = {"graph_error": exc.raw} if exc.raw else {}
        return ToolExecutionError(str(exc), status=502, code="graph_error", details=details)
    if isinstance(exc, MetaAdsMCPError):
        return ToolExecutionError(str(exc), status=502, code="mcp_error")
    if isinstance(exc, KeyError):
        return ToolExecutionError(
            f"Missing required tool argument: {exc.args[0]}",
            status=400,
            code="invalid_tool_args",
        )
    return ToolExecutionError(str(exc), status=500, code="unexpected", recoverable=False)
