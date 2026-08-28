import { afterEach, beforeEach, describe, expect, it, vi } from "vitest";
import { getWorkspaceId, resetWorkspaceIdCache } from "./workspace";

function jsonResponse(body: unknown, status = 200) {
  return new Response(JSON.stringify(body), { status });
}

beforeEach(() => {
  resetWorkspaceIdCache();
});

afterEach(() => {
  vi.unstubAllGlobals();
  vi.unstubAllEnvs();
});

describe("getWorkspaceId", () => {
  it("prefers NEXT_PUBLIC_WORKSPACE_ID when set", async () => {
    vi.stubEnv("NEXT_PUBLIC_WORKSPACE_ID", "7");
    const mock = vi.fn();
    vi.stubGlobal("fetch", mock);

    await expect(getWorkspaceId()).resolves.toBe(7);
    expect(mock).not.toHaveBeenCalled();
  });

  it("uses the first workspace from the backend", async () => {
    vi.stubGlobal(
      "fetch",
      vi.fn().mockResolvedValue(
        jsonResponse([
          { id: 4, name: "A", business_name: "", timezone: "UTC" },
          { id: 9, name: "B", business_name: "", timezone: "UTC" },
        ])
      )
    );

    await expect(getWorkspaceId()).resolves.toBe(4);
  });

  it("creates a default workspace when none exist", async () => {
    const mock = vi
      .fn()
      .mockResolvedValueOnce(jsonResponse([]))
      .mockResolvedValueOnce(
        jsonResponse({ id: 11, name: "Default Workspace", business_name: "", timezone: "UTC" }, 201)
      );
    vi.stubGlobal("fetch", mock);

    await expect(getWorkspaceId()).resolves.toBe(11);
    const [, createInit] = mock.mock.calls[1];
    expect(createInit.method).toBe("POST");
    expect(JSON.parse(createInit.body)).toEqual({ name: "Default Workspace" });
  });

  it("caches the resolved id across calls", async () => {
    const mock = vi
      .fn()
      .mockResolvedValue(jsonResponse([{ id: 5, name: "A", business_name: "", timezone: "UTC" }]));
    vi.stubGlobal("fetch", mock);

    await getWorkspaceId();
    await getWorkspaceId();
    expect(mock).toHaveBeenCalledTimes(1);
  });
});
