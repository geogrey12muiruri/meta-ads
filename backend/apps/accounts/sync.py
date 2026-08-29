"""Persist discovered Meta assets onto MetaConnection and optional .env token."""

from __future__ import annotations

import os
from pathlib import Path

from django.conf import settings
from django.utils import timezone

from .discovery import MetaDiscoveryError, discover_assets, exchange_code_for_token, extend_user_token
from .models import MetaConnection
from .oauth import scopes_include_ads_mcp


def apply_discovery(connection: MetaConnection, access_token: str, *, persist_env: bool = False) -> dict:
    assets = discover_assets(access_token)
    scopes = assets.get("scopes") or list(settings.META_OAUTH_SCOPES)

    # If debug_token didn't return scopes, keep required MCP scope assumed from OAuth request
    if not scopes_include_ads_mcp(scopes):
        scopes = list(dict.fromkeys([*scopes, *settings.META_OAUTH_SCOPES]))

    connection.mark_connected(access_token=access_token, scopes=scopes)
    connection.ad_account_id = assets.get("ad_account_id") or connection.ad_account_id
    connection.ad_account_name = assets.get("ad_account_name") or ""
    connection.ad_account_currency = assets.get("ad_account_currency") or ""
    connection.facebook_page_id = assets.get("facebook_page_id") or ""
    connection.facebook_page_name = assets.get("facebook_page_name") or ""
    connection.instagram_account_id = assets.get("instagram_account_id") or ""
    connection.pixel_id = assets.get("pixel_id") or ""
    connection.token_expires_at = None
    connection.save()

    if persist_env:
        write_access_token_to_env(access_token)

    return {
        "connection_id": connection.id,
        "workspace_id": connection.workspace_id,
        "connected": connection.connected,
        "ad_account_id": connection.ad_account_id,
        "ad_account_name": connection.ad_account_name,
        "ad_account_currency": connection.ad_account_currency,
        "facebook_page_id": connection.facebook_page_id,
        "facebook_page_name": connection.facebook_page_name,
        "instagram_account_id": connection.instagram_account_id,
        "pixel_id": connection.pixel_id,
        "scopes": connection.scopes,
        "has_ads_mcp_management": connection.has_ads_mcp_management,
        "discovery": {
            "accounts_found": assets.get("accounts_found"),
            "pages_found": assets.get("pages_found"),
            "pixels_found": assets.get("pixels_found"),
            "ad_account_name": assets.get("ad_account_name"),
            "mcp_error": assets.get("mcp_error"),
            "token_valid": assets.get("token_valid"),
            "user_id": assets.get("user_id"),
        },
    }


def connect_from_oauth_code(connection: MetaConnection, code: str, *, persist_env: bool = True) -> dict:
    token_payload = exchange_code_for_token(code)
    access_token = token_payload["access_token"]
    try:
        extended = extend_user_token(access_token)
        access_token = extended["access_token"]
        expires_in = extended.get("expires_in")
    except MetaDiscoveryError:
        expires_in = token_payload.get("expires_in")

    result = apply_discovery(connection, access_token, persist_env=persist_env)
    if expires_in:
        connection.token_expires_at = timezone.now() + timezone.timedelta(seconds=int(expires_in))
        connection.save(update_fields=["token_expires_at", "updated_at"])
        result["expires_in"] = expires_in
    return result


def connect_from_env_token(connection: MetaConnection) -> dict:
    # Re-read .env each call so runserver picks up newly pasted tokens
    from dotenv import load_dotenv

    load_dotenv(Path(settings.BASE_DIR) / ".env", override=True)
    token = (os.getenv("META_ACCESS_TOKEN") or "").strip().strip('"')
    if not token:
        raise MetaDiscoveryError("META_ACCESS_TOKEN is empty in .env")
    return apply_discovery(connection, token, persist_env=False)


def write_access_token_to_env(access_token: str) -> None:
    """Update META_ACCESS_TOKEN in backend/.env (create key if missing)."""
    env_path = Path(settings.BASE_DIR) / ".env"
    if not env_path.exists():
        return
    lines = env_path.read_text().splitlines()
    key = "META_ACCESS_TOKEN="
    written = False
    new_lines = []
    for line in lines:
        if line.startswith(key) or line.startswith("META_ACCESS_TOKEN ="):
            new_lines.append(f'META_ACCESS_TOKEN="{access_token}"')
            written = True
        else:
            new_lines.append(line)
    if not written:
        if new_lines and new_lines[-1].strip():
            new_lines.append("")
        new_lines.append(f'META_ACCESS_TOKEN="{access_token}"')
    env_path.write_text("\n".join(new_lines) + "\n")
