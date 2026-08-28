"""OAuth helpers for Meta Login for Business + ads_mcp_management."""

from __future__ import annotations

from urllib.parse import urlencode

from django.conf import settings


REQUIRED_MCP_SCOPE = "ads_mcp_management"


def build_oauth_authorize_url(*, state: str, redirect_uri: str | None = None) -> str:
    """Build Facebook OAuth dialog URL with Ads MCP scopes."""
    params = {
        "client_id": settings.META_APP_ID,
        "redirect_uri": redirect_uri or settings.META_REDIRECT_URI,
        "state": state,
        "response_type": "code",
        "scope": ",".join(settings.META_OAUTH_SCOPES),
    }
    return f"https://www.facebook.com/{settings.META_API_VERSION}/dialog/oauth?{urlencode(params)}"


def scopes_include_ads_mcp(scopes: list[str] | str) -> bool:
    if isinstance(scopes, str):
        items = [s.strip() for s in scopes.replace(",", " ").split() if s.strip()]
    else:
        items = list(scopes)
    return REQUIRED_MCP_SCOPE in items


def normalize_ad_account_id(ad_account_id: str) -> str:
    value = (ad_account_id or "").strip()
    if not value:
        return ""
    if value.startswith("act_"):
        return value
    return f"act_{value}"
