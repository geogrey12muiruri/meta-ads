"use client";

import { useState, useCallback } from "react";
import type { ChatMessage } from "@/lib/types";
import { mockAIProvider } from "@/lib/providers";
import { assistantExampleMessages } from "@/lib/mock/assistant";

export function useMockAI() {
  const [messages, setMessages] = useState<ChatMessage[]>(
    assistantExampleMessages.map((m) => ({ ...m }))
  );
  const [isThinking, setIsThinking] = useState(false);

  const sendMessage = useCallback(async (content: string) => {
    const userMessage: ChatMessage = {
      id: `msg-${Date.now()}`,
      role: "user",
      content,
      timestamp: new Date(),
    };
    setMessages((prev) => [...prev, userMessage]);
    setIsThinking(true);

    try {
      const response = await mockAIProvider.sendMessage(content);
      setMessages((prev) => [...prev, response]);
    } finally {
      setIsThinking(false);
    }
  }, []);

  const resetMessages = useCallback(() => {
    setMessages(assistantExampleMessages.map((m) => ({ ...m })));
  }, []);

  return { messages, isThinking, sendMessage, resetMessages };
}
