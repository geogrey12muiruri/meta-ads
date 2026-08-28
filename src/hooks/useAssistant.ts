"use client";

import { useCallback, useRef, useState } from "react";
import { getAssistantReply } from "@/lib/assistant/live";
import type { ChatMessage } from "@/lib/types";

export function useAssistant() {
  const [messages, setMessages] = useState<ChatMessage[]>([]);
  const messagesRef = useRef<ChatMessage[]>(messages);
  const [isThinking, setIsThinking] = useState(false);

  const update = useCallback((next: ChatMessage[]) => {
    messagesRef.current = next;
    setMessages(next);
  }, []);

  const sendMessage = useCallback(
    async (content: string) => {
      const history = messagesRef.current;
      const userMessage: ChatMessage = {
        id: `msg-${Date.now()}`,
        role: "user",
        content,
        timestamp: new Date(),
      };
      update([...history, userMessage]);
      setIsThinking(true);

      try {
        const reply = await getAssistantReply(content, history);
        update([...messagesRef.current, reply]);
      } finally {
        setIsThinking(false);
      }
    },
    [update]
  );

  const resetMessages = useCallback(() => update([]), [update]);

  return { messages, isThinking, sendMessage, resetMessages };
}
