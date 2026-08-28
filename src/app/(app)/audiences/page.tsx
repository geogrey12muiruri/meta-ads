"use client";

import { useState } from "react";
import { Sparkles } from "lucide-react";
import { AudienceCard } from "@/components/audiences/AudienceCard";
import { audiences } from "@/lib/mock/audiences";
import { Input } from "@/components/ui/input";
import { Button } from "@/components/ui/button";
import { Badge } from "@/components/ui/badge";
import { fetchAudienceSuggestion, type WithSource } from "@/lib/data/live";
import type { AudienceSuggestResponse } from "@/lib/api/types";

export default function AudiencesPage() {
  const [discoveryPrompt, setDiscoveryPrompt] = useState("");
  const [busy, setBusy] = useState(false);
  const [suggestion, setSuggestion] = useState<WithSource<AudienceSuggestResponse> | null>(null);

  const handleDiscover = async () => {
    const brief = discoveryPrompt.trim();
    if (!brief || busy) return;
    setBusy(true);
    try {
      setSuggestion(await fetchAudienceSuggestion(brief));
    } finally {
      setBusy(false);
    }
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
            onKeyDown={(e) => e.key === "Enter" && void handleDiscover()}
          />
          <Button onClick={() => void handleDiscover()} disabled={!discoveryPrompt.trim() || busy}>
            {busy ? "Discovering…" : "Discover"}
          </Button>
        </div>
        {suggestion && <AudienceSuggestion result={suggestion} />}
      </div>

      <div className="grid gap-4 sm:grid-cols-2">
        {audiences.map((audience) => (
          <AudienceCard key={audience.id} audience={audience} />
        ))}
      </div>
    </div>
  );
}

function AudienceSuggestion({ result }: { result: WithSource<AudienceSuggestResponse> }) {
  const { data, live } = result;
  const interests = data.interests ?? [];

  return (
    <div className="space-y-3 border-t pt-3">
      <div className="flex items-center gap-2">
        {!live && <Badge variant="secondary">Demo data</Badge>}
        {data.ok === false && <Badge variant="destructive">Could not resolve</Badge>}
      </div>
      <p className="text-sm leading-relaxed">{data.summary || data.error}</p>
      {interests.length > 0 && (
        <div className="flex flex-wrap gap-2">
          {interests.map((interest) => (
            <Badge key={interest.id} variant="outline" className="font-mono text-xs">
              {interest.name}
              {interest.id !== "demo" ? ` · ${interest.id}` : ""}
            </Badge>
          ))}
        </div>
      )}
      {Array.isArray(data.notes) && data.notes.length > 0 && (
        <ul className="list-disc space-y-1 pl-5 text-xs text-muted-foreground">
          {data.notes.map((note) => (
            <li key={note}>{note}</li>
          ))}
        </ul>
      )}
    </div>
  );
}
