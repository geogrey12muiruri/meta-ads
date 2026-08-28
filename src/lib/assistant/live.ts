import { sendAssistantChat } from "@/lib/api/client";
import { ApiError } from "@/lib/api/http";
import { assistantReplyToMessage, toHistoryPayload } from "@/lib/api/mappers";
import { getWorkspaceId } from "@/lib/api/workspace";
import { mockAIProvider } from "@/lib/providers";
import type { ChatMessage } from "@/lib/types";

export const OFFLINE_NOTE =
  "(offline demo response — start the Django backend for live Meta ads)";

/**
 * Send the user prompt through the backend agent:
 * prompt → Django → OpenAI tool loop → Meta Ads MCP → reply + tool trace.
 *
 * When the backend rejects the request (Meta not connected, missing OpenAI
 * key, ...) the actionable detail is surfaced as the assistant reply. When
 * the backend is unreachable entirely, the mock provider keeps the demo
 * usable and the reply is labeled as offline.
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
    const mock = await mockAIProvider.sendMessage(message);
    return { ...mock, content: `${mock.content} ${OFFLINE_NOTE}` };
  }
}
