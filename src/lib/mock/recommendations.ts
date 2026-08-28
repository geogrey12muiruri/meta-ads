import type { Insight, Recommendation } from "@/lib/types";

export const insights: Insight[] = [
  {
    id: "insight-1",
    campaignId: "camp-1",
    title: "Strong audience performance",
    description:
      "Mombasa Tourists ad set is delivering 18% lower cost per result than your account average.",
    impact: "high",
    type: "opportunity",
  },
  {
    id: "insight-2",
    campaignId: "camp-1",
    title: "Budget headroom available",
    description:
      "Fort Jesus Experience is pacing below daily budget. Consider increasing spend by 15%.",
    impact: "medium",
    type: "optimization",
  },
  {
    id: "insight-3",
    campaignId: "camp-3",
    title: "Creative fatigue detected",
    description:
      "Weekend Coastal Escape CTR has dropped 22% over the past 7 days. New creative variations recommended.",
    impact: "high",
    type: "warning",
  },
];

export const recommendations: Recommendation[] = [
  {
    id: "rec-1",
    title: "Scale Fort Jesus campaign",
    description:
      "This campaign has the best ROAS in your account. Increasing budget by 20% could add ~25 more leads per week.",
    action: "Increase budget",
  },
  {
    id: "rec-2",
    title: "Refresh weekend creative",
    description:
      "Your Weekend Coastal Escape ads are showing signs of fatigue. Generate 2-3 new variations to restore performance.",
    action: "Create variations",
  },
  {
    id: "rec-3",
    title: "Expand water taxi audience",
    description:
      "Similar audiences to Coastal Locals could reach an additional 80K people at comparable cost per result.",
    action: "Create audience",
  },
];

export function getInsightsByCampaignId(campaignId: string): Insight[] {
  return insights.filter((i) => i.campaignId === campaignId);
}
