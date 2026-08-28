import { apiFetch } from "./http";
import type { BackendWorkspace } from "./types";

let cachedWorkspaceId: number | null = null;

/**
 * Resolve the workspace to operate on: NEXT_PUBLIC_WORKSPACE_ID when set,
 * otherwise the first workspace on the backend, creating one if none exist.
 */
export async function getWorkspaceId(): Promise<number> {
  if (cachedWorkspaceId !== null) return cachedWorkspaceId;

  const fromEnv = Number(process.env.NEXT_PUBLIC_WORKSPACE_ID);
  if (Number.isInteger(fromEnv) && fromEnv > 0) {
    cachedWorkspaceId = fromEnv;
    return cachedWorkspaceId;
  }

  const workspaces = await apiFetch<BackendWorkspace[]>("/api/auth/workspaces/");
  if (workspaces.length > 0) {
    cachedWorkspaceId = workspaces[0].id;
    return cachedWorkspaceId;
  }

  const created = await apiFetch<BackendWorkspace>("/api/auth/workspaces/", {
    method: "POST",
    body: JSON.stringify({ name: "Default Workspace" }),
  });
  cachedWorkspaceId = created.id;
  return cachedWorkspaceId;
}

export function resetWorkspaceIdCache(): void {
  cachedWorkspaceId = null;
}
