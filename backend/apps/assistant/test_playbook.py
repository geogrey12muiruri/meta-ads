from unittest.mock import MagicMock, patch

from django.test import SimpleTestCase, TestCase

from apps.accounts.models import MetaConnection, Workspace
from apps.assistant.errors import ToolExecutionError
from apps.assistant.playbook import (
    create_local_campaign,
    extract_mcp_entity_id,
    infer_optimization_goal,
    resolve_playbook_budget,
)
from apps.assistant.tools import execute_tool


class PlaybookHelperTests(SimpleTestCase):
    def test_infer_optimization_goal(self):
        self.assertEqual(
            infer_optimization_goal("OUTCOME_SALES", has_pixel=True), "OFFSITE_CONVERSIONS"
        )
        self.assertEqual(infer_optimization_goal("OUTCOME_SALES"), "LINK_CLICKS")
        self.assertEqual(infer_optimization_goal("OUTCOME_TRAFFIC"), "LINK_CLICKS")

    def test_extract_mcp_entity_id(self):
        self.assertEqual(extract_mcp_entity_id({"id": "120"}), "120")
        self.assertEqual(extract_mcp_entity_id({"data": {"campaign_id": "99"}}, "campaign_id"), "99")

    def test_resolve_playbook_budget_total(self):
        budget = resolve_playbook_budget({"total_budget_cents": 700000, "run_days": 10})
        self.assertEqual(budget, {"lifetime_budget_cents": 700000, "run_days": 10})

    def test_resolve_playbook_budget_daily_and_days(self):
        budget = resolve_playbook_budget({"daily_budget_cents": 70000, "run_days": 10})
        self.assertEqual(budget, {"daily_budget_cents": 70000, "run_days": 10})

    def test_resolve_playbook_budget_requires_input(self):
        with self.assertRaises(ToolExecutionError) as ctx:
            resolve_playbook_budget({})
        self.assertEqual(ctx.exception.code, "missing_budget")


class CreateLocalCampaignTests(TestCase):
    def setUp(self):
        self.workspace = Workspace.objects.create(name="W1")
        self.connection = MetaConnection.objects.create(
            workspace=self.workspace,
            connected=True,
            access_token="tok",
            ad_account_id="act_254153701644458",
            facebook_page_id="115122070402740",
            ad_account_currency="KES",
            scopes=["ads_mcp_management", "ads_read", "ads_management"],
        )

    @patch("apps.assistant.playbook.MetaGraphClient")
    @patch("apps.assistant.playbook.suggest_audience")
    def test_create_local_campaign_fort_jesus_flow(self, mock_audience, mock_client_cls):
        mock_audience.return_value = {
            "ok": True,
            "summary": "Mombasa tourists interested in Fort Jesus",
            "interests": [{"id": "6003139266461", "name": "Tourism"}],
            "targeting": {
                "age_min": 18,
                "age_max": 65,
                "geo_locations": {"countries": ["KE"]},
                "flexible_spec": [
                    {"interests": [{"id": "6003139266461", "name": "Tourism"}]}
                ],
            },
        }
        mock_client = MagicMock()
        mock_client.__enter__.return_value = mock_client
        mock_client.create_campaign.return_value = {"id": "camp_120", "status": "PAUSED"}
        mock_client.create_ad_set.return_value = {"id": "adset_55", "status": "PAUSED"}
        mock_client_cls.return_value = mock_client

        result = create_local_campaign(
            self.connection,
            {
                "brief": "Fort Jesus heritage tours in Mombasa, Kenya",
                "campaign_name": "Fort Jesus Experience",
                "objective": "OUTCOME_AWARENESS",
                "total_budget_cents": 700000,
                "run_days": 7,
            },
        )

        self.assertTrue(result["ok"])
        self.assertEqual(result["api"], "graph")
        self.assertEqual(result["campaign"]["id"], "camp_120")
        self.assertEqual(result["ad_set"]["id"], "adset_55")

        campaign_call = mock_client.create_campaign.call_args
        self.assertEqual(campaign_call[0][0], "act_254153701644458")
        campaign_payload = campaign_call[0][1]
        self.assertEqual(campaign_payload["lifetime_budget"], 700000)
        self.assertEqual(campaign_payload["special_ad_categories"], [])

        ad_set_payload = mock_client.create_ad_set.call_args[0][1]
        self.assertIsInstance(ad_set_payload["targeting"], dict)
        self.assertIn("6003139266461", str(ad_set_payload["targeting"]))
        self.assertEqual(ad_set_payload["optimization_goal"], "REACH")
        # Budget lives on the campaign, so the ad set must not carry bid or budget fields.
        self.assertNotIn("promoted_object", ad_set_payload)
        self.assertNotIn("bid_strategy", ad_set_payload)
        self.assertNotIn("lifetime_budget", ad_set_payload)
        self.assertNotIn("_notes", ad_set_payload)

    @patch("apps.assistant.playbook.resolve_locations")
    @patch("apps.assistant.playbook.MetaGraphClient")
    @patch("apps.assistant.playbook.suggest_audience")
    def test_whatsapp_sales_campaign_targets_city_and_facebook(
        self, mock_audience, mock_client_cls, mock_locations
    ):
        mock_audience.return_value = {
            "ok": True,
            "summary": "Nairobi home decor shoppers",
            "interests": [{"id": "6003075578715", "name": "Home Decor"}],
            "targeting": {
                "age_min": 25,
                "age_max": 55,
                "geo_locations": {"countries": ["KE"]},
                "flexible_spec": [
                    {"interests": [{"id": "6003075578715", "name": "Home Decor"}]}
                ],
            },
        }
        mock_locations.return_value = (
            {"cities": [{"key": "1024157", "radius": 15, "distance_unit": "mile"}]},
            [{"key": "1024157", "name": "Nairobi", "type": "city", "country_code": "KE"}],
        )
        mock_client = MagicMock()
        mock_client.__enter__.return_value = mock_client
        mock_client.create_campaign.return_value = {"id": "camp_101", "status": "PAUSED"}
        mock_client.create_ad_set.return_value = {"id": "adset_101", "status": "PAUSED"}
        mock_client_cls.return_value = mock_client

        result = create_local_campaign(
            self.connection,
            {
                "brief": "Premium curtains for affluent Nairobi homes",
                "campaign_name": "101-campaign",
                "objective": "OUTCOME_SALES",
                "destination_type": "whatsapp messages",
                "placements": ["facebook"],
                "locations": ["Nairobi"],
                "total_budget_cents": 500000,
                "run_days": 5,
            },
        )

        ad_set_payload = mock_client.create_ad_set.call_args[0][1]
        self.assertEqual(ad_set_payload["optimization_goal"], "CONVERSATIONS")
        self.assertEqual(ad_set_payload["destination_type"], "WHATSAPP")
        self.assertEqual(
            ad_set_payload["promoted_object"], {"page_id": "115122070402740"}
        )
        self.assertEqual(
            ad_set_payload["targeting"]["publisher_platforms"], ["facebook"]
        )
        self.assertEqual(
            ad_set_payload["targeting"]["geo_locations"]["cities"][0]["key"], "1024157"
        )
        self.assertNotIn("countries", ad_set_payload["targeting"]["geo_locations"])
        self.assertEqual(result["ad_set"]["optimization_goal"], "CONVERSATIONS")

        campaign_payload = mock_client.create_campaign.call_args[0][1]
        self.assertEqual(campaign_payload["bid_strategy"], "LOWEST_COST_WITHOUT_CAP")

    @patch("apps.assistant.playbook.suggest_audience")
    def test_create_local_campaign_fails_without_interests(self, mock_audience):
        mock_audience.return_value = {
            "ok": True,
            "summary": "No matches",
            "interests": [],
            "targeting": {"geo_locations": {"countries": ["KE"]}},
        }
        with self.assertRaises(ToolExecutionError) as ctx:
            create_local_campaign(
                self.connection,
                {
                    "brief": "obscure niche",
                    "campaign_name": "Test",
                    "total_budget_cents": 10000,
                },
            )
        self.assertEqual(ctx.exception.code, "audience_empty")

    @patch("apps.assistant.tools.create_local_campaign")
    def test_execute_tool_create_local_campaign(self, mock_playbook):
        mock_playbook.return_value = {
            "ok": True,
            "campaign": {"id": "c1"},
            "ad_set": {"id": "a1"},
        }
        result = execute_tool(
            self.connection,
            "create_local_campaign",
            {
                "brief": "Safari lodge",
                "campaign_name": "Safari",
                "total_budget_cents": 500000,
                "run_days": 7,
            },
        )
        self.assertTrue(result["ok"])
        mock_playbook.assert_called_once()
