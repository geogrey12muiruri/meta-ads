import type { Campaign } from "@/lib/types";

export const campaigns: Campaign[] = [
  {
    id: "camp-1",
    name: "Fort Jesus Experience",
    status: "active",
    objective: "lead_generation",
    spend: 18500,
    results: 124,
    costPerResult: 149,
    roas: 3.4,
    trend: "up",
    trendPercent: 12,
    dailyBudget: 1000,
    startDate: "2026-02-01",
  },
  {
    id: "camp-2",
    name: "Mombasa Water Taxi",
    status: "active",
    objective: "conversions",
    spend: 12800,
    results: 89,
    costPerResult: 144,
    roas: 2.8,
    trend: "up",
    trendPercent: 8,
    dailyBudget: 800,
    startDate: "2026-02-10",
  },
  {
    id: "camp-3",
    name: "Weekend Coastal Escape",
    status: "paused",
    objective: "traffic",
    spend: 7200,
    results: 52,
    costPerResult: 138,
    roas: 2.1,
    trend: "down",
    trendPercent: 5,
    dailyBudget: 600,
    startDate: "2026-01-15",
  },
  {
    id: "camp-4",
    name: "Private Boat Charter",
    status: "active",
    objective: "lead_generation",
    spend: 3800,
    results: 22,
    costPerResult: 173,
    roas: 4.2,
    trend: "flat",
    trendPercent: 0,
    dailyBudget: 500,
    startDate: "2026-02-20",
  },
];

export function getCampaignById(id: string): Campaign | undefined {
  return campaigns.find((c) => c.id === id);
}
