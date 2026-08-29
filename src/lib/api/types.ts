import type {
  Campaign,
  CampaignStatus,
  Creative,
  PerformanceDataPoint,
  DashboardMetrics,
  ToolTraceItem,
} from "@/lib/types";

/** Workspace as serialized by the Django backend (snake_case). */
export interface BackendWorkspace {
  id: number;
  name: string;
  business_name: string;
  timezone: string;
}

/** Meta connection as serialized by the Django backend. */
export interface BackendMetaConnection {
  connected: boolean;
  ad_account: string;
  ad_account_id: string;
  facebook_page: string;
  facebook_page_id: string;
  instagram_account_id: string;
  pixel_id: string;
  scopes: string[];
  has_ads_mcp_management: boolean;
  has_ads_management: boolean;
}

/** Result of POST /api/assistant/workspaces/{id}/audience/suggest/. */
export interface AudienceSuggestResponse {
  ok: boolean;
  summary?: string;
  notes?: string[];
  interest_keywords?: string[];
  interests?: { id: string; name: string }[];
  targeting?: Record<string, unknown> | null;
  error?: string;
}

/** Result of GET /api/assistant/workspaces/{id}/interests/?q=. */
export interface InterestSearchResponse {
  results: { id: string; name: string }[];
}

/** Result of GET /api/auth/workspaces/{id}/meta/oauth/start/. */
export interface MetaOAuthStartResponse {
  authorize_url: string;
  scopes: string[];
  requires_ads_mcp_management: boolean;
  redirect_uri: string;
  public_base_url: string;
}

/** Result of POST /api/assistant/workspaces/{id}/chat/. */
export interface AssistantChatResponse {
  reply: string;
  tool_trace: ToolTraceItem[];
  model: string;
}

/** Chat turn accepted by the assistant endpoint's `history` field. */
export interface AssistantHistoryItem {
  role: "user" | "assistant";
  content: string;
}

export interface CampaignListResponse {
  results: Campaign[];
}

export interface CreativeListResponse {
  results: Creative[];
}

/** An ad set a creative can be published into. */
export interface PublishTarget {
  id: string;
  name: string;
  status: CampaignStatus;
  optimizationGoal: string;
  destinationType: string;
  campaignId: string;
  campaignName: string;
  campaignObjective: string;
}

export interface PublishTargetListResponse {
  results: PublishTarget[];
}

export interface PublishCreativeRequest {
  creative_id: string;
  ad_set_id: string;
  ad_name?: string;
  activate?: boolean;
}

/** Result of POST /api/creatives/workspaces/{id}/publish/. */
export interface PublishedAd {
  id: string;
  name: string;
  status: CampaignStatus;
  creativeId: string;
  adSetId: string;
  activated: boolean;
}

/** Result of POST pause/activate — MCP updates status only. */
export interface CampaignStatusUpdate {
  id: string;
  status: CampaignStatus;
}

export interface PerformanceSeriesResponse {
  results: PerformanceDataPoint[];
  range: number;
}

export type DashboardMetricsResponse = DashboardMetrics;
