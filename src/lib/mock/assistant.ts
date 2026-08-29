import type { CampaignPlan, Workspace, MetaConnection } from "@/lib/types";

export const defaultCampaignPlan: CampaignPlan = {
  campaignName: "Fort Jesus Experience",
  objective: "Lead Generation",
  audience: "Tourists in Mombasa",
  budget: "KSh 1,000/day",
  placements: "Facebook + Instagram",
  creative: "Fort Jesus Experience Creative",
  cta: "Book Now",
  destination: "WhatsApp",
};

export const workspace: Workspace = {
  id: "ws-1",
  name: "Coastal Adventures",
  businessName: "Coastal Adventures Kenya",
  timezone: "Africa/Nairobi",
};

export const metaConnection: MetaConnection = {
  connected: true,
  adAccount: "Coastal Adventures (act_123456789)",
  facebookPage: "Coastal Adventures Kenya",
  instagramAccount: "@coastaladventures.ke",
  pixel: "Coastal Pixel (ID: 987654321)",
  hasAdsMcpManagement: true,
  hasAdsManagement: true,
};

export const suggestedPrompts = [
  "Create a campaign for my Fort Jesus experience targeting tourists in Mombasa",
  "Analyze my ads",
  "Improve campaign performance",
  "Create new creatives",
];

export const assistantExampleMessages = [
  {
    id: "msg-1",
    role: "user" as const,
    content: "Create a campaign for our Fort Jesus experience.",
    timestamp: new Date("2026-03-11T10:00:00"),
  },
  {
    id: "msg-2",
    role: "assistant" as const,
    content:
      "Here's the campaign setup I'd recommend based on your goals and audience data.",
    plan: defaultCampaignPlan,
    timestamp: new Date("2026-03-11T10:00:05"),
  },
];

export const analyticsAiResponse =
  "Your cost per lead increased 12% this week, primarily driven by the Weekend Coastal Escape campaign. CTR dropped 22% on that creative, suggesting fatigue. I'd recommend pausing that campaign and reallocating budget to Fort Jesus Experience, which is delivering 18% lower cost per result.";
