from django.test import SimpleTestCase

from apps.meta_graph.placements import apply_placements, normalize_publisher_platforms


class NormalizePlatformTests(SimpleTestCase):
    def test_accepts_string_list_and_aliases(self):
        self.assertEqual(normalize_publisher_platforms("Facebook"), ["facebook"])
        self.assertEqual(normalize_publisher_platforms(["FB", "IG"]), ["facebook", "instagram"])
        self.assertEqual(
            normalize_publisher_platforms("facebook, audience network"),
            ["facebook", "audience_network"],
        )

    def test_unknown_values_are_dropped(self):
        self.assertEqual(normalize_publisher_platforms(["tiktok"]), [])
        self.assertEqual(normalize_publisher_platforms(None), [])


class ApplyPlacementTests(SimpleTestCase):
    def test_facebook_only_adds_positions(self):
        targeting = apply_placements({"geo_locations": {"countries": ["KE"]}}, ["facebook"])
        self.assertEqual(targeting["publisher_platforms"], ["facebook"])
        self.assertIn("feed", targeting["facebook_positions"])

    def test_no_placements_leaves_targeting_untouched(self):
        original = {"geo_locations": {"countries": ["KE"]}}
        self.assertEqual(apply_placements(original, None), original)
