"""OAuth helpers for Meta Login for Business + Marketing API scopes."""

from __future__ import annotations

from urllib.parse import urlencode

from django.conf import settings

REQUIRED_MCP_SCOPE = "ads_mcp_management"
REQUIRED_ADS_SCOPE = "ads_management"


def build_oauth_authorize_url(*, state: str, redirect_uri: str | None = None) -> str:
    """Build Facebook OAuth dialog URL with Marketing API scopes."""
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


def scopes_include_ads_management(scopes: list[str] | str) -> bool:
    if isinstance(scopes, str):
        items = [s.strip() for s in scopes.replace(",", " ").split() if s.strip()]
    else:
        items = list(scopes)
    return REQUIRED_ADS_SCOPE in items


def scopes_can_write_ads(scopes: list[str] | str) -> bool:
    return scopes_include_ads_management(scopes) or scopes_include_ads_mcp(scopes)


def normalize_ad_account_id(ad_account_id: str) -> str:
    value = (ad_account_id or "").strip()
    if not value:
        return ""
    if value.startswith("act_"):
        return value
    return f"act_{value}"
