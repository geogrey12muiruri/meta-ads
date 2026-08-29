from unittest.mock import MagicMock, patch

from django.test import SimpleTestCase, TestCase, override_settings
from django.urls import reverse
from rest_framework.test import APIClient

from apps.accounts.models import MetaConnection, Workspace
from apps.assistant.agent import run_assistant
from apps.assistant.campaigns import normalize_special_ad_categories
from apps.assistant.interests import build_flexible_spec, resolve_interest_keywords
from apps.assistant.tools import execute_tool
from apps.campaigns.services import CampaignServiceError


class InterestHelperTests(SimpleTestCase):
    def test_normalize_special_ad_categories_json_string(self):
        self.assertEqual(normalize_special_ad_categories([]), "[]")
        self.assertEqual(normalize_special_ad_categories(["HOUSING"]), '["HOUSING"]')
        self.assertEqual(normalize_special_ad_categories("no special"), "[]")
        self.assertEqual(normalize_special_ad_categories('["EMPLOYMENT"]'), '["EMPLOYMENT"]')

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

    @patch("apps.assistant.tools.MetaAdsMCPClient")
    def test_create_campaign_via_mcp(self, mock_client_cls):
        mock_client = MagicMock()
        mock_client.__enter__.return_value = mock_client
        mock_client.create_campaign.return_value = {"id": "120", "status": "PAUSED"}
        mock_client_cls.return_value = mock_client

        result = execute_tool(
            self.connection,
            "create_campaign",
            {
                "campaign_name": "Safari Lodge",
                "objective": "OUTCOME_TRAFFIC",
                "daily_budget_cents": 50000,
            },
        )
        self.assertEqual(result["id"], "120")
        payload = mock_client.create_campaign.call_args[0][0]
        self.assertEqual(payload["campaign_name"], "Safari Lodge")
        self.assertEqual(payload["campaign_daily_budget"], 50000)
        self.assertEqual(payload["special_ad_categories"], "[]")
        self.assertNotIn("is_adset_budget_sharing_enabled", payload)
        self.assertEqual(payload["ad_account_id"], "act_1")

    @patch("apps.assistant.tools.MetaAdsMCPClient")
    def test_create_campaign_lifetime_budget_from_run_days(self, mock_client_cls):
        mock_client = MagicMock()
        mock_client.__enter__.return_value = mock_client
        mock_client.create_campaign.return_value = {"id": "121", "status": "PAUSED"}
        mock_client_cls.return_value = mock_client

        execute_tool(
            self.connection,
            "create_campaign",
            {
                "campaign_name": "omar-campaign-1",
                "objective": "OUTCOME_SALES",
                "daily_budget_cents": 70000,
                "run_days": 10,
            },
        )
        payload = mock_client.create_campaign.call_args[0][0]
        self.assertEqual(payload["campaign_lifetime_budget"], 700000)
        self.assertNotIn("campaign_daily_budget", payload)

    @patch("apps.assistant.tools.MetaAdsMCPClient")
    def test_create_ad_set_with_interest_ids(self, mock_client_cls):
        mock_client = MagicMock()
        mock_client.__enter__.return_value = mock_client
        mock_client.call_tool.return_value = {"id": "adset1"}
        mock_client_cls.return_value = mock_client

        result = execute_tool(
            self.connection,
            "create_ad_set",
            {
                "campaign_id": "c1",
                "ad_set_name": "Coastal",
                "billing_event": "IMPRESSIONS",
                "optimization_goal": "LINK_CLICKS",
                "targeting": {
                    "geo_locations": {"countries": ["KE"]},
                    "flexible_spec": [{"interests": [{"id": "6003139266461", "name": "Tourism"}]}],
                },
            },
        )
        self.assertEqual(result["id"], "adset1")
        mock_client.call_tool.assert_called_once()
        self.assertEqual(mock_client.call_tool.call_args[0][0], "ads_create_ad_set")
        payload = mock_client.call_tool.call_args[0][1]
        self.assertIsInstance(payload["targeting"], str)
        self.assertIn("6003139266461", payload["targeting"])
        self.assertEqual(payload["promoted_object"], '{"page_id": "page1"}')

    def test_format_tool_payload_includes_summary(self):
        from apps.assistant.formatting import format_tool_payload

        payload = format_tool_payload(
            "suggest_audience",
            {
                "ok": True,
                "summary": "Mombasa tourists",
                "demographics": {"age_min": 18, "age_max": 65, "geo_locations": {"countries": ["KE"]}},
                "interests": [{"id": "1", "name": "Travel"}],
                "targeting": {},
            },
        )
        self.assertIn("Mombasa tourists", payload)
        self.assertIn('"summary"', payload)

    def test_unknown_tool(self):
        with self.assertRaises(CampaignServiceError) as ctx:
            execute_tool(self.connection, "invent_ids", {})
        self.assertEqual(ctx.exception.status, 400)


class _FakeFunction:
    def __init__(self, name, arguments):
        self.name = name
        self.arguments = arguments


class _FakeToolCall:
    def __init__(self, call_id, name, arguments):
        self.id = call_id
        self.function = _FakeFunction(name, arguments)


class _FakeMessage:
    def __init__(self, content=None, tool_calls=None):
        self.content = content
        self.tool_calls = tool_calls


class _FakeResponse:
    def __init__(self, message):
        self.choices = [type("Choice", (), {"message": message})()]


@override_settings(OPENAI_API_KEY="sk-test", OPENAI_MODEL="gpt-4o-mini")
class AssistantAgentTests(TestCase):
    def setUp(self):
        self.workspace = Workspace.objects.create(name="W1")
        self.connection = MetaConnection.objects.create(
            workspace=self.workspace,
            connected=True,
            access_token="tok",
            ad_account_id="act_1",
            scopes=["ads_mcp_management"],
        )

    @patch("apps.assistant.tools.list_campaigns")
    @patch("apps.assistant.agent.OpenAI")
    def test_run_assistant_tool_loop(self, mock_openai_cls, mock_list):
        mock_list.return_value = [{"id": "c1", "name": "Fort Jesus"}]
        client = MagicMock()
        mock_openai_cls.return_value = client
        client.chat.completions.create.side_effect = [
            _FakeResponse(
                _FakeMessage(
                    tool_calls=[_FakeToolCall("tc1", "list_campaigns", "{}")]
                )
            ),
            _FakeResponse(_FakeMessage(content="You have 1 campaign: Fort Jesus.")),
        ]

        result = run_assistant(self.connection, "list my campaigns")
        self.assertEqual(result["reply"], "You have 1 campaign: Fort Jesus.")
        self.assertEqual(result["tool_trace"][0]["tool"], "list_campaigns")
        self.assertTrue(result["tool_trace"][0]["ok"])
        self.assertEqual(result["model"], "gpt-4o-mini")

    def test_run_assistant_requires_meta_connection(self):
        self.connection.connected = False
        self.connection.save()
        from apps.assistant.agent import AssistantError

        with self.assertRaises(AssistantError) as ctx:
            run_assistant(self.connection, "hello")
        self.assertEqual(ctx.exception.status, 400)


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

    def test_chat_requires_message(self):
        response = self.client.post(
            reverse("assistant-chat", kwargs={"workspace_id": self.workspace.id}),
            {},
            format="json",
        )
        self.assertEqual(response.status_code, 400)

    @patch("apps.assistant.views.suggest_audience")
    def test_audience_suggest_endpoint(self, mock_suggest):
        mock_suggest.return_value = {
            "ok": True,
            "summary": "Kenya tourists",
            "interests": [{"id": "1", "name": "Tourism"}],
            "targeting": {"geo_locations": {"countries": ["KE"]}},
        }
        response = self.client.post(
            reverse("assistant-audience-suggest", kwargs={"workspace_id": self.workspace.id}),
            {"brief": "Safari lodge bookings in Kenya"},
            format="json",
        )
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.json()["interests"][0]["id"], "1")
        mock_suggest.assert_called_once()

    @patch("apps.assistant.views.search_ad_interests")
    def test_interest_search_endpoint(self, mock_search):
        mock_search.return_value = [{"id": "1", "name": "Coffee"}]
        response = self.client.get(
            reverse("assistant-interest-search", kwargs={"workspace_id": self.workspace.id}),
            {"q": "coffee"},
        )
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.json()["results"][0]["id"], "1")

    @override_settings(OPENAI_API_KEY="sk-test")
    @patch("apps.assistant.views.create_local_campaign")
    def test_create_local_campaign_endpoint(self, mock_playbook):
        mock_playbook.return_value = {
            "ok": True,
            "campaign": {"id": "c1", "name": "Fort Jesus Experience"},
            "ad_set": {"id": "a1", "name": "Fort Jesus Experience Ad Set"},
            "audience": {"interests": [{"id": "1", "name": "Tourism"}]},
        }
        response = self.client.post(
            reverse("assistant-campaign-create-local", kwargs={"workspace_id": self.workspace.id}),
            {
                "brief": "Fort Jesus tours in Mombasa",
                "campaign_name": "Fort Jesus Experience",
                "total_budget_cents": 700000,
                "run_days": 10,
            },
            format="json",
        )
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.json()["campaign"]["id"], "c1")
        mock_playbook.assert_called_once()
