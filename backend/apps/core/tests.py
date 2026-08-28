from django.test import SimpleTestCase, override_settings
from django.urls import reverse


class HealthEndpointTests(SimpleTestCase):
    def test_health_returns_ok(self):
        response = self.client.get(reverse("health"))
        self.assertEqual(response.status_code, 200)
        payload = response.json()
        self.assertEqual(payload["status"], "ok")
        self.assertEqual(payload["service"], "ad-assistant-api")
        self.assertIn("ads_mcp_management", payload["scopes"])

    @override_settings(META_ADS_MCP_URL="https://example.test/ads")
    def test_health_exposes_mcp_url(self):
        response = self.client.get(reverse("health"))
        self.assertEqual(response.json()["meta_ads_mcp_url"], "https://example.test/ads")
