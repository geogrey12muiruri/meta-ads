"use client";

import { useState } from "react";
import { Loader2, Rocket } from "lucide-react";
import { Button } from "@/components/ui/button";
import { Input } from "@/components/ui/input";
import { Badge } from "@/components/ui/badge";
import type { PublishTarget, PublishedAd } from "@/lib/api/types";
import { publishCreativeToAdSet } from "@/lib/data/live";
import type { Creative } from "@/lib/types";

interface PublishCreativePanelProps {
  creative: Creative;
  targets: PublishTarget[];
  targetsLive: boolean;
  onPublished?: (ad: PublishedAd) => void;
}

export function PublishCreativePanel({
  creative,
  targets,
  targetsLive,
  onPublished,
}: PublishCreativePanelProps) {
  const [adSetId, setAdSetId] = useState(targets[0]?.id ?? "");
  const [adName, setAdName] = useState(`${creative.name} Ad`);
  const [activate, setActivate] = useState(false);
  const [publishing, setPublishing] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [published, setPublished] = useState<PublishedAd | null>(null);

  const selectedTarget = targets.find((t) => t.id === adSetId);

  const handlePublish = async () => {
    if (!adSetId) return;
    setPublishing(true);
    setError(null);
    try {
      const ad = await publishCreativeToAdSet({
        creative_id: creative.id,
        ad_set_id: adSetId,
        ad_name: adName,
        activate,
      });
      setPublished(ad);
      onPublished?.(ad);
    } catch (e) {
      setError(e instanceof Error ? e.message : "Could not publish this creative.");
    } finally {
      setPublishing(false);
    }
  };

  if (!targetsLive) {
    return (
      <div className="rounded-xl border bg-card p-4">
        <p className="text-sm font-medium">Publishing unavailable</p>
        <p className="mt-1 text-sm text-muted-foreground">
          The API is unreachable, so there are no real ad sets to publish into. Connect
          Meta in Settings and reload.
        </p>
      </div>
    );
  }

  if (targets.length === 0) {
    return (
      <div className="rounded-xl border bg-card p-4">
        <p className="text-sm font-medium">No ad sets yet</p>
        <p className="mt-1 text-sm text-muted-foreground">
          Create a campaign in the assistant first. Its ad set will show up here as a
          publish target.
        </p>
      </div>
    );
  }

  return (
    <div className="space-y-4 rounded-xl border bg-card p-4">
      <div className="flex items-start justify-between gap-4">
        <div>
          <p className="text-sm font-medium">Publish “{creative.name}”</p>
          <p className="mt-1 text-sm text-muted-foreground">
            Creates an ad that pairs this creative with the ad set you choose.
          </p>
        </div>
        <Badge variant="outline" className="shrink-0 capitalize">
          {creative.status}
        </Badge>
      </div>

      <div className="grid gap-3 sm:grid-cols-2">
        <label className="space-y-1.5 text-sm">
          <span className="font-medium">Ad set</span>
          <select
            value={adSetId}
            onChange={(e) => setAdSetId(e.target.value)}
            className="h-9 w-full rounded-md border bg-background px-3 text-sm"
          >
            {targets.map((target) => (
              <option key={target.id} value={target.id}>
                {target.campaignName
                  ? `${target.campaignName} — ${target.name}`
                  : target.name}
              </option>
            ))}
          </select>
        </label>

        <label className="space-y-1.5 text-sm">
          <span className="font-medium">Ad name</span>
          <Input
            value={adName}
            onChange={(e) => setAdName(e.target.value)}
            placeholder="Ad name"
          />
        </label>
      </div>

      {selectedTarget && (
        <p className="text-xs text-muted-foreground">
          Goal: {selectedTarget.optimizationGoal || "inherited"}
          {selectedTarget.destinationType
            ? ` · Destination: ${selectedTarget.destinationType}`
            : ""}
          {` · Ad set is currently ${selectedTarget.status}`}
        </p>
      )}

      <label className="flex items-start gap-2 text-sm">
        <input
          type="checkbox"
          checked={activate}
          onChange={(e) => setActivate(e.target.checked)}
          className="mt-0.5"
        />
        <span>
          Go live immediately
          <span className="block text-xs text-muted-foreground">
            Also activates the ad set, so the campaign starts spending. Leave unchecked
            to review in Ads Manager first.
          </span>
        </span>
      </label>

      {error && <p className="text-sm text-destructive">{error}</p>}

      {published ? (
        <p className="text-sm">
          Published ad <span className="font-medium">{published.name}</span> (id:{" "}
          {published.id}) as <span className="capitalize">{published.status}</span>.
        </p>
      ) : (
        <Button onClick={handlePublish} disabled={publishing || !adSetId}>
          {publishing ? (
            <Loader2 className="mr-1.5 h-4 w-4 animate-spin" />
          ) : (
            <Rocket className="mr-1.5 h-4 w-4" />
          )}
          {activate ? "Publish and go live" : "Publish as paused"}
        </Button>
      )}
    </div>
  );
}
