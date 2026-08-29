from django.test import SimpleTestCase

from apps.meta_graph.geo import build_geo_locations, merge_geo_locations


class BuildGeoLocationTests(SimpleTestCase):
    def test_city_becomes_radius_entry(self):
        geo = build_geo_locations(
            [{"key": "1024157", "name": "Nairobi", "type": "city", "country_code": "KE"}],
            radius_miles=10,
        )
        self.assertEqual(
            geo["cities"], [{"key": "1024157", "radius": 10, "distance_unit": "mile"}]
        )

    def test_country_uses_country_code(self):
        geo = build_geo_locations([{"key": "KE", "name": "Kenya", "type": "country"}])
        self.assertEqual(geo["countries"], ["KE"])

    def test_entries_without_key_are_skipped(self):
        self.assertEqual(build_geo_locations([{"name": "Nowhere", "type": "city"}]), {})


class MergeGeoLocationTests(SimpleTestCase):
    def test_city_targeting_replaces_country(self):
        merged = merge_geo_locations(
            {"countries": ["KE"]},
            {"cities": [{"key": "1024157", "radius": 15, "distance_unit": "mile"}]},
        )
        self.assertNotIn("countries", merged)
        self.assertEqual(len(merged["cities"]), 1)

    def test_empty_extra_returns_base(self):
        base = {"countries": ["KE"]}
        self.assertEqual(merge_geo_locations(base, {}), base)
