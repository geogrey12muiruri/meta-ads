from unittest.mock import patch

from django.test import TestCase

from apps.accounts.discovery import discover_assets
from apps.accounts.models import MetaConnection, Workspace
from apps.accounts.sync import apply_discovery
from apps.assistant.readiness import assess_connection_readiness


class DiscoveryCurrencyTests(TestCase):
    @patch("apps.accounts.discovery.discover_pixels")
    @patch("apps.accounts.discovery.discover_pages")
    @patch("apps.accounts.discovery.discover_ad_accounts_via_mcp")
    @patch("apps.accounts.discovery.debug_token")
    def test_discover_assets_includes_currency(
        self, mock_debug, mock_accounts, mock_pages, mock_pixels
    ):
        mock_debug.return_value = {"scopes": ["ads_mcp_management"], "is_valid": True}
        mock_accounts.return_value = [
            {
                "id": "act_254153701644458",
                "name": "Omar Processor",
                "currency": "kes",
            }
        ]
        mock_pages.return_value = [{"id": "page1", "name": "Page"}]
        mock_pixels.return_value = []

        assets = discover_assets("tok")
        self.assertEqual(assets["ad_account_currency"], "KES")
        self.assertEqual(assets["ad_account_name"], "Omar Processor")


class SyncCurrencyTests(TestCase):
    @patch("apps.accounts.sync.discover_assets")
    def test_apply_discovery_persists_currency(self, mock_discover):
        workspace = Workspace.objects.create(name="W1")
        connection = MetaConnection.objects.create(workspace=workspace)
        mock_discover.return_value = {
            "ad_account_id": "act_1",
            "ad_account_name": "Test Account",
            "ad_account_currency": "USD",
            "facebook_page_id": "page1",
            "facebook_page_name": "Page",
            "instagram_account_id": "",
            "pixel_id": "",
            "scopes": ["ads_mcp_management"],
        }

        apply_discovery(connection, "tok")
        connection.refresh_from_db()
        self.assertEqual(connection.ad_account_currency, "USD")
        self.assertEqual(connection.ad_account_name, "Test Account")


class ReadinessCurrencyTests(TestCase):
    def test_readiness_includes_currency_in_budget_note(self):
        workspace = Workspace.objects.create(name="W1")
        connection = MetaConnection.objects.create(
            workspace=workspace,
            connected=True,
            access_token="tok",
            ad_account_id="act_1",
            ad_account_currency="KES",
            scopes=["ads_mcp_management"],
        )
        result = assess_connection_readiness(connection)
        self.assertEqual(result["context"]["ad_account_currency"], "KES")
        self.assertIn("KES", result["context"]["budget_note"])
