"use client";

import { useState, Suspense, useEffect } from "react";
import { useSearchParams } from "next/navigation";
import { ScrollArea } from "@/components/ui/scroll-area";
import { Textarea } from "@/components/ui/textarea";
import { Button } from "@/components/ui/button";
import { AIMessage } from "@/components/ai/AIMessage";
import { ApprovalDialog } from "@/components/ai/ApprovalDialog";
import { AIThinkingState } from "@/components/shared/AIThinkingState";
import { useMockAI } from "@/hooks/useMockAI";
import { defaultCampaignPlan } from "@/lib/mock/assistant";
import { ArrowUp } from "lucide-react";

function AssistantContent() {
  const { messages, isThinking, sendMessage } = useMockAI();
  const [input, setInput] = useState("");
  const [approvalOpen, setApprovalOpen] = useState(false);
  const searchParams = useSearchParams();

  useEffect(() => {
    const q = searchParams.get("q");
    if (q) {
      sendMessage(q);
    }
  }, [searchParams, sendMessage]);

  const handleSubmit = () => {
    if (!input.trim() || isThinking) return;
    sendMessage(input.trim());
    setInput("");
  };

  const latestPlan = [...messages].reverse().find((m) => m.plan)?.plan ?? defaultCampaignPlan;

  return (
    <div className="mx-auto flex h-[calc(100vh-8rem)] max-w-3xl flex-col">
      <div className="mb-6 space-y-1">
        <h1 className="text-2xl font-semibold tracking-tight">AI Assistant</h1>
        <p className="text-muted-foreground">
          Ask your advertising assistant anything.
        </p>
      </div>

      <ScrollArea className="flex-1 pr-4">
        <div className="space-y-6 pb-4">
          {messages.map((message) => (
            <AIMessage
              key={message.id}
              message={message}
              onReviewPlan={() => setApprovalOpen(true)}
            />
          ))}
          {isThinking && <AIThinkingState />}
        </div>
      </ScrollArea>

      <div className="mt-4 border-t pt-4">
        <form
          onSubmit={(e) => {
            e.preventDefault();
            handleSubmit();
          }}
          className="relative"
        >
          <Textarea
            value={input}
            onChange={(e) => setInput(e.target.value)}
            placeholder="Tell your assistant what you need..."
            className="min-h-[80px] resize-none pr-12"
            onKeyDown={(e) => {
              if (e.key === "Enter" && !e.shiftKey) {
                e.preventDefault();
                handleSubmit();
              }
            }}
            aria-label="Message to AI assistant"
          />
          <Button
            type="submit"
            size="icon-sm"
            className="absolute bottom-2 right-2"
            disabled={!input.trim() || isThinking}
            aria-label="Send message"
          >
            <ArrowUp className="h-4 w-4" />
          </Button>
        </form>
      </div>

      <ApprovalDialog
        open={approvalOpen}
        onOpenChange={setApprovalOpen}
        plan={latestPlan}
      />
    </div>
  );
}

export default function AssistantPage() {
  return (
    <Suspense>
      <AssistantContent />
    </Suspense>
  );
}
