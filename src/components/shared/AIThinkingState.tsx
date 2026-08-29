import { Sparkles } from "lucide-react";

export function AIThinkingState() {
  return (
    <div className="flex gap-3" aria-live="polite" aria-label="Assistant is thinking">
      <div className="flex h-8 w-8 shrink-0 items-center justify-center rounded-full bg-primary/10">
        <Sparkles className="h-4 w-4 animate-pulse text-primary" aria-hidden="true" />
      </div>
      <div className="flex flex-col justify-center gap-1">
        <p className="text-sm font-medium text-foreground">Thinking…</p>
        <p className="text-xs text-muted-foreground animate-pulse">
          Planning audience, budget, and Meta API calls
        </p>
      </div>
    </div>
  );
}
