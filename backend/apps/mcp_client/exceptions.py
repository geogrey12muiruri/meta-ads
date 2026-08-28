"""Exceptions for Meta Ads MCP client."""


class MetaAdsMCPError(Exception):
    """Base error for Ads MCP failures."""

    def __init__(self, message: str, *, code: int | None = None, raw: dict | None = None):
        super().__init__(message)
        self.code = code
        self.raw = raw or {}


class MetaAdsMCPAuthError(MetaAdsMCPError):
    """Invalid or missing access token / ads_mcp_management scope."""


class MetaAdsMCPTransportError(MetaAdsMCPError):
    """HTTP / network failure talking to mcp.facebook.com/ads."""
