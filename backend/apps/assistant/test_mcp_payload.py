from django.test import SimpleTestCase

from apps.assistant.mcp_payload import (
    MCP_JSON_STRING_FIELDS,
    deserialize_mcp_json_dict,
    mcp_json,
    parse_mcp_json,
    prepare_mcp_arguments,
    serialize_mcp_json_value,
    serialize_mcp_tool_arguments,
)


class McpSerializationTests(SimpleTestCase):
    def test_mcp_json_string_fields_include_meta_quirks(self):
        self.assertIn("targeting", MCP_JSON_STRING_FIELDS)
        self.assertIn("promoted_object", MCP_JSON_STRING_FIELDS)
        self.assertIn("special_ad_categories", MCP_JSON_STRING_FIELDS)

    def test_serialize_mcp_json_value_encodes_dict(self):
        value = serialize_mcp_json_value({"countries": ["KE"]})
        self.assertEqual(value, '{"countries": ["KE"]}')

    def test_serialize_mcp_json_value_passes_through_valid_json_string(self):
        raw = '{"age_min": 18}'
        self.assertEqual(serialize_mcp_json_value(raw), raw)

    def test_serialize_mcp_json_value_wraps_invalid_json_string(self):
        self.assertEqual(serialize_mcp_json_value("not-json"), '"not-json"')

    def test_serialize_mcp_json_value_uses_default_for_empty(self):
        self.assertEqual(serialize_mcp_json_value(None), "{}")
        self.assertEqual(serialize_mcp_json_value(""), "{}")
        self.assertEqual(serialize_mcp_json_value("   "), "{}")

    def test_deserialize_mcp_json_dict_accepts_dict_or_string(self):
        self.assertEqual(deserialize_mcp_json_dict('{"age_min": 18}')["age_min"], 18)
        self.assertEqual(deserialize_mcp_json_dict({"age_min": 18})["age_min"], 18)
        self.assertEqual(deserialize_mcp_json_dict("bad"), {})
        self.assertEqual(deserialize_mcp_json_dict(["x"]), {})

    def test_serialize_mcp_tool_arguments_stringifies_targeting(self):
        prepared = serialize_mcp_tool_arguments(
            {
                "ad_account_id": "act_1",
                "targeting": {"geo_locations": {"countries": ["KE"]}},
            }
        )
        self.assertIsInstance(prepared["targeting"], str)
        self.assertIn("KE", prepared["targeting"])
        self.assertEqual(prepared["ad_account_id"], "act_1")

    def test_serialize_mcp_tool_arguments_stringifies_promoted_object(self):
        prepared = serialize_mcp_tool_arguments(
            {"promoted_object": {"page_id": "115122070402740"}}
        )
        self.assertEqual(prepared["promoted_object"], '{"page_id": "115122070402740"}')

    def test_serialize_mcp_tool_arguments_normalizes_special_ad_categories(self):
        prepared = serialize_mcp_tool_arguments({"special_ad_categories": []})
        self.assertEqual(prepared["special_ad_categories"], "[]")

        prepared = serialize_mcp_tool_arguments({"special_ad_categories": ["HOUSING"]})
        self.assertEqual(prepared["special_ad_categories"], '["HOUSING"]')

    def test_serialize_mcp_tool_arguments_leaves_scalar_fields(self):
        prepared = serialize_mcp_tool_arguments(
            {"campaign_name": "Fort Jesus", "objective": "OUTCOME_TRAFFIC"}
        )
        self.assertEqual(prepared["campaign_name"], "Fort Jesus")

    def test_backward_compatible_aliases(self):
        self.assertIs(mcp_json, serialize_mcp_json_value)
        self.assertIs(parse_mcp_json, deserialize_mcp_json_dict)
        self.assertIs(prepare_mcp_arguments, serialize_mcp_tool_arguments)
