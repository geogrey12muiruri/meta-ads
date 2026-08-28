"use client";

import { useState } from "react";
import { Sparkles } from "lucide-react";
import { AudienceCard } from "@/components/audiences/AudienceCard";
import { audiences } from "@/lib/mock/audiences";
import { Input } from "@/components/ui/input";
import { Button } from "@/components/ui/button";

export default function AudiencesPage() {
  const [discoveryPrompt, setDiscoveryPrompt] = useState("");
  const [discoveryResult, setDiscoveryResult] = useState<string | null>(null);

  const handleDiscover = () => {
    if (!discoveryPrompt.trim()) return;
    setDiscoveryResult(
      "I found an audience of ~85,000 people interested in coastal tourism and historical sites in Kenya. Estimated overlap with your best-performing segment: 62%."
    );
  };

  return (
    <div className="mx-auto max-w-6xl space-y-6">
      <div className="space-y-1">
        <h1 className="text-2xl font-semibold tracking-tight">Audiences</h1>
        <p className="text-muted-foreground">
          Define and discover audiences for your campaigns.
        </p>
      </div>

      <div className="rounded-xl border bg-card p-4 space-y-3">
        <div className="flex items-center gap-2">
          <Sparkles className="h-4 w-4 text-primary" />
          <span className="text-sm font-medium">AI Audience Discovery</span>
        </div>
        <div className="flex gap-2">
          <Input
            value={discoveryPrompt}
            onChange={(e) => setDiscoveryPrompt(e.target.value)}
            placeholder="Describe the audience you're looking for…"
            className="flex-1"
            aria-label="Audience discovery prompt"
            onKeyDown={(e) => e.key === "Enter" && handleDiscover()}
          />
          <Button onClick={handleDiscover} disabled={!discoveryPrompt.trim()}>
            Discover
          </Button>
        </div>
        {discoveryResult && (
          <p className="text-sm text-muted-foreground border-t pt-3">{discoveryResult}</p>
        )}
      </div>

      <div className="grid gap-4 sm:grid-cols-2">
        {audiences.map((audience) => (
          <AudienceCard key={audience.id} audience={audience} />
        ))}
      </div>
    </div>
  );
}
