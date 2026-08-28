"use client";

import { useState } from "react";
import { Sparkles } from "lucide-react";
import { CreativeCard } from "@/components/creatives/CreativeCard";
import { creatives as allCreatives } from "@/lib/mock/creatives";
import { Input } from "@/components/ui/input";
import { Button } from "@/components/ui/button";
import { Search } from "lucide-react";

export default function CreativesPage() {
  const [search, setSearch] = useState("");
  const [selectedId, setSelectedId] = useState<string | null>(null);
  const [aiPrompt, setAiPrompt] = useState("");
  const [mockResponse, setMockResponse] = useState<string | null>(null);

  const filtered = allCreatives.filter((c) =>
    c.name.toLowerCase().includes(search.toLowerCase())
  );

  const handleAiAction = (action: string) => {
    setMockResponse(
      `Generated 3 new ${action.toLowerCase()} based on your top-performing Fort Jesus creative. Review them below.`
    );
  };

  return (
    <div className="mx-auto max-w-6xl space-y-6">
      <div className="space-y-1">
        <h1 className="text-2xl font-semibold tracking-tight">Creative Studio</h1>
        <p className="text-muted-foreground">
          Manage and generate ad creatives for your campaigns.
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
    </div>
  );
}
