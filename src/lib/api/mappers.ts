import type { ChatMessage, MetaConnection, Workspace } from "@/lib/types";
import type { AssistantChatResponse, BackendMetaConnection, BackendWorkspace } from "./types";

export function mapWorkspace(raw: BackendWorkspace): Workspace {
  return {
    id: String(raw.id),
    name: raw.name,
    businessName: raw.business_name || raw.name,
    timezone: raw.timezone || "UTC",
  };
}

export function mapMetaConnection(raw: BackendMetaConnection): MetaConnection {
  return {
    connected: raw.connected,
    adAccount: raw.ad_account || "Not connected",
    facebookPage: raw.facebook_page || raw.facebook_page_id || "Not connected",
    instagramAccount: raw.instagram_account_id || "Not connected",
    pixel: raw.pixel_id || "Not connected",
    hasAdsMcpManagement: raw.has_ads_mcp_management,
    hasAdsManagement: raw.has_ads_management,
  };
}

/** Convert an assistant chat response into a renderable chat message. */
export function assistantReplyToMessage(response: AssistantChatResponse): ChatMessage {
  return {
    id: `msg-${Date.now()}`,
    role: "assistant",
    content: response.reply,
    toolTrace: response.tool_trace?.length ? response.tool_trace : undefined,
    timestamp: new Date(),
  };
}

/** Reduce the UI chat log to the history payload accepted by the backend. */
export function toHistoryPayload(messages: ChatMessage[]): { role: "user" | "assistant"; content: string }[] {
  return messages
    .filter((m) => m.content.trim().length > 0)
    .map((m) => ({ role: m.role, content: m.content }));
}
