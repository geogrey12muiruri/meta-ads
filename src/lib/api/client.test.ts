import { afterEach, describe, expect, it, vi } from "vitest";
import { listCampaigns, pauseCampaign, sendAssistantChat } from "./client";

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
