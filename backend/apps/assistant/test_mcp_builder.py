from django.test import SimpleTestCase

from apps.assistant.mcp_builder import build_ad_set_payload, build_campaign_payload


class _FakeConnection:
    facebook_page_id = "page1"


class McpBuilderTests(SimpleTestCase):
    def test_build_campaign_payload_serializes_special_ad_categories(self):
        payload = build_campaign_payload(
            ad_account_id="act_1",
            arguments={
                "campaign_name": "Fort Jesus",
                "objective": "OUTCOME_TRAFFIC",
                "daily_budget_cents": 70000,
            },
        )
        self.assertEqual(payload["special_ad_categories"], "[]")
        self.assertEqual(payload["campaign_daily_budget"], 70000)
        self.assertNotIn("is_adset_budget_sharing_enabled", payload)

    def test_build_campaign_payload_lifetime_from_run_days(self):
        payload = build_campaign_payload(
            ad_account_id="act_1",
            arguments={
                "campaign_name": "omar-campaign-1",
                "objective": "OUTCOME_SALES",
                "daily_budget_cents": 70000,
                "run_days": 10,
            },
        )
        self.assertEqual(payload["campaign_lifetime_budget"], 700000)
        self.assertNotIn("campaign_daily_budget", payload)
        self.assertIn("campaign_start_time", payload)
        self.assertIn("campaign_stop_time", payload)

    def test_build_ad_set_payload_serializes_targeting_and_promoted_object(self):
        payload = build_ad_set_payload(
            ad_account_id="act_1",
            connection=_FakeConnection(),
            arguments={
                "campaign_id": "c1",
                "ad_set_name": "Coastal",
                "billing_event": "IMPRESSIONS",
                "optimization_goal": "LINK_CLICKS",
                "targeting": {
                    "geo_locations": {"countries": ["KE"]},
                    "flexible_spec": [
                        {"interests": [{"id": "6003139266461", "name": "Tourism"}]}
                    ],
                },
            },
        )
        self.assertIsInstance(payload["targeting"], str)
        self.assertIn("6003139266461", payload["targeting"])
        self.assertEqual(payload["promoted_object"], '{"page_id": "page1"}')

    def test_build_ad_set_payload_rejects_interests_without_ids(self):
        with self.assertRaises(ValueError):
            build_ad_set_payload(
                ad_account_id="act_1",
                connection=_FakeConnection(),
                arguments={
                    "campaign_id": "c1",
                    "ad_set_name": "Bad",
                    "billing_event": "IMPRESSIONS",
                    "optimization_goal": "LINK_CLICKS",
                    "targeting": {
                        "flexible_spec": [{"interests": [{"name": "Tourism"}]}],
                    },
                },
            )
