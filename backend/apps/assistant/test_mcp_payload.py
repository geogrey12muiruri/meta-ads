from django.test import SimpleTestCase

from apps.assistant.mcp_payload import mcp_json, parse_mcp_json


class McpPayloadTests(SimpleTestCase):
    def test_mcp_json_serializes_dict(self):
        value = mcp_json({"countries": ["KE"]})
        self.assertEqual(value, '{"countries": ["KE"]}')

    def test_parse_mcp_json_accepts_dict_or_string(self):
        self.assertEqual(parse_mcp_json('{"age_min": 18}')["age_min"], 18)
        self.assertEqual(parse_mcp_json({"age_min": 18})["age_min"], 18)
