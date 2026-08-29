"""Resolve place names to Meta ad geolocation keys via Graph search."""

from __future__ import annotations

from typing import Any

import httpx
from django.conf import settings

from .exceptions import MetaGraphError

# Meta groups geolocations by type; cities carry a `key`, countries a 2-letter code.
_LOCATION_TYPES = ("city", "region", "country", "zip", "geo_market", "neighborhood")


def search_ad_geolocations(
    query: str,
    *,
    access_token: str,
    location_types: tuple[str, ...] = _LOCATION_TYPES,
    limit: int = 10,
) -> list[dict[str, Any]]:
    """Search Meta ad geolocations. Returns key, name, type, and country code."""
    q = (query or "").strip()
    if not q:
        return []

    url = f"{settings.META_GRAPH_BASE}/search"
    params: list[tuple[str, Any]] = [
        ("type", "adgeolocation"),
        ("q", q),
        ("limit", min(max(limit, 1), 25)),
        ("access_token", access_token),
    ]
    for location_type in location_types:
        params.append(("location_types[]", location_type))

    try:
        response = httpx.get(url, params=params, timeout=30.0)
    except httpx.HTTPError as exc:
        raise MetaGraphError(f"Geolocation search failed: {exc}") from exc

    data = response.json()
    if response.status_code >= 400 or "error" in data:
        err = data.get("error", {})
        raise MetaGraphError(err.get("message") or f"Graph HTTP {response.status_code}")

    results = []
    for item in data.get("data") or []:
        results.append(
            {
                "key": str(item.get("key") or ""),
                "name": item.get("name"),
                "type": item.get("type"),
                "country_code": item.get("country_code"),
                "country_name": item.get("country_name"),
                "region": item.get("region"),
                "supports_region": item.get("supports_region"),
            }
        )
    return results


def build_geo_locations(
    locations: list[dict[str, Any]],
    *,
    radius_miles: int = 15,
) -> dict[str, Any]:
    """Group resolved geolocations into a Meta targeting geo_locations block."""
    geo: dict[str, Any] = {}
    for item in locations:
        key = item.get("key")
        location_type = (item.get("type") or "").lower()
        if not key:
            continue
        if location_type == "country":
            geo.setdefault("countries", [])
            code = item.get("country_code") or key
            if code not in geo["countries"]:
                geo["countries"].append(code)
        elif location_type == "city":
            geo.setdefault("cities", [])
            if not any(c["key"] == key for c in geo["cities"]):
                geo["cities"].append(
                    {"key": key, "radius": radius_miles, "distance_unit": "mile"}
                )
        elif location_type == "region":
            geo.setdefault("regions", [])
            if not any(r["key"] == key for r in geo["regions"]):
                geo["regions"].append({"key": key})
        elif location_type == "zip":
            geo.setdefault("zips", [])
            if not any(z["key"] == key for z in geo["zips"]):
                geo["zips"].append({"key": key})
    return geo


def resolve_locations(
    names: list[str],
    *,
    access_token: str,
    radius_miles: int = 15,
) -> tuple[dict[str, Any], list[dict[str, Any]]]:
    """Resolve place names to a geo_locations block plus the matches used."""
    matched: list[dict[str, Any]] = []
    for name in names:
        results = search_ad_geolocations(name, access_token=access_token, limit=5)
        if results:
            matched.append(results[0])
    return build_geo_locations(matched, radius_miles=radius_miles), matched


def merge_geo_locations(base: dict[str, Any], extra: dict[str, Any]) -> dict[str, Any]:
    """
    Merge resolved locations into existing targeting geo.

    City-level targeting replaces the broad country list so "Nairobi" does not
    silently expand to all of Kenya.
    """
    if not extra:
        return base
    merged = dict(base or {})
    for key, value in extra.items():
        merged[key] = value
    if extra.get("cities") or extra.get("regions") or extra.get("zips"):
        merged.pop("countries", None)
    return merged
