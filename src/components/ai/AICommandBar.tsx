"use client";

import { useState } from "react";
import { useRouter } from "next/navigation";
import { Sparkles, ArrowRight } from "lucide-react";
import { Button } from "@/components/ui/button";
import { Input } from "@/components/ui/input";
import { cn } from "@/lib/utils";

interface AICommandBarProps {
  prompts?: string[];
  onSubmit?: (message: string) => void;
  navigateToAssistant?: boolean;
  placeholder?: string;
  className?: string;
}

export function AICommandBar({
  prompts = [],
  onSubmit,
  navigateToAssistant = true,
  placeholder = "What would you like to do?",
  className,
}: AICommandBarProps) {
  const [input, setInput] = useState("");
  const router = useRouter();

  const handleSubmit = (message: string) => {
    if (!message.trim()) return;
    if (onSubmit) {
      onSubmit(message.trim());
    } else if (navigateToAssistant) {
      router.push(`/assistant?q=${encodeURIComponent(message.trim())}`);
    }
    setInput("");
  };

  return (
    <div className={cn("space-y-3", className)}>
      <form
        onSubmit={(e) => {
          e.preventDefault();
          handleSubmit(input);
        }}
        className="relative"
      >
        <div className="flex items-center gap-2 rounded-xl border bg-card p-1.5 shadow-sm">
          <div className="flex h-9 w-9 shrink-0 items-center justify-center rounded-lg bg-primary/10">
            <Sparkles className="h-4 w-4 text-primary" aria-hidden="true" />
          </div>
          <Input
            value={input}
            onChange={(e) => setInput(e.target.value)}
            placeholder={placeholder}
            className="border-0 bg-transparent shadow-none focus-visible:ring-0"
            aria-label="AI command input"
          />
          <Button type="submit" size="icon" disabled={!input.trim()} aria-label="Submit command">
            <ArrowRight className="h-4 w-4" />
          </Button>
        </div>
      </form>
      {prompts.length > 0 && (
        <div className="flex flex-wrap gap-2">
          {prompts.map((prompt) => (
            <button
              key={prompt}
              type="button"
              onClick={() => handleSubmit(prompt)}
              className="rounded-full border bg-muted/50 px-3 py-1 text-xs text-muted-foreground transition-colors hover:bg-muted hover:text-foreground"
            >
              {prompt}
            </button>
          ))}
        </div>
      )}
    </div>
  );
}
