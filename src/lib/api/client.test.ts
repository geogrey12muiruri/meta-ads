import { afterEach, describe, expect, it, vi } from "vitest";
import { listCampaigns, pauseCampaign, sendAssistantChat, startMetaOAuth, suggestAudience } from "./client";

function stubFetch(body: unknown, status = 200) {
  const mock = vi.fn().mockResolvedValue(new Response(JSON.stringify(body), { status }));
  vi.stubGlobal("fetch", mock);
  return mock;
}

afterEach(() => {
  vi.unstubAllGlobals();
});

describe("listCampaigns", () => {
  it("unwraps the results envelope", async () => {
    const campaign = { id: "c1", name: "Fort Jesus Experience", status: "paused" };
    const mock = stubFetch({ results: [campaign] });

    await expect(listCampaigns(2)).resolves.toEqual([campaign]);
    expect(mock.mock.calls[0][0]).toContain("/api/campaigns/workspaces/2/");
  });
});

describe("sendAssistantChat", () => {
  it("posts the message and history to the chat endpoint", async () => {
    const mock = stubFetch({ reply: "Done", tool_trace: [], model: "gpt-4o-mini" });
    const history = [{ role: "user" as const, content: "Hi" }];

    const result = await sendAssistantChat(2, "Create a campaign", history);

    expect(result.reply).toBe("Done");
    const [url, init] = mock.mock.calls[0];
    expect(url).toContain("/api/assistant/workspaces/2/chat/");
    expect(init.method).toBe("POST");
    expect(JSON.parse(init.body)).toEqual({
      message: "Create a campaign",
      history: [{ role: "user", content: "Hi" }],
    });
  });
});

describe("pauseCampaign", () => {
  it("posts to the pause endpoint and returns the status update", async () => {
    const mock = stubFetch({ id: "c1", status: "paused" });
    await expect(pauseCampaign(2, "c1")).resolves.toEqual({ id: "c1", status: "paused" });
    const [url, init] = mock.mock.calls[0];
    expect(url).toContain("/api/campaigns/workspaces/2/c1/pause/");
    expect(init.method).toBe("POST");
  });
});

describe("startMetaOAuth", () => {
  it("loads the authorize URL for the workspace", async () => {
    const mock = stubFetch({
      authorize_url: "https://facebook.com/dialog/oauth",
      scopes: ["ads_mcp_management"],
      requires_ads_mcp_management: true,
      redirect_uri: "http://localhost/callback",
      public_base_url: "http://localhost:8000",
    });
    const result = await startMetaOAuth(2);
    expect(result.authorize_url).toContain("facebook.com");
    expect(String(mock.mock.calls[0][0])).toContain("/api/auth/workspaces/2/meta/oauth/start/");
  });
});

describe("suggestAudience", () => {
  it("posts the brief to the audience suggest endpoint", async () => {
    const mock = stubFetch({
      ok: true,
      summary: "Kenya tourists",
      interests: [{ id: "1", name: "Tourism" }],
    });
    const result = await suggestAudience(2, "Kenya safari lodge");
    expect(result.interests?.[0].id).toBe("1");
    const [url, init] = mock.mock.calls[0];
    expect(url).toContain("/api/assistant/workspaces/2/audience/suggest/");
    expect(JSON.parse(init.body)).toEqual({ brief: "Kenya safari lodge" });
  });
});
