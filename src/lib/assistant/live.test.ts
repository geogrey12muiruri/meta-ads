import { afterEach, beforeEach, describe, expect, it, vi } from "vitest";
import { resetWorkspaceIdCache } from "@/lib/api/workspace";
import type { ChatMessage } from "@/lib/types";
import { getAssistantReply, OFFLINE_NOTE } from "./live";

const priorMessages: ChatMessage[] = [
  { id: "1", role: "user", content: "Hello", timestamp: new Date() },
  { id: "2", role: "assistant", content: "Hi! How can I help?", timestamp: new Date() },
];

beforeEach(() => {
  resetWorkspaceIdCache();
  vi.stubEnv("NEXT_PUBLIC_WORKSPACE_ID", "1");
});

afterEach(() => {
  vi.unstubAllGlobals();
  vi.unstubAllEnvs();
});

describe("getAssistantReply", () => {
  it("returns the backend reply with tool trace, sending prior history", async () => {
    const mock = vi.fn().mockResolvedValue(
      new Response(
        JSON.stringify({
          reply: "Campaign created (paused).",
          tool_trace: [{ tool: "create_campaign", ok: true }],
          model: "gpt-4o-mini",
        }),
        { status: 200 }
      )
    );
    vi.stubGlobal("fetch", mock);

    const reply = await getAssistantReply("Create a campaign", priorMessages);

    expect(reply.role).toBe("assistant");
    expect(reply.content).toBe("Campaign created (paused).");
    expect(reply.toolTrace).toEqual([{ tool: "create_campaign", ok: true }]);

    const [url, init] = mock.mock.calls[0];
    expect(url).toContain("/api/assistant/workspaces/1/chat/");
    expect(JSON.parse(init.body)).toEqual({
      message: "Create a campaign",
      history: [
        { role: "user", content: "Hello" },
        { role: "assistant", content: "Hi! How can I help?" },
      ],
    });
  });

  it("surfaces backend rejections as the assistant reply", async () => {
    vi.stubGlobal(
      "fetch",
      vi.fn().mockResolvedValue(
        new Response(
          JSON.stringify({ detail: "Connect a Meta account before using the assistant" }),
          { status: 400 }
        )
      )
    );

    const reply = await getAssistantReply("Create a campaign", []);
    expect(reply.role).toBe("assistant");
    expect(reply.content).toBe("Connect a Meta account before using the assistant");
    expect(reply.toolTrace).toBeUndefined();
  });

  it("falls back to the offline mock when the backend is unreachable", async () => {
    vi.stubGlobal("fetch", vi.fn().mockRejectedValue(new TypeError("fetch failed")));

    const reply = await getAssistantReply("Analyze my ads", []);
    expect(reply.role).toBe("assistant");
    expect(reply.content).toContain(OFFLINE_NOTE);
  });
});
