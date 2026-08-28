import type {
  Campaign,
  Creative,
  Audience,
  AutomationRule,
  DashboardMetrics,
  PerformanceDataPoint,
  Insight,
  CampaignPlan,
  ChatMessage,
} from "@/lib/types";
import { campaigns, getCampaignById } from "@/lib/mock/campaigns";
import { creatives, getCreativesByCampaignId } from "@/lib/mock/creatives";
import { audiences } from "@/lib/mock/audiences";
import { automationRules } from "@/lib/mock/automations";
import {
  dashboardMetrics,
  performanceData,
  getActivityByCampaignId,
} from "@/lib/mock/analytics";
import { getInsightsByCampaignId } from "@/lib/mock/recommendations";
import { getAdSetsByCampaignId } from "@/lib/mock/adSets";
import { defaultCampaignPlan } from "@/lib/mock/assistant";

export interface AdsProvider {
  listCampaigns(): Campaign[];
  getCampaign(id: string): Campaign | undefined;
  getAdSets(campaignId: string): ReturnType<typeof getAdSetsByCampaignId>;
  getCreatives(campaignId?: string): Creative[];
  listAudiences(): Audience[];
  listAutomationRules(): AutomationRule[];
  getDashboardMetrics(): DashboardMetrics;
  getPerformanceData(range: 7 | 14 | 30): PerformanceDataPoint[];
  getInsights(campaignId: string): Insight[];
  getActivity(campaignId: string): ReturnType<typeof getActivityByCampaignId>;
}

export const mockAdsProvider: AdsProvider = {
  listCampaigns: () => campaigns,
  getCampaign: getCampaignById,
  getAdSets: getAdSetsByCampaignId,
  getCreatives: (campaignId) =>
    campaignId ? getCreativesByCampaignId(campaignId) : creatives,
  listAudiences: () => audiences,
  listAutomationRules: () => automationRules,
  getDashboardMetrics: () => dashboardMetrics,
  getPerformanceData: (range) => performanceData[range],
  getInsights: getInsightsByCampaignId,
  getActivity: getActivityByCampaignId,
};

export interface AIProvider {
  getSuggestedPrompts(): string[];
  sendMessage(message: string): Promise<ChatMessage>;
}

export const mockAIProvider: AIProvider = {
  getSuggestedPrompts: () => [
    "Create a campaign for my Fort Jesus experience targeting tourists in Mombasa",
    "Analyze my ads",
    "Improve campaign performance",
    "Create new creatives",
  ],
  sendMessage: async (message: string) => {
    await new Promise((resolve) => setTimeout(resolve, 1200));
    const lower = message.toLowerCase();
    if (
      lower.includes("campaign") ||
      lower.includes("fort jesus") ||
      lower.includes("create")
    ) {
      return {
        id: `msg-${Date.now()}`,
        role: "assistant",
        content: "Here's the campaign setup I'd recommend.",
        plan: { ...defaultCampaignPlan },
        timestamp: new Date(),
      };
    }
    if (lower.includes("analyze") || lower.includes("performance")) {
      return {
        id: `msg-${Date.now()}`,
        role: "assistant",
        content:
          "Your top performer is Fort Jesus Experience with a 3.4x ROAS. Weekend Coastal Escape is underperforming — consider pausing and reallocating budget.",
        timestamp: new Date(),
      };
    }
    return {
      id: `msg-${Date.now()}`,
      role: "assistant",
      content:
        "I can help you create campaigns, analyze performance, optimize creatives, and set up automation rules. What would you like to do?",
      timestamp: new Date(),
    };
  },
};

export function createCampaignPlan(): CampaignPlan {
  return { ...defaultCampaignPlan };
}
