import { describe, expect, it } from "vitest";
import type { ChatMessage } from "@/lib/types";
import {
  assistantReplyToMessage,
  mapMetaConnection,
  mapWorkspace,
  toHistoryPayload,
} from "./mappers";
import type { BackendMetaConnection, BackendWorkspace } from "./types";

const backendWorkspace: BackendWorkspace = {
  id: 3,
  name: "Coastal",
  business_name: "Coastal Adventures Kenya",
  timezone: "Africa/Nairobi",
};

const connectedMeta: BackendMetaConnection = {
  connected: true,
  ad_account: "act_123456789",
  ad_account_id: "123456789",
  facebook_page: "Coastal Adventures Kenya",
  facebook_page_id: "111",
  instagram_account_id: "222",
  pixel_id: "333",
  scopes: ["ads_mcp_management", "ads_management"],
  has_ads_mcp_management: true,
  has_ads_management: true,
};

describe("mapWorkspace", () => {
  it("converts snake_case backend fields", () => {
    expect(mapWorkspace(backendWorkspace)).toEqual({
      id: "3",
      name: "Coastal",
      businessName: "Coastal Adventures Kenya",
      timezone: "Africa/Nairobi",
    });
  });

  it("falls back to the workspace name and UTC when fields are empty", () => {
    const mapped = mapWorkspace({ ...backendWorkspace, business_name: "", timezone: "" });
    expect(mapped.businessName).toBe("Coastal");
    expect(mapped.timezone).toBe("UTC");
  });
});

describe("mapMetaConnection", () => {
  it("maps a connected account", () => {
    expect(mapMetaConnection(connectedMeta)).toEqual({
      connected: true,
      adAccount: "act_123456789",
      facebookPage: "Coastal Adventures Kenya",
      instagramAccount: "222",
      pixel: "333",
      hasAdsMcpManagement: true,
      hasAdsManagement: true,
    });
  });

  it("labels missing assets as not connected", () => {
    const mapped = mapMetaConnection({
      ...connectedMeta,
      connected: false,
      ad_account: "",
      facebook_page: "",
      facebook_page_id: "",
      instagram_account_id: "",
      pixel_id: "",
    });
    expect(mapped.connected).toBe(false);
    expect(mapped.adAccount).toBe("Not connected");
    expect(mapped.facebookPage).toBe("Not connected");
    expect(mapped.instagramAccount).toBe("Not connected");
    expect(mapped.pixel).toBe("Not connected");
  });
});

describe("assistantReplyToMessage", () => {
  it("builds an assistant chat message with the tool trace", () => {
    const message = assistantReplyToMessage({
      reply: "Created the campaign (paused).",
      tool_trace: [{ tool: "create_campaign", ok: true }],
      model: "gpt-4o-mini",
    });
    expect(message.role).toBe("assistant");
    expect(message.content).toBe("Created the campaign (paused).");
    expect(message.toolTrace).toEqual([{ tool: "create_campaign", ok: true }]);
  });

  it("omits an empty tool trace", () => {
    const message = assistantReplyToMessage({ reply: "Hi", tool_trace: [], model: "gpt-4o-mini" });
    expect(message.toolTrace).toBeUndefined();
  });
});

describe("toHistoryPayload", () => {
  it("keeps only role and content, dropping empty messages", () => {
    const messages: ChatMessage[] = [
      { id: "1", role: "user", content: "Create a campaign", timestamp: new Date() },
      { id: "2", role: "assistant", content: "  ", timestamp: new Date() },
      {
        id: "3",
        role: "assistant",
        content: "Done",
        toolTrace: [{ tool: "create_campaign", ok: true }],
        timestamp: new Date(),
      },
    ];
    expect(toHistoryPayload(messages)).toEqual([
      { role: "user", content: "Create a campaign" },
      { role: "assistant", content: "Done" },
    ]);
  });
});
