"""Map Meta ad creative and ad set payloads to Ad Assistant API shapes."""

from __future__ import annotations

from typing import Any

from apps.campaigns.mappers import map_status

_CTA_LABELS = {
    "SHOP_NOW": "Shop Now",
    "BOOK_TRAVEL": "Book Now",
    "BOOK_NOW": "Book Now",
    "LEARN_MORE": "Learn More",
    "SIGN_UP": "Sign Up",
    "WHATSAPP_MESSAGE": "Send WhatsApp Message",
    "MESSAGE_PAGE": "Send Message",
    "GET_OFFER": "Get Offer",
    "GET_QUOTE": "Get Quote",
    "CONTACT_US": "Contact Us",
    "APPLY_NOW": "Apply Now",
    "DOWNLOAD": "Download",
    "ORDER_NOW": "Order Now",
    "CALL_NOW": "Call Now",
    "SUBSCRIBE": "Subscribe",
    "NO_BUTTON": "No Button",
}


def humanize_cta(raw: str | None) -> str:
    if not raw:
        return "Learn More"
    return _CTA_LABELS.get(raw.upper(), raw.replace("_", " ").title())


def _story_link_data(spec: Any) -> dict[str, Any]:
    """Pull the link/video/photo block out of object_story_spec."""
    if not isinstance(spec, dict):
        return {}
    for key in ("link_data", "video_data", "photo_data", "template_data"):
        block = spec.get(key)
        if isinstance(block, dict):
            return block
    return {}


def normalize_creative(raw: dict[str, Any]) -> dict[str, Any]:
    """Flatten a Meta ad creative into the shape the creatives page renders."""
    spec = raw.get("object_story_spec") or {}
    story = _story_link_data(spec)
    cta = story.get("call_to_action") or {}

    headline = raw.get("title") or story.get("name") or raw.get("name") or "Untitled creative"
    body = raw.get("body") or story.get("message") or story.get("description") or ""
    # Prefer full-resolution sources; thumbnail_url is a small crop Meta always returns.
    image = (
        raw.get("image_url")
        or story.get("picture")
        or story.get("image_url")
        or raw.get("thumbnail_url")
        or ""
    )

    return {
        "id": str(raw.get("id", "")),
        "name": raw.get("name") or headline,
        "headline": headline,
        "primaryText": body,
        "cta": humanize_cta(cta.get("type") or raw.get("call_to_action_type")),
        "status": map_status(raw.get("status")),
        "imageUrl": image,
        "thumbnailUrl": raw.get("thumbnail_url") or image,
        "pageId": str(spec.get("page_id") or ""),
        "objectType": raw.get("object_type") or "",
        # Performance lives on insights, not the creative object itself.
        "spend": 0,
        "results": 0,
        "ctr": 0,
        "campaignIds": [],
    }


def normalize_ad_set(raw: dict[str, Any]) -> dict[str, Any]:
    """Flatten an ad set into a publish target option."""
    campaign = raw.get("campaign") if isinstance(raw.get("campaign"), dict) else {}
    return {
        "id": str(raw.get("id", "")),
        "name": raw.get("name") or "Untitled ad set",
        "status": map_status(raw.get("status") or raw.get("effective_status")),
        "optimizationGoal": raw.get("optimization_goal") or "",
        "destinationType": raw.get("destination_type") or "",
        "campaignId": str(raw.get("campaign_id") or campaign.get("id") or ""),
        "campaignName": campaign.get("name") or "",
        "campaignObjective": campaign.get("objective") or "",
    }
