from django.test import TestCase, override_settings
from django.urls import reverse
from rest_framework.test import APIClient
from unittest.mock import patch

from apps.accounts.models import MetaConnection, Workspace
from apps.accounts.oauth import (
    build_oauth_authorize_url,
    normalize_ad_account_id,
    scopes_include_ads_mcp,
)


class OAuthHelperTests(TestCase):
    def test_scopes_include_ads_mcp(self):
        self.assertTrue(scopes_include_ads_mcp(["ads_read", "ads_mcp_management"]))
        self.assertFalse(scopes_include_ads_mcp(["ads_read", "ads_management"]))
        self.assertTrue(scopes_include_ads_mcp("ads_read,ads_mcp_management"))

    def test_normalize_ad_account_id(self):
        self.assertEqual(normalize_ad_account_id("123"), "act_123")
        self.assertEqual(normalize_ad_account_id("act_123"), "act_123")
        self.assertEqual(normalize_ad_account_id(""), "")

    @override_settings(META_APP_ID="app123", META_API_VERSION="v22.0")
    def test_build_oauth_authorize_url_includes_ads_mcp_scope(self):
        url = build_oauth_authorize_url(state="workspace:1")
        self.assertIn("ads_mcp_management", url)
        self.assertIn("client_id=app123", url)
        self.assertIn("state=workspace%3A1", url)


class WorkspaceApiTests(TestCase):
    def setUp(self):
        self.client = APIClient()

    def test_create_workspace_creates_meta_connection(self):
        response = self.client.post(
            reverse("workspace-list"),
            {"name": "Coastal Ads", "business_name": "Coastal Adventures"},
            format="json",
        )
        self.assertEqual(response.status_code, 201)
        workspace = Workspace.objects.get(name="Coastal Ads")
        self.assertTrue(MetaConnection.objects.filter(workspace=workspace).exists())

    def test_connect_token_with_explicit_ids_requires_ads_mcp_management(self):
        workspace = Workspace.objects.create(name="W1")
        MetaConnection.objects.create(workspace=workspace)
        response = self.client.post(
            reverse("meta-connect-token", kwargs={"workspace_id": workspace.id}),
            {
                "access_token": "EAAtesttoken123456",
                "ad_account_id": "999",
                "scopes": ["ads_read", "ads_management"],
            },
            format="json",
        )
        self.assertEqual(response.status_code, 400)
        self.assertEqual(response.json()["required_scope"], "ads_mcp_management")

    @patch("apps.accounts.views.apply_discovery")
    def test_connect_token_auto_discovers_ids(self, mock_discover):
        workspace = Workspace.objects.create(name="W1")
        MetaConnection.objects.create(workspace=workspace)
        mock_discover.return_value = {
            "connected": True,
            "ad_account_id": "act_42",
            "facebook_page_id": "page1",
            "facebook_page_name": "Page",
            "instagram_account_id": "",
            "pixel_id": "pix1",
            "scopes": ["ads_mcp_management", "ads_read"],
            "has_ads_mcp_management": True,
            "discovery": {"accounts_found": 1},
        }
        response = self.client.post(
            reverse("meta-connect-token", kwargs={"workspace_id": workspace.id}),
            {"access_token": "EAAtesttoken123456"},
            format="json",
        )
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.json()["ad_account_id"], "act_42")
        mock_discover.assert_called_once()

    @override_settings(META_APP_ID="app123")
    def test_oauth_start_returns_authorize_url(self):
        workspace = Workspace.objects.create(name="W1")
        response = self.client.get(
            reverse("meta-oauth-start", kwargs={"workspace_id": workspace.id})
        )
        self.assertEqual(response.status_code, 200)
        self.assertIn("authorize_url", response.json())
        self.assertTrue(response.json()["requires_ads_mcp_management"])

    @patch("apps.accounts.views.connect_from_env_token")
    def test_sync_from_env_endpoint(self, mock_sync):
        workspace = Workspace.objects.create(name="W1")
        mock_sync.return_value = {
            "connected": True,
            "has_ads_mcp_management": True,
            "ad_account_id": "act_1",
        }
        response = self.client.post(
            reverse("meta-sync-from-env", kwargs={"workspace_id": workspace.id})
        )
        self.assertEqual(response.status_code, 200)
        self.assertTrue(response.json()["has_ads_mcp_management"])
        mock_sync.assert_called_once()
