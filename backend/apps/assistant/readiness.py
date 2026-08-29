"""Pre-flight checks before the assistant runs Meta Ads MCP tools."""

from __future__ import annotations

from datetime import datetime, timezone
from typing import Any

from django.conf import settings

from apps.accounts.models import MetaConnection
from apps.accounts.oauth import normalize_ad_account_id


def assess_connection_readiness(connection: MetaConnection) -> dict[str, Any]:
    """
    Return structured readiness for the assistant and API consumers.

    blockers: must fix before write tools can succeed
    warnings: may cause partial failures (e.g. missing page for promoted_object)
    context: facts injected into the agent system prompt
    """
    blockers: list[str] = []
    warnings: list[str] = []

    if not connection.connected or not (connection.access_token or "").strip():
        blockers.append("Meta account is not connected. Connect via Settings → Facebook OAuth.")

    if not connection.has_ads_mcp_management:
        blockers.append(
            "Token is missing ads_mcp_management scope. Reconnect with the Ads MCP use case enabled."
        )

    ad_account_id = normalize_ad_account_id(connection.ad_account_id)
    if not ad_account_id:
        blockers.append(
            "No ad account is linked to this workspace. Reconnect Meta or sync from Settings."
        )

    if connection.token_expires_at:
        expires = connection.token_expires_at
        if expires.tzinfo is None:
            expires = expires.replace(tzinfo=timezone.utc)
        if expires <= datetime.now(timezone.utc):
            blockers.append("Meta access token has expired. Reconnect Facebook in Settings.")

    if not connection.facebook_page_id:
        warnings.append(
            "No Facebook Page is linked. Page-promoted ad sets may fail until a Page is connected."
        )

    if not connection.pixel_id:
        warnings.append(
            "No Meta Pixel is linked. Conversion/sales optimization may be limited."
        )

    if not settings.OPENAI_API_KEY:
        blockers.append("OPENAI_API_KEY is not configured on the server.")

    currency = (connection.ad_account_currency or "").strip().upper()
    budget_note = (
        f"Budget tool fields are in {currency} minor units "
        f"(e.g. 7000 {currency or 'account currency'} → 700000)."
        if currency
        else "Budget tool fields are in account currency minor units (e.g. 7000 KES → 700000)."
    )

    context = {
        "ad_account_id": ad_account_id or None,
        "ad_account_name": connection.ad_account_name or None,
        "ad_account_currency": currency or None,
        "facebook_page_id": connection.facebook_page_id or None,
        "facebook_page_name": connection.facebook_page_name or None,
        "instagram_account_id": connection.instagram_account_id or None,
        "pixel_id": connection.pixel_id or None,
        "scopes": list(connection.scopes or []),
        "budget_note": budget_note,
    }

    return {
        "ready": not blockers,
        "blockers": blockers,
        "warnings": warnings,
        "context": context,
    }


def readiness_prompt_block(readiness: dict[str, Any]) -> str:
    """Compact facts for the LLM system prompt."""
    ctx = readiness.get("context") or {}
    lines = [
        "Connected workspace context (use automatically; never ask the user for these):",
        f"- ad_account_id: {ctx.get('ad_account_id') or 'MISSING'}",
        f"- ad_account_currency: {ctx.get('ad_account_currency') or 'unknown'}",
        f"- facebook_page_id: {ctx.get('facebook_page_id') or 'none'}",
        f"- pixel_id: {ctx.get('pixel_id') or 'none'}",
        f"- {ctx.get('budget_note')}",
    ]
    for warning in readiness.get("warnings") or []:
        lines.append(f"Warning: {warning}")
    for blocker in readiness.get("blockers") or []:
        lines.append(f"Blocker: {blocker}")
    return "\n".join(lines)
