import type { Campaign } from "@/lib/types";
import { apiFetch } from "./http";
import type {
  AssistantChatResponse,
  AssistantHistoryItem,
  AudienceSuggestResponse,
  BackendMetaConnection,
  BackendWorkspace,
  CampaignListResponse,
  CampaignStatusUpdate,
  DashboardMetricsResponse,
  InterestSearchResponse,
  MetaOAuthStartResponse,
  PerformanceSeriesResponse,
} from "./types";

export function listWorkspaces(): Promise<BackendWorkspace[]> {
  return apiFetch("/api/auth/workspaces/");
}

export function getMetaConnection(workspaceId: number): Promise<BackendMetaConnection> {
  return apiFetch(`/api/auth/workspaces/${workspaceId}/meta/`);
}

export function startMetaOAuth(workspaceId: number): Promise<MetaOAuthStartResponse> {
  return apiFetch(`/api/auth/workspaces/${workspaceId}/meta/oauth/start/`);
}

export function syncMetaFromEnv(
  workspaceId: number
): Promise<{ connected: boolean; has_ads_mcp_management: boolean }> {
  return apiFetch(`/api/auth/workspaces/${workspaceId}/meta/sync-from-env/`, { method: "POST" });
}

export async function listCampaigns(workspaceId: number): Promise<Campaign[]> {
  const data = await apiFetch<CampaignListResponse>(`/api/campaigns/workspaces/${workspaceId}/`);
  return data.results;
}

export function getCampaign(workspaceId: number, campaignId: string): Promise<Campaign> {
  return apiFetch(`/api/campaigns/workspaces/${workspaceId}/${campaignId}/`);
}

export function pauseCampaign(workspaceId: number, campaignId: string): Promise<CampaignStatusUpdate> {
  return apiFetch(`/api/campaigns/workspaces/${workspaceId}/${campaignId}/pause/`, { method: "POST" });
}

export function activateCampaign(workspaceId: number, campaignId: string): Promise<CampaignStatusUpdate> {
  return apiFetch(`/api/campaigns/workspaces/${workspaceId}/${campaignId}/activate/`, { method: "POST" });
}

export function getDashboardMetrics(workspaceId: number, range: number): Promise<DashboardMetricsResponse> {
  return apiFetch(`/api/insights/workspaces/${workspaceId}/dashboard/?range=${range}`);
}

export function getPerformanceSeries(workspaceId: number, range: number): Promise<PerformanceSeriesResponse> {
  return apiFetch(`/api/insights/workspaces/${workspaceId}/performance/?range=${range}`);
}

/** User prompt → backend OpenAI agent → Meta Ads MCP tools → reply + tool trace. */
export function sendAssistantChat(
  workspaceId: number,
  message: string,
  history: AssistantHistoryItem[] = []
): Promise<AssistantChatResponse> {
  return apiFetch(`/api/assistant/workspaces/${workspaceId}/chat/`, {
    method: "POST",
    body: JSON.stringify({ message, history }),
  });
}

/** Brief → OpenAI demographics + Graph-resolved Meta interest IDs. */
export function suggestAudience(
  workspaceId: number,
  brief: string
): Promise<AudienceSuggestResponse> {
  return apiFetch(`/api/assistant/workspaces/${workspaceId}/audience/suggest/`, {
    method: "POST",
    body: JSON.stringify({ brief }),
  });
}

export function searchInterests(
  workspaceId: number,
  query: string
): Promise<InterestSearchResponse> {
  return apiFetch(
    `/api/assistant/workspaces/${workspaceId}/interests/?q=${encodeURIComponent(query)}`
  );
}
