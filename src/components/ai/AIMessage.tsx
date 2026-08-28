import { CheckCircle2, Sparkles, User, Wrench, XCircle } from "lucide-react";
import { cn } from "@/lib/utils";
import type { ChatMessage } from "@/lib/types";
import { CampaignPlanCard } from "./CampaignPlan";

interface AIMessageProps {
  message: ChatMessage;
  onReviewPlan?: () => void;
  onEditPlan?: () => void;
}

export function AIMessage({ message, onReviewPlan, onEditPlan }: AIMessageProps) {
  const isUser = message.role === "user";

  return (
    <div
      className={cn("flex gap-3", isUser ? "flex-row-reverse" : "flex-row")}
      role="article"
      aria-label={isUser ? "Your message" : "Assistant message"}
    >
      <div
        className={cn(
          "flex h-8 w-8 shrink-0 items-center justify-center rounded-full",
          isUser ? "bg-muted" : "bg-primary/10"
        )}
      >
        {isUser ? (
          <User className="h-4 w-4 text-muted-foreground" aria-hidden="true" />
        ) : (
          <Sparkles className="h-4 w-4 text-primary" aria-hidden="true" />
        )}
      </div>
      <div className={cn("max-w-[85%] space-y-3", isUser && "text-right")}>
        <div
          className={cn(
            "inline-block rounded-2xl px-4 py-2.5 text-sm",
            isUser
              ? "bg-primary text-primary-foreground"
              : "bg-muted text-foreground"
          )}
        >
          {message.content}
        </div>
        {message.toolTrace && message.toolTrace.length > 0 && (
          <div className="space-y-1 rounded-lg border bg-card px-3 py-2 text-left">
            {message.toolTrace.map((item, index) => (
              <div
                key={`${item.tool}-${index}`}
                className="flex items-center gap-2 text-xs text-muted-foreground"
              >
                <Wrench className="h-3 w-3 shrink-0" aria-hidden="true" />
                <span className="font-mono">{item.tool}</span>
                {item.ok ? (
                  <CheckCircle2 className="h-3 w-3 shrink-0 text-emerald-500" aria-label="succeeded" />
                ) : (
                  <span className="flex items-center gap-1 text-destructive">
                    <XCircle className="h-3 w-3 shrink-0" aria-label="failed" />
                    {item.error}
                  </span>
                )}
              </div>
            ))}
          </div>
        )}
        {message.plan && (
          <CampaignPlanCard
            plan={message.plan}
            onReview={onReviewPlan}
            onEdit={onEditPlan}
          />
        )}
      </div>
    </div>
  );
}
