"""Human-readable summaries for assistant tool results."""

from __future__ import annotations

import json
from typing import Any


def format_tool_payload(name: str, result: Any) -> str:
    return json.dumps(
        {"summary": summarize_tool_result(name, result), "data": result},
        default=str,
    )


def summarize_tool_result(name: str, result: Any) -> str:
    if isinstance(result, dict) and result.get("error"):
        return f"Error: {result['error']}"

    if name == "suggest_audience":
        return _summarize_audience(result)
    if name == "list_campaigns":
        return _summarize_campaigns(result)
    if name == "create_local_campaign":
        return _summarize_local_campaign(result)
    if name == "create_campaign":
        return _summarize_create_campaign(result)
    if name == "create_ad_set":
        return _summarize_create_ad_set(result)
    if name == "search_interests":
        return _summarize_interests(result)
    if name == "get_dashboard_metrics":
        return _summarize_metrics(result)
    if name in {"pause_campaign", "activate_campaign"}:
        return f"Campaign {result.get('id', '')} is now {result.get('status', 'updated')}."
    return "Done."


def _summarize_audience(result: Any) -> str:
    if not isinstance(result, dict) or not result.get("ok"):
        return "Could not build audience targeting."

    demos = result.get("demographics") or {}
    geo = demos.get("geo_locations") or {}
    countries = ", ".join(geo.get("countries") or [])
    interests = result.get("interests") or []
    interest_lines = [
        f"  - {item.get('name', 'Unknown')} (id: {item.get('id', '?')})"
        for item in interests[:8]
    ]
    notes = result.get("notes") or []
    lines = [
        f"Audience: {result.get('summary') or 'Ready'}",
        f"Age: {demos.get('age_min', 18)}-{demos.get('age_max', 65)}",
        f"Countries: {countries or 'not set'}",
        f"Interests ({len(interests)} resolved):",
        *interest_lines,
    ]
    if notes:
        lines.append("Notes:")
        lines.extend(f"  - {note}" for note in notes[:3])
    lines.append("Use the returned targeting object for create_ad_set.")
    return "\n".join(lines)


def _summarize_campaigns(result: Any) -> str:
    campaigns = []
    if isinstance(result, dict):
        campaigns = result.get("results") or []
    elif isinstance(result, list):
        campaigns = result

    if not campaigns:
        return "No campaigns found in this ad account."

    lines = [f"{len(campaigns)} campaign(s):"]
    for item in campaigns[:10]:
        lines.append(
            f"  - {item.get('name', 'Unnamed')} | id={item.get('id')} | "
            f"{item.get('status', 'unknown')} | {item.get('objective', '')}"
        )
    if len(campaigns) > 10:
        lines.append(f"  ... and {len(campaigns) - 10} more")
    return "\n".join(lines)


def _summarize_local_campaign(result: Any) -> str:
    if not isinstance(result, dict) or not result.get("ok"):
        return "Could not create the local campaign playbook."
    campaign = result.get("campaign") or {}
    ad_set = result.get("ad_set") or {}
    audience = result.get("audience") or {}
    interests = audience.get("interests") or []
    parts = [
        f"Created PAUSED campaign '{campaign.get('name')}' (id: {campaign.get('id')}) "
        f"and ad set '{ad_set.get('name')}' (id: {ad_set.get('id')}) "
        f"with {len(interests)} resolved interest(s).",
        f"Performance goal: {ad_set.get('optimization_goal')}.",
    ]
    if ad_set.get("destination_type"):
        parts.append(f"Destination: {ad_set['destination_type']}.")
    if ad_set.get("placements"):
        parts.append(f"Placements: {', '.join(ad_set['placements'])}.")
    locations = audience.get("locations") or []
    if locations:
        names = ", ".join(str(loc.get("name")) for loc in locations if loc.get("name"))
        if names:
            parts.append(f"Locations: {names}.")
    for note in result.get("notes") or []:
        parts.append(f"Note: {note}")
    return " ".join(parts)


def _summarize_create_campaign(result: Any) -> str:
    if not isinstance(result, dict):
        return "Campaign created."
    campaign_id = result.get("id") or result.get("campaign_id")
    status = result.get("status", "PAUSED")
    name = result.get("name") or result.get("campaign_name") or "Campaign"
    return f"Created campaign '{name}' (id: {campaign_id}, status: {status})."


def _summarize_create_ad_set(result: Any) -> str:
    if not isinstance(result, dict):
        return "Ad set created."
    ad_set_id = result.get("id") or result.get("ad_set_id")
    name = result.get("name") or result.get("ad_set_name") or "Ad set"
    return f"Created ad set '{name}' (id: {ad_set_id}, status: PAUSED)."


def _summarize_interests(result: Any) -> str:
    interests = []
    if isinstance(result, dict):
        interests = result.get("interests") or []
    if not interests:
        return "No interests matched that search."
    lines = [f"{len(interests)} interest(s):"]
    for item in interests[:8]:
        lines.append(f"  - {item.get('name')} (id: {item.get('id')})")
    return "\n".join(lines)


def _summarize_metrics(result: Any) -> str:
    if not isinstance(result, dict):
        return "Dashboard metrics loaded."
    metrics = result.get("metrics") or result
    spend = metrics.get("spend")
    results_count = metrics.get("results")
    roas = metrics.get("roas")
    return (
        f"Dashboard metrics: spend={spend}, results={results_count}, roas={roas}"
    )
