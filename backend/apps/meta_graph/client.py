"""HTTP client for Meta Marketing API (Graph)."""

from __future__ import annotations

from typing import Any

import httpx
from django.conf import settings

from apps.accounts.oauth import normalize_ad_account_id

from .encoding import encode_graph_form
from .exceptions import MetaGraphAuthError, MetaGraphError

_DEFAULT_CAMPAIGN_FIELDS = [
    "id",
    "name",
    "status",
    "effective_status",
    "objective",
    "daily_budget",
    "lifetime_budget",
    "start_time",
    "stop_time",
    "spend",
]

_DEFAULT_CREATIVE_FIELDS = [
    "id",
    "name",
    "status",
    "title",
    "body",
    "image_url",
    "thumbnail_url",
    "call_to_action_type",
    "object_story_spec",
    "effective_object_story_id",
    "object_type",
]

_DEFAULT_AD_SET_FIELDS = [
    "id",
    "name",
    "status",
    "effective_status",
    "optimization_goal",
    "destination_type",
    "campaign_id",
    "campaign{id,name,objective,status}",
]


class MetaGraphClient:
    """Thin wrapper around graph.facebook.com Marketing API endpoints."""

    def __init__(
        self,
        access_token: str,
        *,
        base_url: str | None = None,
        timeout: float = 60.0,
        transport: httpx.BaseTransport | None = None,
    ):
        if not access_token:
            raise MetaGraphAuthError("Access token is required for Meta Graph API")
        self.access_token = access_token
        self.base_url = (base_url or settings.META_GRAPH_BASE).rstrip("/")
        self._client = httpx.Client(timeout=timeout, transport=transport)

    def close(self) -> None:
        self._client.close()

    def __enter__(self) -> MetaGraphClient:
        return self

    def __exit__(self, *args) -> None:
        self.close()

    def _request(
        self,
        method: str,
        path: str,
        *,
        params: dict[str, Any] | None = None,
        data: dict[str, Any] | None = None,
    ) -> dict[str, Any]:
        query = {"access_token": self.access_token, **(params or {})}
        url = f"{self.base_url}/{path.lstrip('/')}"
        encoded = encode_graph_form(data) if data else None

        try:
            response = self._client.request(method, url, params=query, data=encoded)
        except httpx.HTTPError as exc:
            raise MetaGraphError(f"Graph transport error: {exc}") from exc

        try:
            body = response.json()
        except ValueError as exc:
            raise MetaGraphError(
                f"Graph returned non-JSON HTTP {response.status_code}: {response.text[:300]}"
            ) from exc

        if response.status_code == 401 or body.get("error", {}).get("code") in {190, 102}:
            err = body.get("error", {})
            raise MetaGraphAuthError(
                err.get("message") or "Graph rejected the access token",
                code=err.get("code"),
                raw=err,
            )

        if response.status_code >= 400 or "error" in body:
            err = body.get("error", {})
            message = err.get("error_user_msg") or err.get("message") or f"Graph HTTP {response.status_code}"
            raise MetaGraphError(
                message,
                code=err.get("code"),
                raw=err,
            )

        return body

    def create_campaign(self, ad_account_id: str, payload: dict[str, Any]) -> dict[str, Any]:
        act = normalize_ad_account_id(ad_account_id)
        return self._request("POST", f"{act}/campaigns", data=payload)

    def create_ad_set(self, ad_account_id: str, payload: dict[str, Any]) -> dict[str, Any]:
        act = normalize_ad_account_id(ad_account_id)
        return self._request("POST", f"{act}/adsets", data=payload)

    def list_campaigns(
        self,
        ad_account_id: str,
        *,
        fields: list[str] | None = None,
        limit: int = 50,
    ) -> dict[str, Any]:
        act = normalize_ad_account_id(ad_account_id)
        return self._request(
            "GET",
            f"{act}/campaigns",
            params={
                "fields": ",".join(fields or _DEFAULT_CAMPAIGN_FIELDS),
                "limit": limit,
            },
        )

    def update_campaign(self, campaign_id: str, fields: dict[str, Any]) -> dict[str, Any]:
        return self._request("POST", str(campaign_id), data=fields)

    def list_ad_creatives(
        self,
        ad_account_id: str,
        *,
        fields: list[str] | None = None,
        limit: int = 50,
    ) -> dict[str, Any]:
        act = normalize_ad_account_id(ad_account_id)
        return self._request(
            "GET",
            f"{act}/adcreatives",
            params={
                "fields": ",".join(fields or _DEFAULT_CREATIVE_FIELDS),
                "limit": limit,
            },
        )

    def list_ad_sets(
        self,
        ad_account_id: str,
        *,
        fields: list[str] | None = None,
        limit: int = 50,
    ) -> dict[str, Any]:
        act = normalize_ad_account_id(ad_account_id)
        return self._request(
            "GET",
            f"{act}/adsets",
            params={
                "fields": ",".join(fields or _DEFAULT_AD_SET_FIELDS),
                "limit": limit,
            },
        )

    def create_ad(self, ad_account_id: str, payload: dict[str, Any]) -> dict[str, Any]:
        act = normalize_ad_account_id(ad_account_id)
        return self._request("POST", f"{act}/ads", data=payload)

    def update_ad_set(self, ad_set_id: str, fields: dict[str, Any]) -> dict[str, Any]:
        return self._request("POST", str(ad_set_id), data=fields)

    def get_insights(
        self,
        ad_account_id: str,
        *,
        date_preset: str = "last_7d",
        level: str = "campaign",
        fields: list[str] | None = None,
    ) -> dict[str, Any]:
        act = normalize_ad_account_id(ad_account_id)
        return self._request(
            "GET",
            f"{act}/insights",
            params={
                "date_preset": date_preset,
                "level": level,
                "fields": ",".join(
                    fields
                    or [
                        "campaign_id",
                        "campaign_name",
                        "spend",
                        "impressions",
                        "clicks",
                        "actions",
                        "purchase_roas",
                    ]
                ),
            },
        )
