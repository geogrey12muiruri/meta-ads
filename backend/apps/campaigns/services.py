"""Campaign services via Meta Marketing API (Graph)."""

from __future__ import annotations

from typing import Any

from apps.accounts.models import MetaConnection
from apps.accounts.oauth import normalize_ad_account_id
from apps.meta_graph import MetaGraphAuthError, MetaGraphClient, MetaGraphError

from .mappers import extract_entity_list, normalize_campaign


class CampaignServiceError(Exception):
    def __init__(self, message: str, *, status: int = 400):
        super().__init__(message)
        self.status = status


def _require_connection(connection: MetaConnection) -> str:
    if not connection.connected or not connection.access_token:
        raise CampaignServiceError("Meta account is not connected", status=400)
    if not connection.can_write_ads and "ads_read" not in (connection.scopes or []):
        raise CampaignServiceError(
            "Connection is missing ads_management or ads_read scope",
            status=403,
        )
    ad_account_id = normalize_ad_account_id(connection.ad_account_id)
    if not ad_account_id:
        raise CampaignServiceError("Ad account is not configured on this connection", status=400)
    return ad_account_id


def _graph_client(connection: MetaConnection) -> MetaGraphClient:
    return MetaGraphClient(connection.access_token)


def list_campaigns(connection: MetaConnection) -> list[dict[str, Any]]:
    ad_account_id = _require_connection(connection)
    try:
        with _graph_client(connection) as client:
            payload = client.list_campaigns(ad_account_id)
    except MetaGraphAuthError as exc:
        raise CampaignServiceError(str(exc), status=401) from exc
    except MetaGraphError as exc:
        raise CampaignServiceError(str(exc), status=502) from exc

    return [normalize_campaign(item) for item in extract_entity_list(payload)]


def get_campaign(connection: MetaConnection, campaign_id: str) -> dict[str, Any]:
    campaigns = list_campaigns(connection)
    for campaign in campaigns:
        if campaign["id"] == str(campaign_id):
            return campaign
    raise CampaignServiceError("Campaign not found", status=404)


def pause_campaign(connection: MetaConnection, campaign_id: str) -> dict[str, Any]:
    _require_connection(connection)
    try:
        with _graph_client(connection) as client:
            client.update_campaign(str(campaign_id), {"status": "PAUSED"})
    except MetaGraphAuthError as exc:
        raise CampaignServiceError(str(exc), status=401) from exc
    except MetaGraphError as exc:
        raise CampaignServiceError(str(exc), status=502) from exc

    return {"id": str(campaign_id), "status": "paused"}


def activate_campaign(connection: MetaConnection, campaign_id: str) -> dict[str, Any]:
    _require_connection(connection)
    try:
        with _graph_client(connection) as client:
            client.update_campaign(str(campaign_id), {"status": "ACTIVE"})
    except MetaGraphAuthError as exc:
        raise CampaignServiceError(str(exc), status=401) from exc
    except MetaGraphError as exc:
        raise CampaignServiceError(str(exc), status=502) from exc

    return {"id": str(campaign_id), "status": "active"}
