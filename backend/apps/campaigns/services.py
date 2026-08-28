"""Campaign services that talk to Meta Ads MCP."""

from __future__ import annotations

from typing import Any

from apps.accounts.models import MetaConnection
from apps.accounts.oauth import normalize_ad_account_id
from apps.mcp_client import MetaAdsMCPAuthError, MetaAdsMCPClient, MetaAdsMCPError

from .mappers import extract_entity_list, normalize_campaign


class CampaignServiceError(Exception):
    def __init__(self, message: str, *, status: int = 400):
        super().__init__(message)
        self.status = status


def _client_for(connection: MetaConnection) -> MetaAdsMCPClient:
    if not connection.connected or not connection.access_token:
        raise CampaignServiceError("Meta account is not connected", status=400)
    if not connection.has_ads_mcp_management:
        raise CampaignServiceError(
            "Connection is missing ads_mcp_management scope",
            status=403,
        )
    return MetaAdsMCPClient(connection.access_token)


def list_campaigns(connection: MetaConnection) -> list[dict[str, Any]]:
    ad_account_id = normalize_ad_account_id(connection.ad_account_id)
    if not ad_account_id:
        raise CampaignServiceError("Ad account is not configured on this connection", status=400)

    try:
        with _client_for(connection) as client:
            payload = client.get_campaigns(ad_account_id)
    except MetaAdsMCPAuthError as exc:
        raise CampaignServiceError(str(exc), status=401) from exc
    except MetaAdsMCPError as exc:
        raise CampaignServiceError(str(exc), status=502) from exc

    return [normalize_campaign(item) for item in extract_entity_list(payload)]


def get_campaign(connection: MetaConnection, campaign_id: str) -> dict[str, Any]:
    campaigns = list_campaigns(connection)
    for campaign in campaigns:
        if campaign["id"] == str(campaign_id):
            return campaign
    raise CampaignServiceError("Campaign not found", status=404)


def pause_campaign(connection: MetaConnection, campaign_id: str) -> dict[str, Any]:
    ad_account_id = normalize_ad_account_id(connection.ad_account_id)
    try:
        with _client_for(connection) as client:
            client.update_entity(
                ad_account_id=ad_account_id,
                entity_id=str(campaign_id),
                entity_type="campaign",
                status="PAUSED",
            )
    except MetaAdsMCPAuthError as exc:
        raise CampaignServiceError(str(exc), status=401) from exc
    except MetaAdsMCPError as exc:
        raise CampaignServiceError(str(exc), status=502) from exc

    return {"id": str(campaign_id), "status": "paused"}


def activate_campaign(connection: MetaConnection, campaign_id: str) -> dict[str, Any]:
    ad_account_id = normalize_ad_account_id(connection.ad_account_id)
    try:
        with _client_for(connection) as client:
            client.update_entity(
                ad_account_id=ad_account_id,
                entity_id=str(campaign_id),
                entity_type="campaign",
                status="ACTIVE",
            )
    except MetaAdsMCPAuthError as exc:
        raise CampaignServiceError(str(exc), status=401) from exc
    except MetaAdsMCPError as exc:
        raise CampaignServiceError(str(exc), status=502) from exc

    return {"id": str(campaign_id), "status": "active"}
