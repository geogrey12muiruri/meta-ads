from django.test import SimpleTestCase

from apps.meta_graph.payloads import build_graph_ad_set_payload


class _FakeConnection:
    facebook_page_id = "page1"
    ad_account_currency = "KES"


class GraphAdSetBidTests(SimpleTestCase):
    def test_build_graph_ad_set_includes_bid_amount(self):
        payload = build_graph_ad_set_payload(
            connection=_FakeConnection(),
            arguments={
                "campaign_id": "120",
                "ad_set_name": "Fort Jesus Ad Set",
                "billing_event": "IMPRESSIONS",
                "optimization_goal": "REACH",
                "targeting": {"geo_locations": {"countries": ["KE"]}},
                "lifetime_budget_cents": 700_000,
                "run_days": 7,
            },
        )
        self.assertEqual(payload["bid_strategy"], "LOWEST_COST_WITH_BID_CAP")
        self.assertEqual(payload["bid_amount"], 500)

    def test_explicit_bid_amount_override(self):
        payload = build_graph_ad_set_payload(
            connection=_FakeConnection(),
            arguments={
                "campaign_id": "120",
                "ad_set_name": "Test",
                "billing_event": "IMPRESSIONS",
                "optimization_goal": "REACH",
                "targeting": {"geo_locations": {"countries": ["KE"]}},
                "bid_amount_cents": 250,
            },
        )
        self.assertEqual(payload["bid_amount"], 250)
