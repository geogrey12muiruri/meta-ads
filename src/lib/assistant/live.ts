import { sendAssistantChat } from "@/lib/api/client";
import { apiBaseUrl } from "@/lib/api/config";
import { ApiError } from "@/lib/api/http";
import { assistantReplyToMessage, toHistoryPayload } from "@/lib/api/mappers";
import { getWorkspaceId } from "@/lib/api/workspace";
import type { ChatMessage } from "@/lib/types";

export const OFFLINE_NOTE =
  "(could not reach the backend — check NEXT_PUBLIC_API_BASE_URL and that the API is running)";

function isProductionBrowser(): boolean {
  return (
    typeof window !== "undefined" &&
    !window.location.hostname.match(/^(localhost|127\.0\.0\.1)$/)
  );
}

/**
 * Send the user prompt through the backend agent:
 * prompt → Django → OpenAI tool loop → Meta Marketing API → reply + tool trace.
 *
 * Surfaces backend rejections (Meta not connected, missing scope, Graph errors)
 * as the assistant reply. Only falls back to demo data in local development.
 */
export async function getAssistantReply(
  message: string,
  priorMessages: ChatMessage[]
): Promise<ChatMessage> {
  try {
    const workspaceId = await getWorkspaceId();
    const response = await sendAssistantChat(
      workspaceId,
      message,
      toHistoryPayload(priorMessages)
    );
    return assistantReplyToMessage(response);
  } catch (error) {
    if (error instanceof ApiError) {
      return {
        id: `msg-${Date.now()}`,
        role: "assistant",
        content: error.message,
        timestamp: new Date(),
      };
    }

    if (isProductionBrowser()) {
      return {
        id: `msg-${Date.now()}`,
        role: "assistant",
        content: `Could not reach the Ad Assistant API at ${apiBaseUrl()}. ${OFFLINE_NOTE}`,
        timestamp: new Date(),
      };
    }

    const { mockAIProvider } = await import("@/lib/providers");
    const mock = await mockAIProvider.sendMessage(message);
    return { ...mock, content: `${mock.content} ${OFFLINE_NOTE}` };
  }
}
