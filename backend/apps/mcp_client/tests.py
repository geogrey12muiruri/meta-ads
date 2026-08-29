import json

import httpx
from django.test import SimpleTestCase, override_settings

from apps.mcp_client import (
    MetaAdsMCPAuthError,
    MetaAdsMCPClient,
    MetaAdsMCPError,
    MetaAdsMCPTransportError,
)


def _mock_transport(handler):
    return httpx.MockTransport(handler)


@override_settings(META_ADS_MCP_URL="https://mcp.example.test/ads")
class MetaAdsMCPClientTests(SimpleTestCase):
    def test_requires_access_token(self):
        with self.assertRaises(MetaAdsMCPAuthError):
            MetaAdsMCPClient("")

    def test_list_tools(self):
        def handler(request: httpx.Request) -> httpx.Response:
            self.assertEqual(request.headers["Authorization"], "Bearer tok_abc")
            body = json.loads(request.content)
            self.assertEqual(body["method"], "tools/list")
            return httpx.Response(
                200,
                json={
                    "jsonrpc": "2.0",
                    "id": body["id"],
                    "result": {
                        "tools": [
                            {"name": "ads_get_ad_accounts"},
                            {"name": "ads_get_ad_entities"},
                        ]
                    },
                },
            )

        with MetaAdsMCPClient("tok_abc", transport=_mock_transport(handler)) as client:
            tools = client.list_tools()
        self.assertEqual(len(tools), 2)
        self.assertEqual(tools[0]["name"], "ads_get_ad_accounts")

    def test_call_tool_unwraps_text_json(self):
        def handler(request: httpx.Request) -> httpx.Response:
            body = json.loads(request.content)
            self.assertEqual(body["method"], "tools/call")
            self.assertEqual(body["params"]["name"], "ads_get_ad_entities")
            return httpx.Response(
                200,
                json={
                    "jsonrpc": "2.0",
                    "id": body["id"],
                    "result": {
                        "content": [
                            {
                                "type": "text",
                                "text": json.dumps(
                                    {
                                        "data": [
                                            {"id": "1", "name": "Fort Jesus", "status": "ACTIVE"}
                                        ]
                                    }
                                ),
                            }
                        ]
                    },
                },
            )

        with MetaAdsMCPClient("tok", transport=_mock_transport(handler)) as client:
            result = client.get_campaigns("act_1")
        self.assertEqual(result["data"][0]["name"], "Fort Jesus")

    def test_401_raises_auth_error(self):
        def handler(request: httpx.Request) -> httpx.Response:
            return httpx.Response(401, text="unauthorized")

        with MetaAdsMCPClient("bad", transport=_mock_transport(handler)) as client:
            with self.assertRaises(MetaAdsMCPAuthError):
                client.list_tools()

    def test_rpc_error_raises(self):
        def handler(request: httpx.Request) -> httpx.Response:
            body = json.loads(request.content)
            return httpx.Response(
                200,
                json={
                    "jsonrpc": "2.0",
                    "id": body["id"],
                    "error": {"code": -32000, "message": "tool not rolled out"},
                },
            )

        with MetaAdsMCPClient("tok", transport=_mock_transport(handler)) as client:
            with self.assertRaises(MetaAdsMCPError) as ctx:
                client.call_tool("ads_get_ad_accounts")
        self.assertEqual(ctx.exception.code, -32000)

    def test_update_entity_payload(self):
        seen = {}

        def handler(request: httpx.Request) -> httpx.Response:
            body = json.loads(request.content)
            seen["params"] = body["params"]
            return httpx.Response(
                200,
                json={
                    "jsonrpc": "2.0",
                    "id": body["id"],
                    "result": {"structuredContent": {"success": True}},
                },
            )

        with MetaAdsMCPClient("tok", transport=_mock_transport(handler)) as client:
            result = client.update_entity(
                ad_account_id="act_1",
                entity_id="120",
                entity_type="campaign",
                status="PAUSED",
            )
        self.assertTrue(result["success"])
        self.assertEqual(seen["params"]["name"], "ads_update_entity")
        self.assertEqual(seen["params"]["arguments"]["fields"]["status"], "PAUSED")
        self.assertEqual(seen["params"]["arguments"]["ad_account_id"], "act_1")

    def test_call_tool_serializes_json_string_fields(self):
        seen = {}

        def handler(request: httpx.Request) -> httpx.Response:
            body = json.loads(request.content)
            seen["arguments"] = body["params"]["arguments"]
            return httpx.Response(
                200,
                json={
                    "jsonrpc": "2.0",
                    "id": body["id"],
                    "result": {"structuredContent": {"id": "adset1"}},
                },
            )

        with MetaAdsMCPClient("tok", transport=_mock_transport(handler)) as client:
            client.call_tool(
                "ads_create_ad_set",
                {
                    "ad_account_id": "act_1",
                    "targeting": {"geo_locations": {"countries": ["KE"]}},
                    "promoted_object": {"page_id": "page1"},
                    "special_ad_categories": [],
                },
            )

        self.assertIsInstance(seen["arguments"]["targeting"], str)
        self.assertIn("KE", seen["arguments"]["targeting"])
        self.assertEqual(seen["arguments"]["promoted_object"], '{"page_id": "page1"}')
        self.assertEqual(seen["arguments"]["special_ad_categories"], "[]")

    def test_http_error_maps_to_transport(self):
        def handler(request: httpx.Request) -> httpx.Response:
            return httpx.Response(503, text="unavailable")

        with MetaAdsMCPClient("tok", transport=_mock_transport(handler)) as client:
            with self.assertRaises(MetaAdsMCPTransportError):
                client.list_tools()
