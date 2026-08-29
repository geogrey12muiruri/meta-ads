"""List Meta ad creatives and publish one into an ad set as a live ad."""

from __future__ import annotations

from typing import Any

from apps.accounts.models import MetaConnection
from apps.accounts.oauth import normalize_ad_account_id
from apps.campaigns.mappers import extract_entity_list
from apps.meta_graph import MetaGraphAuthError, MetaGraphClient, MetaGraphError

from .mappers import normalize_ad_set, normalize_creative


class CreativeServiceError(Exception):
    def __init__(self, message: str, *, status: int = 400):
        super().__init__(message)
        self.status = status


def _require_read(connection: MetaConnection) -> str:
    if not connection.connected or not connection.access_token:
        raise CreativeServiceError("Meta account is not connected", status=400)
    if not connection.can_write_ads and "ads_read" not in (connection.scopes or []):
        raise CreativeServiceError(
            "Connection is missing ads_management or ads_read scope",
            status=403,
        )
    ad_account_id = normalize_ad_account_id(connection.ad_account_id)
    if not ad_account_id:
        raise CreativeServiceError("Ad account is not configured on this connection", status=400)
    return ad_account_id


def _require_write(connection: MetaConnection) -> str:
    ad_account_id = _require_read(connection)
    if not connection.can_write_ads:
        raise CreativeServiceError(
            "Missing ads_management scope. Reconnect Facebook in Settings to publish ads.",
            status=403,
        )
    return ad_account_id


def _graph_error(exc: Exception) -> CreativeServiceError:
    status = 401 if isinstance(exc, MetaGraphAuthError) else 502
    return CreativeServiceError(str(exc), status=status)


def list_creatives(connection: MetaConnection) -> list[dict[str, Any]]:
    ad_account_id = _require_read(connection)
    try:
        with MetaGraphClient(connection.access_token) as client:
            payload = client.list_ad_creatives(ad_account_id)
    except (MetaGraphAuthError, MetaGraphError) as exc:
        raise _graph_error(exc) from exc

    return [normalize_creative(item) for item in extract_entity_list(payload)]


def list_publish_targets(connection: MetaConnection) -> list[dict[str, Any]]:
    """Ad sets a creative can be published into."""
    ad_account_id = _require_read(connection)
    try:
        with MetaGraphClient(connection.access_token) as client:
            payload = client.list_ad_sets(ad_account_id)
    except (MetaGraphAuthError, MetaGraphError) as exc:
        raise _graph_error(exc) from exc

    return [normalize_ad_set(item) for item in extract_entity_list(payload)]


def publish_creative(
    connection: MetaConnection,
    *,
    creative_id: str,
    ad_set_id: str,
    ad_name: str = "",
    activate: bool = False,
) -> dict[str, Any]:
    """
    Attach a creative to an ad set as a new ad.

    The ad is created PAUSED unless `activate` is set. Activating also flips the
    parent ad set live, since an ACTIVE ad under a paused ad set never delivers.
    """
    ad_account_id = _require_write(connection)
    if not creative_id:
        raise CreativeServiceError("creative_id is required", status=400)
    if not ad_set_id:
        raise CreativeServiceError("ad_set_id is required", status=400)

    status = "ACTIVE" if activate else "PAUSED"
    payload = {
        "name": ad_name.strip() or f"Ad {creative_id}",
        "adset_id": str(ad_set_id),
        "creative": {"creative_id": str(creative_id)},
        "status": status,
    }

    try:
        with MetaGraphClient(connection.access_token) as client:
            result = client.create_ad(ad_account_id, payload)
            ad_id = str(result.get("id") or "")
            if activate and ad_id:
                client.update_ad_set(str(ad_set_id), {"status": "ACTIVE"})
    except (MetaGraphAuthError, MetaGraphError) as exc:
        raise _graph_error(exc) from exc

    if not ad_id:
        raise CreativeServiceError(
            "Ad was created but Meta returned no id.",
            status=502,
        )

    return {
        "id": ad_id,
        "name": payload["name"],
        "status": status.lower(),
        "creativeId": str(creative_id),
        "adSetId": str(ad_set_id),
        "activated": activate,
    }
