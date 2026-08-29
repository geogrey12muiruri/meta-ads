from django.test import SimpleTestCase, TestCase
from django.urls import reverse
from rest_framework.test import APIClient
from unittest.mock import MagicMock, patch

from apps.accounts.models import MetaConnection, Workspace
from apps.insights.services import aggregate_dashboard_metrics, get_dashboard_metrics


class AggregateMetricsTests(SimpleTestCase):
    def test_aggregate_dashboard_metrics(self):
        entities = [
            {
                "spend": "100",
                "actions": [{"action_type": "purchase", "value": "10"}],
                "purchase_roas": [{"value": "2.0"}],
            },
            {
                "spend": "50",
                "actions": [{"action_type": "purchase", "value": "5"}],
                "purchase_roas": [{"value": "4.0"}],
            },
        ]
        metrics = aggregate_dashboard_metrics(entities)
        self.assertEqual(metrics["spend"], 150.0)
        self.assertEqual(metrics["results"], 15)
        self.assertEqual(metrics["costPerResult"], 10.0)
        self.assertEqual(metrics["roas"], 3.0)


class InsightsServiceTests(TestCase):
    def setUp(self):
        self.workspace = Workspace.objects.create(name="W1")
        self.connection = MetaConnection.objects.create(
            workspace=self.workspace,
            connected=True,
            access_token="tok",
            ad_account_id="act_1",
            scopes=["ads_mcp_management", "ads_read"],
        )

    @patch("apps.insights.services.MetaGraphClient")
    def test_get_dashboard_metrics(self, mock_client_cls):
        mock_client = MagicMock()
        mock_client.__enter__.return_value = mock_client
        mock_client.get_insights.return_value = {
            "data": [
                {
                    "spend": "200",
                    "actions": [{"action_type": "purchase", "value": "40"}],
                    "purchase_roas": [{"value": "2.5"}],
                }
            ]
        }
        mock_client_cls.return_value = mock_client

        metrics = get_dashboard_metrics(self.connection, range_days=7)
        self.assertEqual(metrics["spend"], 200.0)
        self.assertEqual(metrics["results"], 40)
        self.assertEqual(metrics["roas"], 2.5)
        mock_client.get_insights.assert_called_once()
        kwargs = mock_client.get_insights.call_args
        self.assertEqual(kwargs.args[0], "act_1")
        self.assertEqual(kwargs.kwargs["date_preset"], "last_7d")


class InsightsApiTests(TestCase):
    def setUp(self):
        self.client = APIClient()
        self.workspace = Workspace.objects.create(name="W1")
        MetaConnection.objects.create(
            workspace=self.workspace,
            connected=True,
            access_token="tok",
            ad_account_id="act_1",
            scopes=["ads_mcp_management", "ads_read"],
        )

    @patch("apps.insights.views.get_dashboard_metrics")
    def test_dashboard_endpoint(self, mock_metrics):
        mock_metrics.return_value = {
            "spend": 10,
            "results": 2,
            "costPerResult": 5,
            "roas": 1.5,
        }
        response = self.client.get(
            reverse("insights-dashboard", kwargs={"workspace_id": self.workspace.id}),
            {"range": 14},
        )
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.json()["roas"], 1.5)
        mock_metrics.assert_called_once()
        self.assertEqual(mock_metrics.call_args.kwargs["range_days"], 14)

    @patch("apps.insights.views.get_performance_series")
    def test_performance_endpoint(self, mock_series):
        mock_series.return_value = [{"date": "Weekend Escape", "spend": 50, "results": 4}]
        response = self.client.get(
            reverse("insights-performance", kwargs={"workspace_id": self.workspace.id}),
            {"range": 7},
        )
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.json()["range"], 7)
        self.assertEqual(len(response.json()["results"]), 1)
