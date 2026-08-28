"use client";

import { useState } from "react";
import { CampaignTable } from "./CampaignTable";
import { AICommandBar } from "@/components/ai/AICommandBar";
import { mockAIProvider } from "@/lib/providers";
import type { Campaign } from "@/lib/types";
import { Badge } from "@/components/ui/badge";
import { Input } from "@/components/ui/input";
import { Search } from "lucide-react";

interface CampaignsContentProps {
  campaigns: Campaign[];
  live?: boolean;
}

export function CampaignsContent({ campaigns, live = false }: CampaignsContentProps) {
  const [search, setSearch] = useState("");
  const prompts = mockAIProvider.getSuggestedPrompts().slice(0, 2);

  const filtered = campaigns.filter((c) =>
    c.name.toLowerCase().includes(search.toLowerCase())
  );

  return (
    <div className="mx-auto max-w-6xl space-y-6">
      <div className="space-y-1">
        <div className="flex items-center gap-2">
          <h1 className="text-2xl font-semibold tracking-tight">Campaigns</h1>
          {!live && <Badge variant="secondary">Demo data</Badge>}
        </div>
        <p className="text-muted-foreground">
          Manage and monitor your advertising campaigns.
        </p>
      </div>

      <AICommandBar
        prompts={prompts}
        placeholder="Create a new campaign..."
        navigateToAssistant
      />

      <div className="relative max-w-sm">
        <Search className="absolute left-2.5 top-1/2 h-4 w-4 -translate-y-1/2 text-muted-foreground" />
        <Input
          placeholder="Search campaigns..."
          value={search}
          onChange={(e) => setSearch(e.target.value)}
          className="pl-8"
          aria-label="Search campaigns"
        />
      </div>

      <CampaignTable campaigns={filtered} />
    </div>
  );
}
