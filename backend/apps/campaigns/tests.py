from django.test import SimpleTestCase, TestCase
from django.urls import reverse
from rest_framework.test import APIClient
from unittest.mock import MagicMock, patch

from apps.accounts.models import MetaConnection, Workspace
from apps.campaigns.mappers import extract_entity_list, map_objective, map_status, normalize_campaign
from apps.campaigns.services import (
    CampaignServiceError,
    activate_campaign,
    get_campaign,
    list_campaigns,
    pause_campaign,
)


class MapperTests(SimpleTestCase):
    def test_map_status_and_objective(self):
        self.assertEqual(map_status("ACTIVE"), "active")
        self.assertEqual(map_status("PAUSED"), "paused")
        self.assertEqual(map_objective("OUTCOME_LEADS"), "lead_generation")
        self.assertEqual(map_objective("OUTCOME_SALES"), "conversions")

    def test_normalize_campaign(self):
        raw = {
            "id": "111",
            "name": "Fort Jesus Experience",
            "status": "ACTIVE",
            "objective": "OUTCOME_SALES",
            "spend": "4500",
            "actions": [{"action_type": "purchase", "value": "1200"}],
            "purchase_roas": [{"value": "3.4"}],
            "daily_budget": "50000",
            "start_time": "2026-01-15T00:00:00+0000",
        }
        mapped = normalize_campaign(raw)
        self.assertEqual(mapped["id"], "111")
        self.assertEqual(mapped["status"], "active")
        self.assertEqual(mapped["objective"], "conversions")
        self.assertEqual(mapped["results"], 1200)
        self.assertEqual(mapped["roas"], 3.4)
        self.assertEqual(mapped["dailyBudget"], 500.0)
        self.assertEqual(mapped["startDate"], "2026-01-15")

    def test_extract_entity_list(self):
        self.assertEqual(len(extract_entity_list({"data": [{"id": "1"}]})), 1)
        self.assertEqual(len(extract_entity_list([{"id": "1"}, {"id": "2"}])), 2)
        self.assertEqual(extract_entity_list(None), [])


class CampaignServiceTests(TestCase):
    def setUp(self):
        self.workspace = Workspace.objects.create(name="W1")
        self.connection = MetaConnection.objects.create(
            workspace=self.workspace,
            connected=True,
            access_token="tok",
            ad_account_id="act_1",
            scopes=["ads_mcp_management", "ads_read"],
        )

    def test_list_requires_connection(self):
        self.connection.connected = False
        self.connection.save()
        with self.assertRaises(CampaignServiceError) as ctx:
            list_campaigns(self.connection)
        self.assertEqual(ctx.exception.status, 400)

    def test_list_requires_ads_mcp_scope(self):
        self.connection.scopes = ["ads_read"]
        self.connection.save()
        with self.assertRaises(CampaignServiceError) as ctx:
            list_campaigns(self.connection)
        self.assertEqual(ctx.exception.status, 403)

    @patch("apps.campaigns.services.MetaAdsMCPClient")
    def test_list_campaigns_via_mcp(self, mock_client_cls):
        mock_client = MagicMock()
        mock_client.__enter__.return_value = mock_client
        mock_client.get_campaigns.return_value = {
            "data": [
                {
                    "id": "c1",
                    "name": "Weekend Escape",
                    "status": "PAUSED",
                    "objective": "OUTCOME_TRAFFIC",
                    "spend": "100",
                }
            ]
        }
        mock_client_cls.return_value = mock_client

        results = list_campaigns(self.connection)
        self.assertEqual(len(results), 1)
        self.assertEqual(results[0]["name"], "Weekend Escape")
        self.assertEqual(results[0]["status"], "paused")
        mock_client.get_campaigns.assert_called_once_with("act_1")

    @patch("apps.campaigns.services.list_campaigns")
    def test_get_campaign_by_id(self, mock_list):
        mock_list.return_value = [{"id": "c1", "name": "Weekend Escape"}]
        found = get_campaign(self.connection, "c1")
        self.assertEqual(found["name"], "Weekend Escape")

    @patch("apps.campaigns.services.list_campaigns")
    def test_get_campaign_missing(self, mock_list):
        mock_list.return_value = [{"id": "c1"}]
        with self.assertRaises(CampaignServiceError) as ctx:
            get_campaign(self.connection, "missing")
        self.assertEqual(ctx.exception.status, 404)

    @patch("apps.campaigns.services.MetaAdsMCPClient")
    def test_pause_campaign(self, mock_client_cls):
        mock_client = MagicMock()
        mock_client.__enter__.return_value = mock_client
        mock_client_cls.return_value = mock_client

        result = pause_campaign(self.connection, "c1")
        self.assertEqual(result["status"], "paused")
        mock_client.update_entity.assert_called_once_with(
            ad_account_id="act_1",
            entity_id="c1",
            entity_type="campaign",
            status="PAUSED",
        )

    @patch("apps.campaigns.services.MetaAdsMCPClient")
    def test_activate_campaign(self, mock_client_cls):
        mock_client = MagicMock()
        mock_client.__enter__.return_value = mock_client
        mock_client_cls.return_value = mock_client

        result = activate_campaign(self.connection, "c1")
        self.assertEqual(result["status"], "active")
        mock_client.update_entity.assert_called_once_with(
            ad_account_id="act_1",
            entity_id="c1",
            entity_type="campaign",
            status="ACTIVE",
        )


class CampaignApiTests(TestCase):
    def setUp(self):
        self.client = APIClient()
        self.workspace = Workspace.objects.create(name="W1")
        self.connection = MetaConnection.objects.create(
            workspace=self.workspace,
            connected=True,
            access_token="tok",
            ad_account_id="act_1",
            scopes=["ads_mcp_management", "ads_read", "ads_management"],
        )

    @patch("apps.campaigns.views.list_campaigns")
    def test_campaign_list_endpoint(self, mock_list):
        mock_list.return_value = [{"id": "1", "name": "A", "status": "active"}]
        response = self.client.get(
            reverse("campaign-list", kwargs={"workspace_id": self.workspace.id})
        )
        self.assertEqual(response.status_code, 200)
        self.assertEqual(len(response.json()["results"]), 1)

    @patch("apps.campaigns.views.pause_campaign")
    def test_pause_endpoint(self, mock_pause):
        mock_pause.return_value = {"id": "1", "status": "paused"}
        response = self.client.post(
            reverse(
                "campaign-pause",
                kwargs={"workspace_id": self.workspace.id, "campaign_id": "1"},
            )
        )
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.json()["status"], "paused")

    @patch("apps.campaigns.views.activate_campaign")
    def test_activate_endpoint(self, mock_activate):
        mock_activate.return_value = {"id": "1", "status": "active"}
        response = self.client.post(
            reverse(
                "campaign-activate",
                kwargs={"workspace_id": self.workspace.id, "campaign_id": "1"},
            )
        )
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.json()["status"], "active")
