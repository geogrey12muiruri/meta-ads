"""Resolve Meta ad interest keywords to real interest IDs via Graph API.

Never invent interest IDs — always search first (Ads MCP targeting rule).
"""

from __future__ import annotations

from typing import Any

import httpx
from django.conf import settings


class InterestSearchError(Exception):
    pass


def search_ad_interests(
    query: str,
    *,
    access_token: str,
    limit: int = 10,
    locale: str = "en_US",
) -> list[dict[str, Any]]:
    """Search Meta targeting interests. Returns id, name, audience_size, path."""
    q = (query or "").strip()
    if not q:
        return []

    url = f"{settings.META_GRAPH_BASE}/search"
    params = {
        "type": "adinterest",
        "q": q,
        "limit": min(max(limit, 1), 25),
        "locale": locale,
        "access_token": access_token,
    }
    try:
        response = httpx.get(url, params=params, timeout=30.0)
    except httpx.HTTPError as exc:
        raise InterestSearchError(f"Interest search failed: {exc}") from exc

    data = response.json()
    if response.status_code >= 400 or "error" in data:
        err = data.get("error", {})
        raise InterestSearchError(err.get("message") or f"Graph HTTP {response.status_code}")

    results = []
    for item in data.get("data") or []:
        results.append(
            {
                "id": str(item.get("id")),
                "name": item.get("name"),
                "audience_size": item.get("audience_size") or item.get("audience_size_lower_bound"),
                "audience_size_upper": item.get("audience_size_upper_bound"),
                "path": item.get("path") or [],
                "topic": item.get("topic"),
            }
        )
    return results


def resolve_interest_keywords(
    keywords: list[str],
    *,
    access_token: str,
    per_keyword_limit: int = 3,
) -> list[dict[str, Any]]:
    """Map free-text keywords to concrete Meta interest objects (deduped by id)."""
    seen: set[str] = set()
    resolved: list[dict[str, Any]] = []
    for keyword in keywords:
        matches = search_ad_interests(
            keyword,
            access_token=access_token,
            limit=per_keyword_limit,
        )
        for match in matches:
            iid = match["id"]
            if iid in seen:
                continue
            seen.add(iid)
            resolved.append({**match, "query": keyword})
    return resolved


def build_flexible_spec(interests: list[dict[str, Any]]) -> list[dict[str, Any]]:
    """Build targeting.flexible_spec entry from resolved interests."""
    if not interests:
        return []
    return [
        {
            "interests": [
                {"id": i["id"], "name": i.get("name")}
                for i in interests
                if i.get("id")
            ]
        }
    ]
