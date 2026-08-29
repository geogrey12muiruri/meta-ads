"""Map Meta ODAX objectives to compatible ad set performance goals.

Meta rejects an ad set when its optimization_goal is not valid for the parent
campaign objective, or when the goal needs an asset the account lacks
(OFFSITE_CONVERSIONS needs a Pixel, CONVERSATIONS needs a Page).
"""

from __future__ import annotations

from typing import Any

DESTINATION_WHATSAPP = "WHATSAPP"
DESTINATION_MESSENGER = "MESSENGER"
DESTINATION_WEBSITE = "WEBSITE"
DESTINATION_INSTAGRAM_DIRECT = "INSTAGRAM_DIRECT"
DESTINATION_PHONE_CALL = "PHONE_CALL"
DESTINATION_ON_AD = "ON_AD"

MESSAGING_DESTINATIONS = frozenset(
    {DESTINATION_WHATSAPP, DESTINATION_MESSENGER, DESTINATION_INSTAGRAM_DIRECT}
)

# Optimization goals Meta accepts per campaign objective.
OBJECTIVE_GOALS: dict[str, frozenset[str]] = {
    "OUTCOME_AWARENESS": frozenset(
        {"REACH", "IMPRESSIONS", "AD_RECALL_LIFT", "THRUPLAY"}
    ),
    "OUTCOME_TRAFFIC": frozenset(
        {"LINK_CLICKS", "LANDING_PAGE_VIEWS", "REACH", "IMPRESSIONS", "CONVERSATIONS"}
    ),
    "OUTCOME_ENGAGEMENT": frozenset(
        {
            "POST_ENGAGEMENT",
            "PAGE_LIKES",
            "EVENT_RESPONSES",
            "THRUPLAY",
            "CONVERSATIONS",
            "LINK_CLICKS",
            "REACH",
            "IMPRESSIONS",
            "LEAD_GENERATION",
        }
    ),
    "OUTCOME_LEADS": frozenset(
        {"LEAD_GENERATION", "QUALITY_LEAD", "OFFSITE_CONVERSIONS", "CONVERSATIONS", "LINK_CLICKS"}
    ),
    "OUTCOME_SALES": frozenset(
        {"OFFSITE_CONVERSIONS", "VALUE", "CONVERSATIONS", "LINK_CLICKS", "LANDING_PAGE_VIEWS", "REACH"}
    ),
    "OUTCOME_APP_PROMOTION": frozenset(
        {"APP_INSTALLS", "LINK_CLICKS", "OFFSITE_CONVERSIONS", "VALUE"}
    ),
}

# Fallback when the objective's preferred goal needs an unavailable asset.
_SAFE_GOALS: dict[str, str] = {
    "OUTCOME_AWARENESS": "REACH",
    "OUTCOME_TRAFFIC": "LINK_CLICKS",
    "OUTCOME_ENGAGEMENT": "POST_ENGAGEMENT",
    "OUTCOME_LEADS": "LINK_CLICKS",
    "OUTCOME_SALES": "LINK_CLICKS",
    "OUTCOME_APP_PROMOTION": "LINK_CLICKS",
}

# Goals that only work when the account has a Pixel (or other dataset).
PIXEL_GOALS = frozenset({"OFFSITE_CONVERSIONS", "VALUE"})

# Goals that require a Page on promoted_object.
PAGE_GOALS = frozenset({"CONVERSATIONS", "PAGE_LIKES"})


def normalize_destination_type(value: Any) -> str:
    """Accept free text like 'whatsapp messages' and map it to a Meta enum."""
    token = str(value or "").strip().upper().replace("-", "_").replace(" ", "_")
    if not token:
        return ""
    if "WHATSAPP" in token or token in {"WA", "WHATS_APP"}:
        return DESTINATION_WHATSAPP
    if "INSTAGRAM" in token and "DIRECT" in token:
        return DESTINATION_INSTAGRAM_DIRECT
    if "MESSENGER" in token or token == "DM":
        return DESTINATION_MESSENGER
    if "CALL" in token or "PHONE" in token:
        return DESTINATION_PHONE_CALL
    if "WEBSITE" in token or "SITE" in token or "LINK" in token:
        return DESTINATION_WEBSITE
    if token in {DESTINATION_ON_AD, "INSTANT_FORM", "ON_AD_FORM"}:
        return DESTINATION_ON_AD
    return token


def infer_optimization_goal(
    objective: str,
    *,
    destination_type: str = "",
    has_pixel: bool = False,
    has_page: bool = False,
) -> str:
    """Pick a performance goal Meta accepts for this objective and account."""
    objective = (objective or "").strip().upper()
    destination = normalize_destination_type(destination_type)
    allowed = OBJECTIVE_GOALS.get(objective, frozenset())

    if destination in MESSAGING_DESTINATIONS and has_page and "CONVERSATIONS" in allowed:
        return "CONVERSATIONS"

    preferred = {
        "OUTCOME_AWARENESS": "REACH",
        "OUTCOME_TRAFFIC": "LINK_CLICKS",
        "OUTCOME_ENGAGEMENT": "POST_ENGAGEMENT",
        "OUTCOME_LEADS": "LEAD_GENERATION",
        "OUTCOME_SALES": "OFFSITE_CONVERSIONS",
        "OUTCOME_APP_PROMOTION": "APP_INSTALLS",
    }.get(objective, "LINK_CLICKS")

    if preferred in PIXEL_GOALS and not has_pixel:
        return _SAFE_GOALS.get(objective, "LINK_CLICKS")
    if preferred in PAGE_GOALS and not has_page:
        return _SAFE_GOALS.get(objective, "LINK_CLICKS")
    return preferred


def resolve_optimization_goal(
    objective: str,
    *,
    requested_goal: str = "",
    destination_type: str = "",
    has_pixel: bool = False,
    has_page: bool = False,
) -> tuple[str, str]:
    """
    Return (goal, note). Falls back to a compatible goal instead of letting Meta
    reject the ad set with "You can't use the selected performance goal".
    """
    objective = (objective or "").strip().upper()
    allowed = OBJECTIVE_GOALS.get(objective, frozenset())
    requested = (requested_goal or "").strip().upper()

    if not requested:
        goal = infer_optimization_goal(
            objective,
            destination_type=destination_type,
            has_pixel=has_pixel,
            has_page=has_page,
        )
        return goal, ""

    if allowed and requested not in allowed:
        goal = infer_optimization_goal(
            objective,
            destination_type=destination_type,
            has_pixel=has_pixel,
            has_page=has_page,
        )
        return goal, f"{requested} is not valid for {objective}; used {goal} instead."

    if requested in PIXEL_GOALS and not has_pixel:
        goal = _SAFE_GOALS.get(objective, "LINK_CLICKS")
        return goal, (
            f"{requested} needs a Meta Pixel on this ad account; used {goal} instead. "
            "Connect a Pixel to optimize for conversions."
        )

    if requested in PAGE_GOALS and not has_page:
        goal = _SAFE_GOALS.get(objective, "LINK_CLICKS")
        return goal, f"{requested} needs a Facebook Page; used {goal} instead."

    return requested, ""


def build_promoted_object(
    *,
    optimization_goal: str,
    destination_type: str = "",
    page_id: str = "",
    pixel_id: str = "",
    custom_event_type: str = "PURCHASE",
    application_id: str = "",
) -> dict[str, Any]:
    """Build the promoted_object Meta requires for the chosen performance goal."""
    goal = (optimization_goal or "").strip().upper()
    destination = normalize_destination_type(destination_type)

    if goal == "CONVERSATIONS" or destination in MESSAGING_DESTINATIONS:
        return {"page_id": page_id} if page_id else {}

    if goal in PIXEL_GOALS:
        if not pixel_id:
            return {}
        return {"pixel_id": pixel_id, "custom_event_type": custom_event_type}

    if goal == "PAGE_LIKES":
        return {"page_id": page_id} if page_id else {}

    if goal == "APP_INSTALLS" and application_id:
        return {"application_id": application_id}

    return {}
