from unittest.mock import patch

from django.test import SimpleTestCase, TestCase, override_settings
from django.urls import reverse
from rest_framework.test import APIClient

from apps.accounts.models import MetaConnection, Workspace
from apps.assistant.interests import build_flexible_spec, resolve_interest_keywords
from apps.assistant.tools import execute_tool


class InterestHelperTests(SimpleTestCase):
    def test_build_flexible_spec(self):
        spec = build_flexible_spec(
            [{"id": "6003139266461", "name": "Tourism"}, {"id": "", "name": "bad"}]
        )
        self.assertEqual(len(spec), 1)
        self.assertEqual(spec[0]["interests"][0]["id"], "6003139266461")

    @patch("apps.assistant.interests.search_ad_interests")
    def test_resolve_interest_keywords_dedupes(self, mock_search):
        mock_search.side_effect = [
            [{"id": "1", "name": "A"}],
            [{"id": "1", "name": "A"}, {"id": "2", "name": "B"}],
        ]
        resolved = resolve_interest_keywords(["x", "y"], access_token="tok")
        self.assertEqual([r["id"] for r in resolved], ["1", "2"])


class AssistantToolTests(TestCase):
    def setUp(self):
        self.workspace = Workspace.objects.create(name="W1")
        self.connection = MetaConnection.objects.create(
            workspace=self.workspace,
            connected=True,
            access_token="tok",
            ad_account_id="act_1",
            facebook_page_id="page1",
            scopes=["ads_mcp_management", "ads_read", "ads_management"],
        )

    @patch("apps.assistant.tools.search_ad_interests")
    def test_execute_search_interests(self, mock_search):
        mock_search.return_value = [{"id": "9", "name": "Travel"}]
        result = execute_tool(self.connection, "search_interests", {"query": "travel"})
        self.assertEqual(result["interests"][0]["id"], "9")

    def test_create_ad_set_rejects_interests_without_ids(self):
        from apps.campaigns.services import CampaignServiceError

        with self.assertRaises(CampaignServiceError):
            execute_tool(
                self.connection,
                "create_ad_set",
                {
                    "campaign_id": "c1",
                    "ad_set_name": "Set",
                    "billing_event": "IMPRESSIONS",
                    "optimization_goal": "LINK_CLICKS",
                    "targeting": {
                        "geo_locations": {"countries": ["KE"]},
                        "flexible_spec": [{"interests": [{"name": "Tourism"}]}],
                    },
                },
            )


@override_settings(OPENAI_API_KEY="")
class AssistantApiTests(TestCase):
    def setUp(self):
        self.client = APIClient()
        self.workspace = Workspace.objects.create(name="W1")
        MetaConnection.objects.create(
            workspace=self.workspace,
            connected=True,
            access_token="tok",
            ad_account_id="act_1",
            scopes=["ads_mcp_management"],
        )

    def test_chat_requires_openai_key(self):
        response = self.client.post(
            reverse("assistant-chat", kwargs={"workspace_id": self.workspace.id}),
            {"message": "list campaigns"},
            format="json",
        )
        self.assertEqual(response.status_code, 503)

    @patch("apps.assistant.views.search_ad_interests")
    def test_interest_search_endpoint(self, mock_search):
        mock_search.return_value = [{"id": "1", "name": "Coffee"}]
        response = self.client.get(
            reverse("assistant-interest-search", kwargs={"workspace_id": self.workspace.id}),
            {"q": "coffee"},
        )
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.json()["results"][0]["id"], "1")
