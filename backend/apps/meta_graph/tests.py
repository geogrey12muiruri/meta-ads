import json

import httpx
from django.test import SimpleTestCase, override_settings

from apps.meta_graph import MetaGraphAuthError, MetaGraphClient, MetaGraphError
from apps.meta_graph.encoding import encode_graph_form
from apps.meta_graph.payloads import build_graph_ad_set_payload, build_graph_campaign_payload


def _mock_transport(handler):
    return httpx.MockTransport(handler)


class GraphEncodingTests(SimpleTestCase):
    def test_encode_graph_form_jsonifies_nested_values(self):
        encoded = encode_graph_form(
            {
                "name": "Fort Jesus",
                "targeting": {"geo_locations": {"countries": ["KE"]}},
                "special_ad_categories": [],
            }
        )
        self.assertEqual(encoded["name"], "Fort Jesus")
        self.assertIn("KE", encoded["targeting"])
        self.assertEqual(encoded["special_ad_categories"], "[]")


class GraphPayloadTests(SimpleTestCase):
    def test_build_graph_campaign_payload(self):
        payload = build_graph_campaign_payload(
            {
                "campaign_name": "Fort Jesus Experience",
                "objective": "OUTCOME_AWARENESS",
                "lifetime_budget_cents": 700000,
                "run_days": 7,
            }
        )
        self.assertEqual(payload["name"], "Fort Jesus Experience")
        self.assertEqual(payload["lifetime_budget"], 700000)
        self.assertEqual(payload["special_ad_categories"], [])
        self.assertEqual(payload["status"], "PAUSED")
        self.assertIn("start_time", payload)
        self.assertIn("stop_time", payload)
        self.assertNotIn("campaign_start_time", payload)


@override_settings(META_GRAPH_BASE="https://graph.example.test/v22.0")
class MetaGraphClientTests(SimpleTestCase):
    def test_create_campaign_returns_id(self):
        seen = {}

        def handler(request: httpx.Request) -> httpx.Response:
            seen["path"] = request.url.path
            seen["form"] = dict(request.url.params)
            body = request.read().decode()
            seen["data"] = body
            return httpx.Response(200, json={"id": "120210000000001"})

        with MetaGraphClient("tok", transport=_mock_transport(handler)) as client:
            result = client.create_campaign(
                "act_1",
                {
                    "name": "Fort Jesus Experience",
                    "objective": "OUTCOME_AWARENESS",
                    "status": "PAUSED",
                    "special_ad_categories": [],
                    "lifetime_budget": 700000,
                },
            )

        self.assertEqual(result["id"], "120210000000001")
        self.assertIn("/act_1/campaigns", seen["path"])

    def test_create_ad_set_json_encodes_targeting(self):
        seen = {}

        def handler(request: httpx.Request) -> httpx.Response:
            seen["body"] = request.read().decode()
            return httpx.Response(200, json={"id": "23850000000001"})

        with MetaGraphClient("tok", transport=_mock_transport(handler)) as client:
            result = client.create_ad_set(
                "act_1",
                {
                    "name": "Coastal",
                    "campaign_id": "120",
                    "billing_event": "IMPRESSIONS",
                    "optimization_goal": "REACH",
                    "targeting": {
                        "geo_locations": {"countries": ["KE"]},
                        "flexible_spec": [
                            {"interests": [{"id": "6003430696269", "name": "Tourism"}]}
                        ],
                    },
                    "status": "PAUSED",
                },
            )

        self.assertEqual(result["id"], "23850000000001")
        self.assertIn("6003430696269", seen["body"])

    def test_graph_error_raises(self):
        def handler(request: httpx.Request) -> httpx.Response:
            return httpx.Response(
                400,
                json={"error": {"message": "Invalid parameter", "code": 100}},
            )

        with MetaGraphClient("tok", transport=_mock_transport(handler)) as client:
            with self.assertRaises(MetaGraphError) as ctx:
                client.list_campaigns("act_1")
        self.assertEqual(ctx.exception.code, 100)

    def test_graph_auth_error(self):
        def handler(request: httpx.Request) -> httpx.Response:
            return httpx.Response(
                400,
                json={"error": {"message": "Invalid OAuth access token", "code": 190}},
            )

        with MetaGraphClient("tok", transport=_mock_transport(handler)) as client:
            with self.assertRaises(MetaGraphAuthError):
                client.list_campaigns("act_1")
