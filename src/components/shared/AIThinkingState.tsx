import { Sparkles } from "lucide-react";
import { Skeleton } from "@/components/ui/skeleton";

export function AIThinkingState() {
  return (
    <div className="flex gap-3" aria-live="polite" aria-label="Assistant is thinking">
      <div className="flex h-8 w-8 shrink-0 items-center justify-center rounded-full bg-primary/10">
        <Sparkles className="h-4 w-4 animate-pulse text-primary" aria-hidden="true" />
      </div>
      <div className="space-y-2">
        <Skeleton className="h-4 w-48" />
        <Skeleton className="h-4 w-32" />
      </div>
    </div>
  );
}
