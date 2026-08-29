export type CampaignStatus = "active" | "paused" | "draft" | "completed";
export type CampaignObjective =
  | "lead_generation"
  | "conversions"
  | "traffic"
  | "awareness";
export type TrendDirection = "up" | "down" | "flat";
export type CreativeStatus = "active" | "paused" | "draft";
export type AudienceStatus = "active" | "draft";
export type AudienceType = "custom" | "lookalike" | "retargeting" | "interest";

export interface Campaign {
  id: string;
  name: string;
  status: CampaignStatus;
  objective: CampaignObjective;
  spend: number;
  results: number;
  costPerResult: number;
  roas: number;
  trend: TrendDirection;
  trendPercent: number;
  dailyBudget: number;
  startDate: string;
  endDate?: string;
}

export interface AdSet {
  id: string;
  campaignId: string;
  name: string;
  status: CampaignStatus;
  audience: string;
  spend: number;
  results: number;
  budget: number;
}

export interface Ad {
  id: string;
  campaignId: string;
  adSetId: string;
  name: string;
  status: CampaignStatus;
  creativeId: string;
  spend: number;
  results: number;
}

export interface Creative {
  id: string;
  name: string;
  headline: string;
  primaryText: string;
  cta: string;
  status: CreativeStatus;
  imageUrl: string;
  spend: number;
  results: number;
  ctr: number;
  campaignIds: string[];
  /** Present on creatives loaded from Meta; absent in the demo catalog. */
  thumbnailUrl?: string;
  pageId?: string;
  objectType?: string;
}

export interface Audience {
  id: string;
  name: string;
  type: AudienceType;
  estimatedSize: number;
  source: string;
  status: AudienceStatus;
  description: string;
}

export interface Insight {
  id: string;
  campaignId: string;
  title: string;
  description: string;
  impact: "high" | "medium" | "low";
  type: "optimization" | "warning" | "opportunity";
}

export interface Recommendation {
  id: string;
  title: string;
  description: string;
  action: string;
}

export interface AutomationRule {
  id: string;
  name: string;
  condition: string;
  action: string;
  status: "active" | "paused";
  lastTriggered?: string;
}

export interface CampaignPlan {
  campaignName: string;
  objective: string;
  audience: string;
  budget: string;
  placements: string;
  creative: string;
  cta: string;
  destination: string;
}

/** One backend tool invocation (Meta Ads MCP / interest search) made while answering. */
export interface ToolTraceItem {
  tool: string;
  arguments?: Record<string, unknown>;
  ok: boolean;
  error?: string;
}

export interface ChatMessage {
  id: string;
  role: "user" | "assistant";
  content: string;
  plan?: CampaignPlan;
  toolTrace?: ToolTraceItem[];
  timestamp: Date;
}

export interface Workspace {
  id: string;
  name: string;
  businessName: string;
  timezone: string;
}

export interface MetaConnection {
  connected: boolean;
  adAccount: string;
  facebookPage: string;
  instagramAccount: string;
  pixel: string;
  hasAdsMcpManagement: boolean;
  hasAdsManagement: boolean;
}

export interface ActivityItem {
  id: string;
  campaignId: string;
  action: string;
  detail: string;
  timestamp: string;
  actor: string;
}

export interface PerformanceDataPoint {
  date: string;
  spend: number;
  results: number;
}

export interface DashboardMetrics {
  spend: number;
  results: number;
  costPerResult: number;
  roas: number;
}
