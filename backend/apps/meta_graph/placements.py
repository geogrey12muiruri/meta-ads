"""Normalize ad placements into Meta targeting publisher platforms."""

from __future__ import annotations

from typing import Any

VALID_PLATFORMS = ("facebook", "instagram", "audience_network", "messenger", "threads")

_ALIASES = {
    "fb": "facebook",
    "facebook": "facebook",
    "ig": "instagram",
    "insta": "instagram",
    "instagram": "instagram",
    "an": "audience_network",
    "audience network": "audience_network",
    "audience_network": "audience_network",
    "messenger": "messenger",
    "threads": "threads",
}

# Meta rejects an ad set when a platform is listed without its positions.
_DEFAULT_POSITIONS = {
    "facebook": ("facebook_positions", ["feed", "video_feeds", "story", "marketplace"]),
    "instagram": ("instagram_positions", ["stream", "story", "reels", "explore"]),
    "messenger": ("messenger_positions", ["messenger_home", "story"]),
    "audience_network": ("audience_network_positions", ["classic", "rewarded_video"]),
}


def normalize_publisher_platforms(value: Any) -> list[str]:
    """Accept 'facebook', ['Facebook','IG'], or 'facebook, instagram'."""
    if value is None:
        return []
    if isinstance(value, str):
        items = [part.strip() for part in value.replace("+", ",").split(",")]
    elif isinstance(value, (list, tuple, set)):
        items = [str(part).strip() for part in value]
    else:
        return []

    platforms: list[str] = []
    for item in items:
        key = item.lower()
        mapped = _ALIASES.get(key)
        if mapped and mapped not in platforms:
            platforms.append(mapped)
    return platforms


def apply_placements(targeting: dict[str, Any], placements: Any) -> dict[str, Any]:
    """Return targeting with publisher_platforms and matching positions applied."""
    platforms = normalize_publisher_platforms(placements)
    if not platforms:
        return targeting

    updated = dict(targeting)
    updated["publisher_platforms"] = platforms
    for platform in platforms:
        position_key, defaults = _DEFAULT_POSITIONS.get(platform, (None, None))
        if position_key and position_key not in updated:
            updated[position_key] = list(defaults)
    return updated
