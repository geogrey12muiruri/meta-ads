"use client";

import { useState, Suspense, useEffect } from "react";
import { useSearchParams } from "next/navigation";
import { ScrollArea } from "@/components/ui/scroll-area";
import { Textarea } from "@/components/ui/textarea";
import { Button } from "@/components/ui/button";
import { AIMessage } from "@/components/ai/AIMessage";
import { ApprovalDialog } from "@/components/ai/ApprovalDialog";
import { AIThinkingState } from "@/components/shared/AIThinkingState";
import { useAssistant } from "@/hooks/useAssistant";
import { defaultCampaignPlan, suggestedPrompts } from "@/lib/mock/assistant";
import { campaignTemplates } from "@/lib/templates/campaigns";
import { ArrowUp, Sparkles } from "lucide-react";

function AssistantContent() {
  const { messages, isThinking, sendMessage } = useAssistant();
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
          {messages.length === 0 && !isThinking && (
            <div className="space-y-6">
              <div className="space-y-3 rounded-xl border border-dashed p-6">
                <p className="text-sm text-muted-foreground">
                  Try one of these to get started:
                </p>
                <div className="flex flex-wrap gap-2">
                  {suggestedPrompts.map((prompt) => (
                    <Button
                      key={prompt}
                      variant="outline"
                      size="sm"
                      onClick={() => sendMessage(prompt)}
                    >
                      <Sparkles className="mr-1.5 h-3.5 w-3.5" />
                      {prompt}
                    </Button>
                  ))}
                </div>
              </div>

              <section className="space-y-3">
                <div className="space-y-1">
                  <h2 className="text-sm font-semibold">Campaign templates</h2>
                  <p className="text-sm text-muted-foreground">
                    Each template is a complete brief — objective, budget, audience,
                    destination, and placement. Pick one and edit the details.
                  </p>
                </div>
                <div className="grid gap-3 sm:grid-cols-2">
                  {campaignTemplates.map((template) => (
                    <button
                      key={template.id}
                      type="button"
                      onClick={() => sendMessage(template.prompt)}
                      className="rounded-xl border p-4 text-left transition-colors hover:border-primary hover:bg-accent/40 focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-ring"
                    >
                      <p className="text-sm font-medium">{template.title}</p>
                      <p className="mt-1 text-xs text-muted-foreground">
                        {template.description}
                      </p>
                      <p className="mt-2 text-[11px] font-medium uppercase tracking-wide text-muted-foreground">
                        {template.meta}
                      </p>
                    </button>
                  ))}
                </div>
              </section>
            </div>
          )}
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
