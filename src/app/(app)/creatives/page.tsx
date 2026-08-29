"use client";

import { useState } from "react";
import { Search, Sparkles } from "lucide-react";
import { CreativeCard } from "@/components/creatives/CreativeCard";
import { PublishCreativePanel } from "@/components/creatives/PublishCreativePanel";
import { Badge } from "@/components/ui/badge";
import { Button } from "@/components/ui/button";
import { Input } from "@/components/ui/input";
import { useLiveData } from "@/hooks/useLiveData";
import { fetchCreatives, fetchPublishTargets } from "@/lib/data/live";
import { creatives as demoCreatives } from "@/lib/mock/creatives";
import type { PublishTarget } from "@/lib/api/types";

const NO_TARGETS: PublishTarget[] = [];

export default function CreativesPage() {
  const [search, setSearch] = useState("");
  const [selectedId, setSelectedId] = useState<string | null>(null);
  const [aiPrompt, setAiPrompt] = useState("");
  const [mockResponse, setMockResponse] = useState<string | null>(null);

  const { data: creatives, live } = useLiveData(fetchCreatives, demoCreatives);
  const { data: targets, live: targetsLive } = useLiveData(
    fetchPublishTargets,
    NO_TARGETS
  );

  const filtered = creatives.filter((c) =>
    c.name.toLowerCase().includes(search.toLowerCase())
  );
  const selected = creatives.find((c) => c.id === selectedId) ?? null;

  const handleAiAction = (action: string) => {
    setMockResponse(
      `Generated 3 new ${action.toLowerCase()} based on your top-performing Fort Jesus creative. Review them below.`
    );
  };

  return (
    <div className="mx-auto max-w-6xl space-y-6">
      <div className="space-y-1">
        <div className="flex items-center gap-3">
          <h1 className="text-2xl font-semibold tracking-tight">Creative Studio</h1>
          {!live && <Badge variant="secondary">Demo data</Badge>}
        </div>
        <p className="text-muted-foreground">
          Pick a creative from your Meta ad account and publish it into an ad set.
        </p>
      </div>

      <div className="rounded-xl border bg-card p-4 space-y-3">
        <div className="flex items-center gap-2">
          <Sparkles className="h-4 w-4 text-primary" />
          <span className="text-sm font-medium">AI Creative Assistant</span>
        </div>
        <Input
          value={aiPrompt}
          onChange={(e) => setAiPrompt(e.target.value)}
          placeholder="Tell AI what you want to create…"
          aria-label="AI creative prompt"
        />
        <div className="flex flex-wrap gap-2">
          {["Generate variations", "Improve this creative", "Create a new ad", "Resize for placement"].map(
            (action) => (
              <Button key={action} variant="outline" size="xs" onClick={() => handleAiAction(action)}>
                {action}
              </Button>
            )
          )}
        </div>
        {mockResponse && (
          <p className="text-sm text-muted-foreground border-t pt-3">{mockResponse}</p>
        )}
      </div>

      <div className="relative max-w-sm">
        <Search className="absolute left-2.5 top-1/2 h-4 w-4 -translate-y-1/2 text-muted-foreground" />
        <Input
          placeholder="Search creatives..."
          value={search}
          onChange={(e) => setSearch(e.target.value)}
          className="pl-8"
          aria-label="Search creatives"
        />
      </div>

      {live && creatives.length === 0 ? (
        <div className="rounded-xl border border-dashed p-6">
          <p className="text-sm font-medium">No creatives in this ad account</p>
          <p className="mt-1 text-sm text-muted-foreground">
            Build one in Meta Ads Manager and it will appear here, ready to publish
            into any ad set.
          </p>
        </div>
      ) : (
        <div className="grid gap-4 sm:grid-cols-2 lg:grid-cols-3">
          {filtered.map((creative) => (
            <CreativeCard
              key={creative.id}
              creative={creative}
              selected={selectedId === creative.id}
              onSelect={() => setSelectedId(creative.id)}
            />
          ))}
        </div>
      )}

      {selected && (
        <PublishCreativePanel
          key={selected.id}
          creative={selected}
          targets={targets}
          targetsLive={targetsLive}
        />
      )}
    </div>
  );
}
