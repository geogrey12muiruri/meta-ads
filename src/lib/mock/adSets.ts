import type { AdSet } from "@/lib/types";

export const adSets: AdSet[] = [
  {
    id: "adset-1",
    campaignId: "camp-1",
    name: "Mombasa Tourists — 25-45",
    status: "active",
    audience: "Mombasa Travelers",
    spend: 10200,
    results: 72,
    budget: 600,
  },
  {
    id: "adset-2",
    campaignId: "camp-1",
    name: "Nairobi Weekend Visitors",
    status: "active",
    audience: "Instagram Engagers",
    spend: 8300,
    results: 52,
    budget: 400,
  },
  {
    id: "adset-3",
    campaignId: "camp-2",
    name: "Coastal Locals",
    status: "active",
    audience: "Website Visitors — 30 Days",
    spend: 12800,
    results: 89,
    budget: 800,
  },
  {
    id: "adset-4",
    campaignId: "camp-4",
    name: "Luxury Travelers",
    status: "active",
    audience: "Previous Customers",
    spend: 3800,
    results: 22,
    budget: 500,
  },
];

export function getAdSetsByCampaignId(campaignId: string): AdSet[] {
  return adSets.filter((a) => a.campaignId === campaignId);
}
