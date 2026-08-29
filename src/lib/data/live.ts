import {
  activateCampaign,
  getCampaign,
  getDashboardMetrics,
  getMetaConnection,
  getPerformanceSeries,
  listCampaigns,
  listCreatives,
  listPublishTargets,
  listWorkspaces,
  pauseCampaign,
  publishCreative,
  startMetaOAuth,
  suggestAudience,
  syncMetaFromEnv,
} from "@/lib/api/client";
import { ApiError } from "@/lib/api/http";
import type {
  AudienceSuggestResponse,
  CampaignStatusUpdate,
  PublishCreativeRequest,
  PublishedAd,
  PublishTarget,
} from "@/lib/api/types";
import { mapMetaConnection, mapWorkspace } from "@/lib/api/mappers";
import { getWorkspaceId } from "@/lib/api/workspace";
import {
  metaConnection as mockMetaConnection,
  workspace as mockWorkspace,
} from "@/lib/mock/assistant";
import { creatives as mockCreatives } from "@/lib/mock/creatives";
import { mockAdsProvider } from "@/lib/providers";
import type {
  Campaign,
  Creative,
  DashboardMetrics,
  MetaConnection,
  PerformanceDataPoint,
  Workspace,
} from "@/lib/types";

/** `live` is false when the data came from the bundled demo mocks. */
export interface WithSource<T> {
  data: T;
  live: boolean;
}

export async function withMockFallback<T>(
  fetcher: () => Promise<T>,
  fallback: () => T
): Promise<WithSource<T>> {
  try {
    return { data: await fetcher(), live: true };
  } catch {
    return { data: fallback(), live: false };
  }
}

export function fetchCampaigns(): Promise<WithSource<Campaign[]>> {
  return withMockFallback(
    async () => listCampaigns(await getWorkspaceId()),
    () => mockAdsProvider.listCampaigns()
  );
}

/** Shape campaign list data for the analytics comparison chart. */
export function toCampaignComparison(
  campaigns: Pick<Campaign, "name" | "results">[]
): { name: string; results: number }[] {
  return campaigns.map((campaign) => ({
    name: campaign.name,
    results: campaign.results,
  }));
}

/**
 * Load one campaign. A live 404 stays a miss (so the page can 404);
 * transport/backend-down errors fall back to the demo catalog.
 */
export async function fetchCampaign(id: string): Promise<WithSource<Campaign | null>> {
  try {
    return { data: await getCampaign(await getWorkspaceId(), id), live: true };
  } catch (error) {
    if (error instanceof ApiError && error.status === 404) {
      return { data: null, live: true };
    }
    return { data: mockAdsProvider.getCampaign(id) ?? null, live: false };
  }
}

export async function updateCampaignStatus(
  campaignId: string,
  action: "pause" | "activate"
): Promise<CampaignStatusUpdate> {
  const workspaceId = await getWorkspaceId();
  return action === "pause"
    ? pauseCampaign(workspaceId, campaignId)
    : activateCampaign(workspaceId, campaignId);
}

export function fetchCreatives(): Promise<WithSource<Creative[]>> {
  return withMockFallback(
    async () => listCreatives(await getWorkspaceId()),
    () => mockCreatives
  );
}

/** Ad sets awaiting a creative. Empty rather than mocked, so publishing never targets a fake id. */
export function fetchPublishTargets(): Promise<WithSource<PublishTarget[]>> {
  return withMockFallback(
    async () => listPublishTargets(await getWorkspaceId()),
    () => []
  );
}

export async function publishCreativeToAdSet(
  body: PublishCreativeRequest
): Promise<PublishedAd> {
  return publishCreative(await getWorkspaceId(), body);
}

export interface DashboardData {
  metrics: DashboardMetrics;
  performance: PerformanceDataPoint[];
}

export function fetchDashboard(range: 7 | 14 | 30): Promise<WithSource<DashboardData>> {
  return withMockFallback(
    async () => {
      const workspaceId = await getWorkspaceId();
      const [metrics, series] = await Promise.all([
        getDashboardMetrics(workspaceId, range),
        getPerformanceSeries(workspaceId, range),
      ]);
      return { metrics, performance: series.results };
    },
    () => ({
      metrics: mockAdsProvider.getDashboardMetrics(),
      performance: mockAdsProvider.getPerformanceData(range),
    })
  );
}

export interface WorkspaceSettings {
  workspace: Workspace;
  connection: MetaConnection;
}

export function fetchWorkspaceSettings(): Promise<WithSource<WorkspaceSettings>> {
  return withMockFallback(
    async () => {
      const workspaceId = await getWorkspaceId();
      const [workspaces, connection] = await Promise.all([
        listWorkspaces(),
        getMetaConnection(workspaceId),
      ]);
      const match = workspaces.find((w) => w.id === workspaceId);
      return {
        workspace: match ? mapWorkspace(match) : mockWorkspace,
        connection: mapMetaConnection(connection),
      };
    },
    () => ({ workspace: mockWorkspace, connection: mockMetaConnection })
  );
}

export function fetchWorkspaces(): Promise<WithSource<Workspace[]>> {
  return withMockFallback(
    async () => (await listWorkspaces()).map(mapWorkspace),
    () => [mockWorkspace]
  );
}

export async function beginMetaOAuth(): Promise<string> {
  const started = await startMetaOAuth(await getWorkspaceId());
  return started.authorize_url;
}

export async function connectMetaFromEnv(): Promise<{
  connected: boolean;
  has_ads_mcp_management: boolean;
}> {
  return syncMetaFromEnv(await getWorkspaceId());
}

const OFFLINE_AUDIENCE: AudienceSuggestResponse = {
  ok: true,
  summary: "Demo audience for coastal tourism in Kenya (backend offline).",
  notes: ["Start Django with OPENAI_API_KEY and a Meta token to resolve real interest IDs."],
  interest_keywords: ["tourism", "Kenya travel"],
  interests: [{ id: "demo", name: "Coastal tourism (demo)" }],
  targeting: {
    age_min: 25,
    age_max: 55,
    geo_locations: { countries: ["KE"] },
  },
};

export function fetchAudienceSuggestion(
  brief: string
): Promise<WithSource<AudienceSuggestResponse>> {
  return withMockFallback(
    async () => suggestAudience(await getWorkspaceId(), brief),
    () => OFFLINE_AUDIENCE
  );
}
