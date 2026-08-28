"""OpenAI-assisted audience generation with Graph-validated interest IDs."""

from __future__ import annotations

import json
from typing import Any

from django.conf import settings
from openai import OpenAI

from .interests import InterestSearchError, build_flexible_spec, resolve_interest_keywords

AUDIENCE_SYSTEM = """You are a Meta Ads audience strategist.
Given a product/campaign brief, propose targeting demographics and interest KEYWORDS
(not interest IDs — IDs are resolved separately via Meta Graph search).

Return ONLY valid JSON with this shape:
{
  "summary": "one sentence",
  "demographics": {
    "age_min": 18,
    "age_max": 65,
    "genders": [1, 2],
    "geo_locations": {"countries": ["KE"]},
    "locales": []
  },
  "interest_keywords": ["keyword1", "keyword2"],
  "exclusions_keywords": [],
  "notes": ["short rationale"]
}

Rules:
- genders: 1=male, 2=female; omit or use [1,2] for all
- Prefer ISO country codes matching the brief
- age_min >= 18
- interest_keywords: 4-8 specific, searchable Meta interest phrases
- Never invent numeric interest IDs
"""


def _openai_client() -> OpenAI:
    key = settings.OPENAI_API_KEY
    if not key:
        raise RuntimeError("OPENAI_API_KEY is not set in .env")
    return OpenAI(api_key=key)


def propose_audience_plan(brief: str, *, model: str | None = None) -> dict[str, Any]:
    client = _openai_client()
    response = client.chat.completions.create(
        model=model or settings.OPENAI_MODEL,
        temperature=0.3,
        response_format={"type": "json_object"},
        messages=[
            {"role": "system", "content": AUDIENCE_SYSTEM},
            {"role": "user", "content": brief},
        ],
    )
    content = response.choices[0].message.content or "{}"
    plan = json.loads(content)
    demos = plan.get("demographics") or {}
    demos.setdefault("age_min", 18)
    demos.setdefault("age_max", 65)
    demos.setdefault("genders", [1, 2])
    demos.setdefault("geo_locations", {"countries": ["US"]})
    plan["demographics"] = demos
    plan["interest_keywords"] = list(plan.get("interest_keywords") or [])
    return plan


def suggest_audience(
    brief: str,
    *,
    access_token: str,
    model: str | None = None,
) -> dict[str, Any]:
    """Propose demos via OpenAI, resolve keywords → real Meta interest IDs."""
    plan = propose_audience_plan(brief, model=model)
    keywords = plan.get("interest_keywords") or []
    try:
        interests = resolve_interest_keywords(keywords, access_token=access_token)
    except InterestSearchError as exc:
        return {
            "ok": False,
            "error": str(exc),
            "plan": plan,
            "interests": [],
            "targeting": None,
        }

    demos = plan["demographics"]
    targeting: dict[str, Any] = {
        "age_min": int(demos.get("age_min", 18)),
        "age_max": int(demos.get("age_max", 65)),
        "geo_locations": demos.get("geo_locations") or {"countries": ["US"]},
    }
    genders = demos.get("genders")
    if genders and genders != [1, 2]:
        targeting["genders"] = genders

    flexible = build_flexible_spec(interests)
    if flexible:
        targeting["flexible_spec"] = flexible

    # Keep Advantage+ from silently rewriting ages unless caller opts in later
    targeting["targeting_automation"] = {"advantage_audience": 0}

    return {
        "ok": True,
        "summary": plan.get("summary"),
        "notes": plan.get("notes") or [],
        "demographics": demos,
        "interest_keywords": keywords,
        "interests": interests,
        "targeting": targeting,
    }
