from unittest.mock import MagicMock, patch

from django.test import SimpleTestCase, TestCase

from apps.accounts.models import MetaConnection, Workspace
from apps.creatives.mappers import humanize_cta, normalize_ad_set, normalize_creative
from apps.creatives.services import (
    CreativeServiceError,
    list_creatives,
    list_publish_targets,
    publish_creative,
)
from apps.meta_graph import MetaGraphError


class CreativeMapperTests(SimpleTestCase):
    def test_flattens_object_story_spec(self):
        creative = normalize_creative(
            {
                "id": "23848",
                "name": "Curtains WhatsApp Creative",
                "status": "ACTIVE",
                "thumbnail_url": "https://cdn.example/thumb.jpg",
                "object_story_spec": {
                    "page_id": "115122070402740",
                    "link_data": {
                        "message": "Premium curtains delivered in Nairobi.",
                        "name": "Dress your windows",
                        "picture": "https://cdn.example/full.jpg",
                        "call_to_action": {"type": "WHATSAPP_MESSAGE"},
                    },
                },
            }
        )
        self.assertEqual(creative["headline"], "Dress your windows")
        self.assertEqual(creative["primaryText"], "Premium curtains delivered in Nairobi.")
        self.assertEqual(creative["cta"], "Send WhatsApp Message")
        self.assertEqual(creative["status"], "active")
        self.assertEqual(creative["imageUrl"], "https://cdn.example/full.jpg")
        self.assertEqual(creative["pageId"], "115122070402740")

    def test_falls_back_to_top_level_fields(self):
        creative = normalize_creative(
            {"id": "1", "title": "Headline", "body": "Body copy", "image_url": "u"}
        )
        self.assertEqual(creative["headline"], "Headline")
        self.assertEqual(creative["primaryText"], "Body copy")
        self.assertEqual(creative["name"], "Headline")

    def test_untitled_when_creative_is_bare(self):
        self.assertEqual(normalize_creative({"id": "1"})["headline"], "Untitled creative")

    def test_humanize_unknown_cta(self):
        self.assertEqual(humanize_cta("EVENT_RSVP"), "Event Rsvp")
        self.assertEqual(humanize_cta(None), "Learn More")


class AdSetMapperTests(SimpleTestCase):
    def test_expands_nested_campaign(self):
        target = normalize_ad_set(
            {
                "id": "adset_1",
                "name": "101-campaign Ad Set",
                "status": "PAUSED",
                "optimization_goal": "CONVERSATIONS",
                "destination_type": "WHATSAPP",
                "campaign": {
                    "id": "camp_1",
                    "name": "101-campaign",
                    "objective": "OUTCOME_SALES",
                },
            }
        )
        self.assertEqual(target["campaignId"], "camp_1")
        self.assertEqual(target["campaignName"], "101-campaign")
        self.assertEqual(target["destinationType"], "WHATSAPP")
        self.assertEqual(target["status"], "paused")


class CreativeServiceTests(TestCase):
    def setUp(self):
        self.workspace = Workspace.objects.create(name="W1")
        self.connection = MetaConnection.objects.create(
            workspace=self.workspace,
            connected=True,
            access_token="tok",
            ad_account_id="act_254153701644458",
            facebook_page_id="115122070402740",
            scopes=["ads_management", "ads_read"],
        )

    def _client(self, mock_cls):
        client = MagicMock()
        client.__enter__.return_value = client
        mock_cls.return_value = client
        return client

    @patch("apps.creatives.services.MetaGraphClient")
    def test_list_creatives_normalizes_results(self, mock_cls):
        client = self._client(mock_cls)
        client.list_ad_creatives.return_value = {
            "data": [{"id": "c1", "name": "Creative One", "title": "Hi"}]
        }
        results = list_creatives(self.connection)
        self.assertEqual(len(results), 1)
        self.assertEqual(results[0]["id"], "c1")
        client.list_ad_creatives.assert_called_once_with("act_254153701644458")

    @patch("apps.creatives.services.MetaGraphClient")
    def test_list_publish_targets(self, mock_cls):
        client = self._client(mock_cls)
        client.list_ad_sets.return_value = {"data": [{"id": "a1", "name": "Ad Set"}]}
        results = list_publish_targets(self.connection)
        self.assertEqual(results[0]["id"], "a1")

    @patch("apps.creatives.services.MetaGraphClient")
    def test_publish_creates_paused_ad_by_default(self, mock_cls):
        client = self._client(mock_cls)
        client.create_ad.return_value = {"id": "ad_1"}

        result = publish_creative(
            self.connection, creative_id="c1", ad_set_id="a1", ad_name="Curtains Ad"
        )

        payload = client.create_ad.call_args[0][1]
        self.assertEqual(payload["status"], "PAUSED")
        self.assertEqual(payload["creative"], {"creative_id": "c1"})
        self.assertEqual(payload["adset_id"], "a1")
        self.assertEqual(payload["name"], "Curtains Ad")
        client.update_ad_set.assert_not_called()
        self.assertEqual(result["id"], "ad_1")
        self.assertFalse(result["activated"])

    @patch("apps.creatives.services.MetaGraphClient")
    def test_publish_with_activate_also_starts_ad_set(self, mock_cls):
        client = self._client(mock_cls)
        client.create_ad.return_value = {"id": "ad_2"}

        result = publish_creative(
            self.connection, creative_id="c1", ad_set_id="a1", activate=True
        )

        self.assertEqual(client.create_ad.call_args[0][1]["status"], "ACTIVE")
        client.update_ad_set.assert_called_once_with("a1", {"status": "ACTIVE"})
        self.assertTrue(result["activated"])

    @patch("apps.creatives.services.MetaGraphClient")
    def test_publish_surfaces_graph_error(self, mock_cls):
        client = self._client(mock_cls)
        client.create_ad.side_effect = MetaGraphError("Creative is not compatible")
        with self.assertRaises(CreativeServiceError) as ctx:
            publish_creative(self.connection, creative_id="c1", ad_set_id="a1")
        self.assertEqual(ctx.exception.status, 502)
        self.assertIn("not compatible", str(ctx.exception))

    def test_publish_requires_ad_set(self):
        with self.assertRaises(CreativeServiceError) as ctx:
            publish_creative(self.connection, creative_id="c1", ad_set_id="")
        self.assertEqual(ctx.exception.status, 400)

    def test_publish_requires_write_scope(self):
        self.connection.scopes = ["ads_read"]
        self.connection.save()
        with self.assertRaises(CreativeServiceError) as ctx:
            publish_creative(self.connection, creative_id="c1", ad_set_id="a1")
        self.assertEqual(ctx.exception.status, 403)


class CreativeApiTests(TestCase):
    def setUp(self):
        self.workspace = Workspace.objects.create(name="W1")
        MetaConnection.objects.create(
            workspace=self.workspace,
            connected=True,
            access_token="tok",
            ad_account_id="act_1",
            scopes=["ads_management"],
        )

    @patch("apps.creatives.views.list_creatives")
    def test_list_endpoint(self, mock_list):
        mock_list.return_value = [{"id": "c1"}]
        response = self.client.get(f"/api/creatives/workspaces/{self.workspace.id}/")
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.json()["results"], [{"id": "c1"}])

    @patch("apps.creatives.views.publish_creative")
    def test_publish_endpoint(self, mock_publish):
        mock_publish.return_value = {"id": "ad_1", "status": "paused"}
        response = self.client.post(
            f"/api/creatives/workspaces/{self.workspace.id}/publish/",
            data={"creative_id": "c1", "ad_set_id": "a1", "activate": True},
            content_type="application/json",
        )
        self.assertEqual(response.status_code, 201)
        self.assertEqual(mock_publish.call_args.kwargs["creative_id"], "c1")
        self.assertTrue(mock_publish.call_args.kwargs["activate"])

    @patch("apps.creatives.views.list_creatives")
    def test_service_error_maps_to_status(self, mock_list):
        mock_list.side_effect = CreativeServiceError("nope", status=403)
        response = self.client.get(f"/api/creatives/workspaces/{self.workspace.id}/")
        self.assertEqual(response.status_code, 403)
