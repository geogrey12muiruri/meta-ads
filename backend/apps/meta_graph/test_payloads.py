from django.test import SimpleTestCase

from apps.meta_graph.payloads import (
    build_graph_ad_set_payload,
    build_graph_campaign_payload,
    split_ad_set_notes,
)


class _FakeConnection:
    facebook_page_id = "page1"
    pixel_id = ""
    ad_account_currency = "KES"


class _PixelConnection(_FakeConnection):
    pixel_id = "pixel1"


class _NoPageConnection(_FakeConnection):
    facebook_page_id = ""


class GraphCampaignBudgetTests(SimpleTestCase):
    def test_campaign_budget_sets_bid_strategy(self):
        payload = build_graph_campaign_payload(
            {
                "campaign_name": "101-campaign",
                "objective": "OUTCOME_SALES",
                "lifetime_budget_cents": 500_000,
                "run_days": 5,
            }
        )
        self.assertEqual(payload["lifetime_budget"], 500_000)
        self.assertEqual(payload["bid_strategy"], "LOWEST_COST_WITHOUT_CAP")

    def test_campaign_without_budget_has_no_bid_strategy(self):
        payload = build_graph_campaign_payload(
            {"campaign_name": "Shell", "objective": "OUTCOME_TRAFFIC"}
        )
        self.assertNotIn("bid_strategy", payload)


class GraphAdSetBidTests(SimpleTestCase):
    def test_campaign_budget_optimization_omits_ad_set_budget_and_bid(self):
        payload = build_graph_ad_set_payload(
            connection=_FakeConnection(),
            arguments={
                "campaign_id": "120",
                "ad_set_name": "Fort Jesus Ad Set",
                "objective": "OUTCOME_AWARENESS",
                "optimization_goal": "REACH",
                "targeting": {"geo_locations": {"countries": ["KE"]}},
                "lifetime_budget_cents": 700_000,
                "run_days": 7,
                "campaign_budget_optimization": True,
            },
        )
        self.assertNotIn("bid_strategy", payload)
        self.assertNotIn("bid_amount", payload)
        self.assertNotIn("lifetime_budget", payload)

    def test_ad_set_budget_without_bid_uses_lowest_cost(self):
        payload = build_graph_ad_set_payload(
            connection=_FakeConnection(),
            arguments={
                "campaign_id": "120",
                "ad_set_name": "Test",
                "objective": "OUTCOME_AWARENESS",
                "optimization_goal": "REACH",
                "targeting": {"geo_locations": {"countries": ["KE"]}},
                "lifetime_budget_cents": 700_000,
            },
        )
        self.assertEqual(payload["bid_strategy"], "LOWEST_COST_WITHOUT_CAP")
        self.assertEqual(payload["lifetime_budget"], 700_000)

    def test_explicit_bid_amount_override(self):
        payload = build_graph_ad_set_payload(
            connection=_FakeConnection(),
            arguments={
                "campaign_id": "120",
                "ad_set_name": "Test",
                "objective": "OUTCOME_AWARENESS",
                "optimization_goal": "REACH",
                "targeting": {"geo_locations": {"countries": ["KE"]}},
                "bid_amount_cents": 250,
            },
        )
        self.assertEqual(payload["bid_strategy"], "LOWEST_COST_WITH_BID_CAP")
        self.assertEqual(payload["bid_amount"], 250)


class GraphAdSetGoalTests(SimpleTestCase):
    def test_sales_without_pixel_downgrades_goal_and_notes_it(self):
        payload = build_graph_ad_set_payload(
            connection=_FakeConnection(),
            arguments={
                "campaign_id": "120",
                "ad_set_name": "Test",
                "objective": "OUTCOME_SALES",
                "optimization_goal": "OFFSITE_CONVERSIONS",
                "targeting": {"geo_locations": {"countries": ["KE"]}},
                "campaign_budget_optimization": True,
            },
        )
        clean, notes = split_ad_set_notes(payload)
        self.assertEqual(clean["optimization_goal"], "LINK_CLICKS")
        self.assertNotIn("_notes", clean)
        self.assertTrue(any("Pixel" in note for note in notes))

    def test_sales_with_pixel_keeps_conversions_and_promoted_object(self):
        payload = build_graph_ad_set_payload(
            connection=_PixelConnection(),
            arguments={
                "campaign_id": "120",
                "ad_set_name": "Test",
                "objective": "OUTCOME_SALES",
                "targeting": {"geo_locations": {"countries": ["KE"]}},
                "campaign_budget_optimization": True,
            },
        )
        self.assertEqual(payload["optimization_goal"], "OFFSITE_CONVERSIONS")
        self.assertEqual(
            payload["promoted_object"],
            {"pixel_id": "pixel1", "custom_event_type": "PURCHASE"},
        )

    def test_whatsapp_destination_uses_conversations_and_page(self):
        payload = build_graph_ad_set_payload(
            connection=_FakeConnection(),
            arguments={
                "campaign_id": "120",
                "ad_set_name": "101-campaign Ad Set",
                "objective": "OUTCOME_SALES",
                "destination_type": "whatsapp messages",
                "placements": ["facebook"],
                "targeting": {"geo_locations": {"countries": ["KE"]}},
                "campaign_budget_optimization": True,
            },
        )
        self.assertEqual(payload["optimization_goal"], "CONVERSATIONS")
        self.assertEqual(payload["destination_type"], "WHATSAPP")
        self.assertEqual(payload["promoted_object"], {"page_id": "page1"})
        self.assertEqual(payload["targeting"]["publisher_platforms"], ["facebook"])
        self.assertIn("facebook_positions", payload["targeting"])

    def test_messaging_destination_without_page_raises(self):
        with self.assertRaises(ValueError):
            build_graph_ad_set_payload(
                connection=_NoPageConnection(),
                arguments={
                    "campaign_id": "120",
                    "ad_set_name": "Test",
                    "objective": "OUTCOME_SALES",
                    "destination_type": "WHATSAPP",
                    "targeting": {"geo_locations": {"countries": ["KE"]}},
                    "campaign_budget_optimization": True,
                },
            )
