from django.test import SimpleTestCase

from apps.meta_graph.bidding import infer_default_bid_amount


class BiddingTests(SimpleTestCase):
    def test_infer_from_lifetime_budget_and_run_days(self):
        bid = infer_default_bid_amount(
            lifetime_budget=700_000,
            run_days=7,
            currency="KES",
        )
        # 700k / 7 days = 100k daily → bid cap = max(100k/200, 100) = 500
        self.assertEqual(bid, 500)

    def test_respects_currency_minimum(self):
        bid = infer_default_bid_amount(lifetime_budget=1000, run_days=10, currency="KES")
        self.assertEqual(bid, 100)

    def test_fallback_minimum_without_budget(self):
        self.assertEqual(infer_default_bid_amount(currency="KES"), 100)
