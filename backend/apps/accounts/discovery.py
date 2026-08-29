"""Discover Meta ad account / page / IG / pixel IDs via Graph + Ads MCP."""

from __future__ import annotations

from typing import Any

import httpx
from django.conf import settings

from apps.mcp_client import MetaAdsMCPAuthError, MetaAdsMCPClient, MetaAdsMCPError
from apps.accounts.oauth import normalize_ad_account_id


class MetaDiscoveryError(Exception):
    pass


def graph_get(path: str, access_token: str, params: dict[str, Any] | None = None) -> dict[str, Any]:
    query = {"access_token": access_token, **(params or {})}
    url = f"{settings.META_GRAPH_BASE}/{path.lstrip('/')}"
    try:
        response = httpx.get(url, params=query, timeout=30.0)
    except httpx.HTTPError as exc:
        raise MetaDiscoveryError(f"Graph request failed: {exc}") from exc
    data = response.json()
    if response.status_code >= 400 or "error" in data:
        err = data.get("error", {})
        raise MetaDiscoveryError(err.get("message") or f"Graph HTTP {response.status_code}")
    return data


def exchange_code_for_token(code: str, *, redirect_uri: str | None = None) -> dict[str, Any]:
    """Exchange OAuth code for a short-lived user access token."""
    params = {
        "client_id": settings.META_APP_ID,
        "client_secret": settings.META_APP_SECRET,
        "redirect_uri": redirect_uri or settings.META_REDIRECT_URI,
        "code": code,
    }
    url = f"{settings.META_GRAPH_BASE}/oauth/access_token"
    response = httpx.get(url, params=params, timeout=30.0)
    data = response.json()
    if response.status_code >= 400 or "error" in data or "access_token" not in data:
        err = data.get("error", {})
        raise MetaDiscoveryError(err.get("message") or "Failed to exchange OAuth code")
    return data


def extend_user_token(short_lived_token: str) -> dict[str, Any]:
    """Exchange short-lived user token for long-lived (~60 days)."""
    params = {
        "grant_type": "fb_exchange_token",
        "client_id": settings.META_APP_ID,
        "client_secret": settings.META_APP_SECRET,
        "fb_exchange_token": short_lived_token,
    }
    url = f"{settings.META_GRAPH_BASE}/oauth/access_token"
    response = httpx.get(url, params=params, timeout=30.0)
    data = response.json()
    if "access_token" not in data:
        err = data.get("error", {})
        raise MetaDiscoveryError(err.get("message") or "Failed to extend user token")
    return data


def debug_token(input_token: str) -> dict[str, Any]:
    app_token = f"{settings.META_APP_ID}|{settings.META_APP_SECRET}"
    data = graph_get("debug_token", app_token, {"input_token": input_token})
    return data.get("data") or data


def discover_ad_accounts_via_mcp(access_token: str) -> list[dict[str, Any]]:
    try:
        with MetaAdsMCPClient(access_token) as client:
            payload = client.get_ad_accounts()
    except (MetaAdsMCPAuthError, MetaAdsMCPError) as exc:
        raise MetaDiscoveryError(str(exc)) from exc

    if isinstance(payload, list):
        return [p for p in payload if isinstance(p, dict)]
    if isinstance(payload, dict):
        for key in ("data", "ad_accounts", "accounts"):
            if isinstance(payload.get(key), list):
                return [p for p in payload[key] if isinstance(p, dict)]
    return []


def discover_ad_accounts_via_graph(access_token: str) -> list[dict[str, Any]]:
    data = graph_get("me/adaccounts", access_token, {"fields": "id,account_id,name,account_status,currency"})
    return list(data.get("data") or [])


def discover_pages(access_token: str) -> list[dict[str, Any]]:
    data = graph_get("me/accounts", access_token, {"fields": "id,name,access_token,instagram_business_account"})
    return list(data.get("data") or [])


def discover_pixels(access_token: str, ad_account_id: str) -> list[dict[str, Any]]:
    act = normalize_ad_account_id(ad_account_id)
    if not act:
        return []
    data = graph_get(f"{act}/adspixels", access_token, {"fields": "id,name"})
    return list(data.get("data") or [])


def discover_assets(access_token: str) -> dict[str, Any]:
    """
    Auto-pick primary ad account, page, IG, and pixel.
    Prefers Ads MCP for accounts; falls back to Graph.
    """
    token_info = {}
    try:
        token_info = debug_token(access_token)
    except MetaDiscoveryError:
        token_info = {}

    accounts: list[dict[str, Any]] = []
    mcp_error = None
    try:
        accounts = discover_ad_accounts_via_mcp(access_token)
    except MetaDiscoveryError as exc:
        mcp_error = str(exc)
        accounts = discover_ad_accounts_via_graph(access_token)

    pages = discover_pages(access_token)

    primary_account = accounts[0] if accounts else {}
    ad_account_id = normalize_ad_account_id(
        str(
            primary_account.get("ad_account_id")
            or primary_account.get("account_id")
            or primary_account.get("id")
            or ""
        )
    )
    ad_account_name = primary_account.get("ad_account_name") or primary_account.get("name") or ""
    ad_account_currency = str(primary_account.get("currency") or "").upper()

    primary_page = pages[0] if pages else {}
    page_id = str(primary_page.get("id") or "")
    page_name = primary_page.get("name") or ""
    ig = primary_page.get("instagram_business_account") or {}
    ig_id = str(ig.get("id") or "") if isinstance(ig, dict) else ""

    pixels = discover_pixels(access_token, ad_account_id) if ad_account_id else []
    pixel_id = str(pixels[0].get("id") or "") if pixels else ""

    scopes = token_info.get("scopes") or []
    if isinstance(scopes, str):
        scopes = [s.strip() for s in scopes.split(",") if s.strip()]

    return {
        "ad_account_id": ad_account_id,
        "ad_account_name": ad_account_name,
        "ad_account_currency": ad_account_currency,
        "facebook_page_id": page_id,
        "facebook_page_name": page_name,
        "instagram_account_id": ig_id,
        "pixel_id": pixel_id,
        "scopes": scopes,
        "accounts_found": len(accounts),
        "pages_found": len(pages),
        "pixels_found": len(pixels),
        "mcp_error": mcp_error,
        "token_valid": bool(token_info.get("is_valid", True if accounts or pages else False)),
        "user_id": token_info.get("user_id"),
        "accounts": accounts[:10],
        "pages": [{"id": p.get("id"), "name": p.get("name")} for p in pages[:10]],
    }
