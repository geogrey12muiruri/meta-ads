import type {
  ActivityItem,
  DashboardMetrics,
  PerformanceDataPoint,
} from "@/lib/types";

export const dashboardMetrics: DashboardMetrics = {
  spend: 42300,
  results: 287,
  costPerResult: 147,
  roas: 3.06,
};

function generateSeries(days: number): PerformanceDataPoint[] {
  const data: PerformanceDataPoint[] = [];
  const today = new Date();

  for (let i = days - 1; i >= 0; i--) {
    const date = new Date(today);
    date.setDate(date.getDate() - i);
    const baseSpend = 1200 + Math.sin(i * 0.5) * 300;
    const baseResults = 8 + Math.floor(Math.sin(i * 0.7) * 3);
    data.push({
      date: date.toISOString().split("T")[0],
      spend: Math.round(baseSpend + (days - i) * 20),
      results: Math.max(4, baseResults + Math.floor((days - i) * 0.3)),
    });
  }
  return data;
}

export const performanceData = {
  7: generateSeries(7),
  14: generateSeries(14),
  30: generateSeries(30),
};

export const activityLog: ActivityItem[] = [
  {
    id: "act-1",
    campaignId: "camp-1",
    action: "Budget increased",
    detail: "Daily budget changed from KSh 800 to KSh 1,000",
    timestamp: "2026-03-11T14:30:00",
    actor: "AI Assistant",
  },
  {
    id: "act-2",
    campaignId: "camp-3",
    action: "Campaign paused",
    detail: "Paused due to creative fatigue automation rule",
    timestamp: "2026-03-10T09:15:00",
    actor: "Automation",
  },
  {
    id: "act-3",
    campaignId: "camp-2",
    action: "Creative updated",
    detail: "New headline applied to Water Taxi Sunset",
    timestamp: "2026-03-09T16:45:00",
    actor: "You",
  },
  {
    id: "act-4",
    campaignId: "camp-1",
    action: "Campaign created",
    detail: "Fort Jesus Experience launched with 2 ad sets",
    timestamp: "2026-02-01T10:00:00",
    actor: "AI Assistant",
  },
];

export function getActivityByCampaignId(campaignId: string): ActivityItem[] {
  return activityLog.filter((a) => a.campaignId === campaignId);
}

export const campaignComparison = [
  { name: "Fort Jesus", spend: 18500, results: 124, roas: 3.4 },
  { name: "Water Taxi", spend: 12800, results: 89, roas: 2.8 },
  { name: "Weekend Escape", spend: 7200, results: 52, roas: 2.1 },
  { name: "Boat Charter", spend: 3800, results: 22, roas: 4.2 },
];

export const creativePerformance = [
  { name: "Fort Jesus", spend: 12400, results: 98, ctr: 2.4 },
  { name: "Water Taxi", spend: 9800, results: 67, ctr: 1.9 },
  { name: "Weekend Escape", spend: 5600, results: 41, ctr: 1.6 },
  { name: "Boat Charter", spend: 3200, results: 18, ctr: 3.1 },
];

export const audiencePerformance = [
  { name: "Mombasa Travelers", spend: 15200, results: 108, cpr: 141 },
  { name: "Website Visitors", spend: 8900, results: 62, cpr: 143 },
  { name: "Instagram Engagers", spend: 11200, results: 78, cpr: 144 },
  { name: "Previous Customers", spend: 7000, results: 39, cpr: 179 },
];
