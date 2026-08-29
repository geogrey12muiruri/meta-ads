import { afterEach, beforeEach, describe, expect, it, vi } from "vitest";
import { resetWorkspaceIdCache } from "@/lib/api/workspace";
import { fetchCampaigns, fetchCampaign, fetchCreatives, fetchDashboard, fetchPublishTargets, fetchWorkspaceSettings, publishCreativeToAdSet, updateCampaignStatus, beginMetaOAuth, connectMetaFromEnv, fetchAudienceSuggestion, toCampaignComparison, withMockFallback } from "./live";

function jsonResponse(body: unknown, status = 200) {
  return new Response(JSON.stringify(body), { status });
}

beforeEach(() => {
  resetWorkspaceIdCache();
  vi.stubEnv("NEXT_PUBLIC_WORKSPACE_ID", "1");
});

afterEach(() => {
  vi.unstubAllGlobals();
  vi.unstubAllEnvs();
});

describe("withMockFallback", () => {
  it("marks backend data as live", async () => {
    const result = await withMockFallback(
      () => Promise.resolve("backend"),
      () => "mock"
    );
    expect(result).toEqual({ data: "backend", live: true });
  });

  it("returns the fallback when the fetcher fails", async () => {
    const result = await withMockFallback(
      () => Promise.reject(new TypeError("fetch failed")),
      () => "mock"
    );
    expect(result).toEqual({ data: "mock", live: false });
  });
});

describe("fetchCampaigns", () => {
  it("returns live campaigns from the backend", async () => {
    const campaign = { id: "c1", name: "Fort Jesus Experience" };
    vi.stubGlobal("fetch", vi.fn().mockResolvedValue(jsonResponse({ results: [campaign] })));

    const result = await fetchCampaigns();
    expect(result.live).toBe(true);
    expect(result.data).toEqual([campaign]);
  });

  it("falls back to demo campaigns when the backend errors", async () => {
    vi.stubGlobal(
      "fetch",
      vi.fn().mockResolvedValue(jsonResponse({ detail: "Meta account is not connected" }, 400))
    );

    const result = await fetchCampaigns();
    expect(result.live).toBe(false);
    expect(result.data.length).toBeGreaterThan(0);
  });
});

describe("fetchCreatives", () => {
  it("returns live creatives from the backend", async () => {
    const creative = { id: "c1", name: "Curtains WhatsApp Creative" };
    vi.stubGlobal("fetch", vi.fn().mockResolvedValue(jsonResponse({ results: [creative] })));

    const result = await fetchCreatives();
    expect(result.live).toBe(true);
    expect(result.data).toEqual([creative]);
  });

  it("falls back to the demo catalog when the backend errors", async () => {
    vi.stubGlobal("fetch", vi.fn().mockResolvedValue(jsonResponse({ detail: "nope" }, 403)));

    const result = await fetchCreatives();
    expect(result.live).toBe(false);
    expect(result.data.length).toBeGreaterThan(0);
  });
});

describe("fetchPublishTargets", () => {
  it("returns an empty list rather than fake ad sets when offline", async () => {
    vi.stubGlobal("fetch", vi.fn().mockRejectedValue(new TypeError("fetch failed")));

    const result = await fetchPublishTargets();
    expect(result.live).toBe(false);
    expect(result.data).toEqual([]);
  });
});

describe("publishCreativeToAdSet", () => {
  it("posts the creative and ad set to the publish endpoint", async () => {
    const fetchMock = vi
      .fn()
      .mockResolvedValue(jsonResponse({ id: "ad_1", status: "paused" }, 201));
    vi.stubGlobal("fetch", fetchMock);

    const ad = await publishCreativeToAdSet({
      creative_id: "c1",
      ad_set_id: "a1",
      activate: true,
    });

    expect(ad.id).toBe("ad_1");
    const [url, init] = fetchMock.mock.calls.at(-1)!;
    expect(String(url)).toContain("/api/creatives/workspaces/1/publish/");
    expect(init.method).toBe("POST");
    expect(JSON.parse(init.body)).toEqual({
      creative_id: "c1",
      ad_set_id: "a1",
      activate: true,
    });
  });

  it("propagates backend errors so the panel can show them", async () => {
    vi.stubGlobal(
      "fetch",
      vi.fn().mockResolvedValue(jsonResponse({ detail: "Creative is not compatible" }, 502))
    );

    await expect(
      publishCreativeToAdSet({ creative_id: "c1", ad_set_id: "a1" })
    ).rejects.toThrow(/not compatible/);
  });
});

describe("toCampaignComparison", () => {
  it("projects name and results for the analytics chart", () => {
    expect(
      toCampaignComparison([
        { name: "Fort Jesus", results: 12 },
        { name: "Water Taxi", results: 4 },
      ])
    ).toEqual([
      { name: "Fort Jesus", results: 12 },
      { name: "Water Taxi", results: 4 },
    ]);
  });
});

describe("fetchCampaign", () => {
  it("returns a live campaign from the backend", async () => {
    const campaign = { id: "c1", name: "Fort Jesus Experience", status: "paused" };
    vi.stubGlobal("fetch", vi.fn().mockResolvedValue(jsonResponse(campaign)));

    const result = await fetchCampaign("c1");
    expect(result).toEqual({ data: campaign, live: true });
  });

  it("keeps a live 404 as a miss so the page can 404", async () => {
    vi.stubGlobal("fetch", vi.fn().mockResolvedValue(jsonResponse({ detail: "Campaign not found" }, 404)));

    const result = await fetchCampaign("missing");
    expect(result).toEqual({ data: null, live: true });
  });

  it("falls back to the demo catalog when the backend is down", async () => {
    vi.stubGlobal("fetch", vi.fn().mockRejectedValue(new TypeError("fetch failed")));

    const result = await fetchCampaign("camp-1");
    expect(result.live).toBe(false);
    expect(result.data?.id).toBe("camp-1");
  });
});

describe("updateCampaignStatus", () => {
  it("posts pause through the workspace campaigns API", async () => {
    const mock = vi.fn().mockResolvedValue(jsonResponse({ id: "c1", status: "paused" }));
    vi.stubGlobal("fetch", mock);

    await expect(updateCampaignStatus("c1", "pause")).resolves.toEqual({ id: "c1", status: "paused" });
    expect(String(mock.mock.calls[0][0])).toContain("/api/campaigns/workspaces/1/c1/pause/");
  });
});

describe("fetchDashboard", () => {
  it("combines metrics and performance series", async () => {
    const metrics = { spend: 100, results: 10, costPerResult: 10, roas: 3 };
    const point = { date: "2026-08-28", spend: 50, results: 5 };
    vi.stubGlobal(
      "fetch",
      vi.fn().mockImplementation((url: string) => {
        if (url.includes("/dashboard/")) return Promise.resolve(jsonResponse(metrics));
        return Promise.resolve(jsonResponse({ results: [point], range: 7 }));
      })
    );

    const result = await fetchDashboard(7);
    expect(result.live).toBe(true);
    expect(result.data.metrics).toEqual(metrics);
    expect(result.data.performance).toEqual([point]);
  });
});

describe("fetchWorkspaceSettings", () => {
  it("maps the workspace and meta connection", async () => {
    vi.stubGlobal(
      "fetch",
      vi.fn().mockImplementation((url: string) => {
        if (url.endsWith("/api/auth/workspaces/")) {
          return Promise.resolve(
            jsonResponse([{ id: 1, name: "Coastal", business_name: "Coastal KE", timezone: "Africa/Nairobi" }])
          );
        }
        return Promise.resolve(
          jsonResponse({
            connected: true,
            ad_account: "act_123",
            ad_account_id: "123",
            facebook_page: "Coastal Page",
            facebook_page_id: "111",
            instagram_account_id: "222",
            pixel_id: "333",
            scopes: [],
            has_ads_mcp_management: true,
            has_ads_management: true,
          })
        );
      })
    );

    const result = await fetchWorkspaceSettings();
    expect(result.live).toBe(true);
    expect(result.data.workspace.businessName).toBe("Coastal KE");
    expect(result.data.connection).toMatchObject({
      connected: true,
      adAccount: "act_123",
      hasAdsMcpManagement: true,
    });
  });
});

describe("beginMetaOAuth", () => {
  it("returns the authorize URL from the backend", async () => {
    vi.stubGlobal(
      "fetch",
      vi.fn().mockResolvedValue(
        jsonResponse({
          authorize_url: "https://facebook.com/dialog/oauth?scope=ads_mcp_management",
          scopes: ["ads_mcp_management"],
          requires_ads_mcp_management: true,
          redirect_uri: "http://localhost/callback",
          public_base_url: "http://localhost:8000",
        })
      )
    );

    await expect(beginMetaOAuth()).resolves.toContain("ads_mcp_management");
  });
});

describe("connectMetaFromEnv", () => {
  it("posts to sync-from-env", async () => {
    const mock = vi.fn().mockResolvedValue(jsonResponse({ connected: true, has_ads_mcp_management: true }));
    vi.stubGlobal("fetch", mock);

    await expect(connectMetaFromEnv()).resolves.toEqual({
      connected: true,
      has_ads_mcp_management: true,
    });
    expect(String(mock.mock.calls[0][0])).toContain("/meta/sync-from-env/");
    expect(mock.mock.calls[0][1].method).toBe("POST");
  });
});

describe("fetchAudienceSuggestion", () => {
  it("returns live targeting with Graph interest IDs", async () => {
    const payload = {
      ok: true,
      summary: "Kenya tourists 25-55",
      interests: [{ id: "6003139266461", name: "Tourism" }],
      targeting: { geo_locations: { countries: ["KE"] }, flexible_spec: [] },
    };
    vi.stubGlobal("fetch", vi.fn().mockResolvedValue(jsonResponse(payload)));

    const result = await fetchAudienceSuggestion("Safari lodge Kenya");
    expect(result.live).toBe(true);
    expect(result.data.interests?.[0].id).toBe("6003139266461");
  });

  it("falls back to the demo audience when the backend is down", async () => {
    vi.stubGlobal("fetch", vi.fn().mockRejectedValue(new TypeError("fetch failed")));
    const result = await fetchAudienceSuggestion("anything");
    expect(result.live).toBe(false);
    expect(result.data.ok).toBe(true);
    expect(result.data.interests?.length).toBeGreaterThan(0);
  });
});
