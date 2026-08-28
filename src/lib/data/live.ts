import {
  getDashboardMetrics,
  getMetaConnection,
  getPerformanceSeries,
  listCampaigns,
  listWorkspaces,
} from "@/lib/api/client";
import { mapMetaConnection, mapWorkspace } from "@/lib/api/mappers";
import { getWorkspaceId } from "@/lib/api/workspace";
import {
  metaConnection as mockMetaConnection,
  workspace as mockWorkspace,
} from "@/lib/mock/assistant";
import { mockAdsProvider } from "@/lib/providers";
import type {
  Campaign,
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
