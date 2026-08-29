from django.test import SimpleTestCase

from apps.meta_graph.objectives import (
    build_promoted_object,
    infer_optimization_goal,
    normalize_destination_type,
    resolve_optimization_goal,
)


class DestinationNormalizationTests(SimpleTestCase):
    def test_free_text_maps_to_enum(self):
        self.assertEqual(normalize_destination_type("whatsapp messages"), "WHATSAPP")
        self.assertEqual(normalize_destination_type("Messenger"), "MESSENGER")
        self.assertEqual(normalize_destination_type("instagram direct"), "INSTAGRAM_DIRECT")
        self.assertEqual(normalize_destination_type("my website"), "WEBSITE")
        self.assertEqual(normalize_destination_type("phone call"), "PHONE_CALL")
        self.assertEqual(normalize_destination_type(None), "")


class InferGoalTests(SimpleTestCase):
    def test_sales_without_pixel_falls_back(self):
        self.assertEqual(
            infer_optimization_goal("OUTCOME_SALES", has_pixel=False), "LINK_CLICKS"
        )

    def test_sales_with_pixel_uses_conversions(self):
        self.assertEqual(
            infer_optimization_goal("OUTCOME_SALES", has_pixel=True), "OFFSITE_CONVERSIONS"
        )

    def test_messaging_destination_prefers_conversations(self):
        self.assertEqual(
            infer_optimization_goal(
                "OUTCOME_SALES", destination_type="WHATSAPP", has_page=True
            ),
            "CONVERSATIONS",
        )

    def test_engagement_without_page_uses_post_engagement(self):
        self.assertEqual(
            infer_optimization_goal("OUTCOME_ENGAGEMENT", has_page=False), "POST_ENGAGEMENT"
        )

    def test_messaging_destination_without_page_falls_back(self):
        self.assertEqual(
            infer_optimization_goal(
                "OUTCOME_SALES", destination_type="WHATSAPP", has_page=False
            ),
            "LINK_CLICKS",
        )


class ResolveGoalTests(SimpleTestCase):
    def test_incompatible_goal_is_replaced_with_note(self):
        goal, note = resolve_optimization_goal(
            "OUTCOME_AWARENESS", requested_goal="LEAD_GENERATION"
        )
        self.assertEqual(goal, "REACH")
        self.assertIn("not valid", note)

    def test_compatible_goal_passes_through(self):
        goal, note = resolve_optimization_goal(
            "OUTCOME_TRAFFIC", requested_goal="LANDING_PAGE_VIEWS"
        )
        self.assertEqual(goal, "LANDING_PAGE_VIEWS")
        self.assertEqual(note, "")

    def test_pixel_goal_without_pixel_downgrades(self):
        goal, note = resolve_optimization_goal(
            "OUTCOME_SALES", requested_goal="OFFSITE_CONVERSIONS", has_pixel=False
        )
        self.assertEqual(goal, "LINK_CLICKS")
        self.assertIn("Pixel", note)


class PromotedObjectTests(SimpleTestCase):
    def test_conversations_uses_page(self):
        self.assertEqual(
            build_promoted_object(optimization_goal="CONVERSATIONS", page_id="p1"),
            {"page_id": "p1"},
        )

    def test_conversions_uses_pixel_and_event(self):
        self.assertEqual(
            build_promoted_object(optimization_goal="OFFSITE_CONVERSIONS", pixel_id="px"),
            {"pixel_id": "px", "custom_event_type": "PURCHASE"},
        )

    def test_link_clicks_needs_nothing(self):
        self.assertEqual(build_promoted_object(optimization_goal="LINK_CLICKS"), {})
