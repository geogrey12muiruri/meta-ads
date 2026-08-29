"""Default bid amounts for Meta Marketing API ad sets."""

from __future__ import annotations

# Minimum bid in account currency minor units (whole KES for Kenya accounts).
_MIN_BID: dict[str, int] = {
    "KES": 100,
    "USD": 100,
    "EUR": 100,
    "GBP": 100,
}


def infer_default_bid_amount(
    *,
    lifetime_budget: int | None = None,
    daily_budget: int | None = None,
    run_days: int = 0,
    currency: str = "",
) -> int:
    """
    Infer a CPM-style bid cap from campaign budget.

    Meta often requires bid_amount even when using automated bidding; this picks a
    conservative cap from the daily budget (~0.5% of daily spend per 1000 impressions).
    """
    daily = daily_budget
    if not daily and lifetime_budget and run_days > 0:
        daily = max(int(lifetime_budget) // run_days, 1)
    if not daily and lifetime_budget:
        daily = int(lifetime_budget)

    minimum = _MIN_BID.get((currency or "").upper(), 100)
    if not daily:
        return minimum

    return max(int(daily) // 200, minimum)
