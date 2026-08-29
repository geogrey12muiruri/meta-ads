from django.test import TestCase, override_settings

from apps.accounts.models import MetaConnection, Workspace
from apps.assistant.readiness import assess_connection_readiness


@override_settings(OPENAI_API_KEY="sk-test")
class ReadinessTests(TestCase):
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

    def test_ready_when_fully_configured(self):
        result = assess_connection_readiness(self.connection)
        self.assertTrue(result["ready"])
        self.assertEqual(result["blockers"], [])
        self.assertEqual(result["context"]["ad_account_id"], "act_1")

    def test_blocker_when_no_ad_account(self):
        self.connection.ad_account_id = ""
        self.connection.save()
        result = assess_connection_readiness(self.connection)
        self.assertFalse(result["ready"])
        self.assertTrue(any("ad account" in b.lower() for b in result["blockers"]))

    def test_ready_with_ads_management_only(self):
        self.connection.scopes = ["ads_management", "ads_read"]
        self.connection.save()
        result = assess_connection_readiness(self.connection)
        self.assertTrue(result["ready"])

    def test_blocker_without_ads_management(self):
        self.connection.scopes = ["ads_read", "pages_show_list"]
        self.connection.save()
        result = assess_connection_readiness(self.connection)
        self.assertFalse(result["ready"])
        self.assertTrue(any("ads_management" in b for b in result["blockers"]))

    def test_warning_when_no_page(self):
        self.connection.facebook_page_id = ""
        self.connection.save()
        result = assess_connection_readiness(self.connection)
        self.assertTrue(result["ready"])
        self.assertTrue(any("page" in w.lower() for w in result["warnings"]))
