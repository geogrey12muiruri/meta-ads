"use client";

import { useState } from "react";
import Link from "next/link";
import { ArrowLeft, Pause, Play, Pencil } from "lucide-react";
import { Button } from "@/components/ui/button";
import { Badge } from "@/components/ui/badge";
import { Tabs, TabsContent, TabsList, TabsTrigger } from "@/components/ui/tabs";
import { CampaignStatusBadge } from "./CampaignStatusBadge";
import { MetricCard } from "@/components/analytics/MetricCard";
import { PerformanceChart } from "@/components/analytics/PerformanceChart";
import { RecommendationCard } from "@/components/shared/RecommendationCard";
import { CreativeCard } from "@/components/creatives/CreativeCard";
import { useDateRange } from "@/hooks/useDateRange";
import { updateCampaignStatus } from "@/lib/data/live";
import { ApiError } from "@/lib/api/http";
import type {
  Campaign,
  AdSet,
  Creative,
  Insight,
  ActivityItem,
  PerformanceDataPoint,
  CampaignStatus,
} from "@/lib/types";
import { formatCurrency, formatRoas, objectiveLabel } from "@/lib/utils/format";
import {
  Table,
  TableBody,
  TableCell,
  TableHead,
  TableHeader,
  TableRow,
} from "@/components/ui/table";

interface CampaignDetailContentProps {
  campaign: Campaign;
  live?: boolean;
  adSets: AdSet[];
  creatives: Creative[];
  insights: Insight[];
  activity: ActivityItem[];
  performanceData: PerformanceDataPoint[];
}

export function CampaignDetailContent({
  campaign: initialCampaign,
  live = false,
  adSets,
  creatives,
  insights,
  activity,
  performanceData,
}: CampaignDetailContentProps) {
  const [campaign, setCampaign] = useState(initialCampaign);
  const [pending, setPending] = useState(false);
  const [actionError, setActionError] = useState<string | null>(null);
  const { range, setRange } = useDateRange(14);

  const togglePause = async () => {
    const next = campaign.status === "active" ? "paused" : "active";
    if (!live) {
      setCampaign((c) => ({ ...c, status: next as CampaignStatus }));
      return;
    }
    setPending(true);
    setActionError(null);
    try {
      const update = await updateCampaignStatus(
        campaign.id,
        next === "paused" ? "pause" : "activate"
      );
      setCampaign((c) => ({ ...c, status: update.status }));
    } catch (error) {
      setActionError(error instanceof ApiError ? error.message : "Could not update campaign status");
    } finally {
      setPending(false);
    }
  };

  return (
    <div className="mx-auto max-w-6xl space-y-6">
      <div className="flex items-start gap-4">
        <Button variant="ghost" size="icon-sm" nativeButton={false} render={<Link href="/campaigns" />} aria-label="Back to campaigns">
          <ArrowLeft className="h-4 w-4" />
        </Button>
        <div className="flex-1 space-y-1">
          <div className="flex flex-wrap items-center gap-3">
            <h1 className="text-2xl font-semibold tracking-tight">{campaign.name}</h1>
            <CampaignStatusBadge status={campaign.status} />
            {!live && <Badge variant="secondary">Demo data</Badge>}
          </div>
          <p className="text-sm text-muted-foreground">
            {objectiveLabel(campaign.objective)} · {formatCurrency(campaign.dailyBudget)}/day
          </p>
          {actionError && <p className="text-sm text-destructive">{actionError}</p>}
        </div>
        <div className="flex gap-2">
          <Button variant="outline" size="sm">
            <Pencil className="mr-1.5 h-3.5 w-3.5" />
            Edit
          </Button>
          <Button variant="outline" size="sm" onClick={togglePause} disabled={pending}>
            {campaign.status === "active" ? (
              <>
                <Pause className="mr-1.5 h-3.5 w-3.5" />
                Pause
              </>
            ) : (
              <>
                <Play className="mr-1.5 h-3.5 w-3.5" />
                Resume
              </>
            )}
          </Button>
          <Button size="sm">Publish</Button>
        </div>
      </div>

      <Tabs defaultValue="overview">
        <TabsList>
          <TabsTrigger value="overview">Overview</TabsTrigger>
          <TabsTrigger value="performance">Performance</TabsTrigger>
          <TabsTrigger value="adsets">Ad Sets</TabsTrigger>
          <TabsTrigger value="creatives">Ads / Creatives</TabsTrigger>
          <TabsTrigger value="insights">AI Insights</TabsTrigger>
          <TabsTrigger value="activity">Activity</TabsTrigger>
        </TabsList>

        <TabsContent value="overview" className="space-y-6 pt-4">
          <div className="grid gap-4 sm:grid-cols-2 lg:grid-cols-4">
            <MetricCard label="Spend" value={formatCurrency(campaign.spend)} />
            <MetricCard label="Results" value={campaign.results.toString()} />
            <MetricCard label="Cost / Result" value={formatCurrency(campaign.costPerResult)} />
            <MetricCard label="ROAS" value={formatRoas(campaign.roas)} />
          </div>
        </TabsContent>

        <TabsContent value="performance" className="pt-4">
          <div className="rounded-xl border p-4 lg:p-6">
            <PerformanceChart
              data={performanceData}
              range={range}
              onRangeChange={setRange}
            />
          </div>
        </TabsContent>

        <TabsContent value="adsets" className="pt-4">
          <div className="overflow-x-auto rounded-lg border">
            <Table>
              <TableHeader>
                <TableRow>
                  <TableHead>Name</TableHead>
                  <TableHead>Status</TableHead>
                  <TableHead>Audience</TableHead>
                  <TableHead className="text-right">Budget</TableHead>
                  <TableHead className="text-right">Spend</TableHead>
                  <TableHead className="text-right">Results</TableHead>
                </TableRow>
              </TableHeader>
              <TableBody>
                {adSets.map((adSet) => (
                  <TableRow key={adSet.id}>
                    <TableCell className="font-medium">{adSet.name}</TableCell>
                    <TableCell>
                      <CampaignStatusBadge status={adSet.status} />
                    </TableCell>
                    <TableCell className="text-muted-foreground">{adSet.audience}</TableCell>
                    <TableCell className="text-right">{formatCurrency(adSet.budget)}/day</TableCell>
                    <TableCell className="text-right">{formatCurrency(adSet.spend)}</TableCell>
                    <TableCell className="text-right">{adSet.results}</TableCell>
                  </TableRow>
                ))}
              </TableBody>
            </Table>
          </div>
        </TabsContent>

        <TabsContent value="creatives" className="pt-4">
          <div className="grid gap-4 sm:grid-cols-2 lg:grid-cols-3">
            {creatives.map((creative) => (
              <CreativeCard key={creative.id} creative={creative} />
            ))}
          </div>
        </TabsContent>

        <TabsContent value="insights" className="space-y-4 pt-4">
          {insights.length > 0 ? (
            insights.map((insight) => (
              <RecommendationCard
                key={insight.id}
                recommendation={{
                  id: insight.id,
                  title: insight.title,
                  description: insight.description,
                  action: insight.type === "warning" ? "Fix issue" : "Apply recommendation",
                }}
              />
            ))
          ) : (
            <p className="text-sm text-muted-foreground">No insights available for this campaign.</p>
          )}
        </TabsContent>

        <TabsContent value="activity" className="pt-4">
          <div className="space-y-4">
            {activity.map((item) => (
              <div key={item.id} className="flex gap-4 border-b pb-4 last:border-0">
                <div className="flex-1">
                  <p className="text-sm font-medium">{item.action}</p>
                  <p className="text-xs text-muted-foreground">{item.detail}</p>
                </div>
                <div className="text-right text-xs text-muted-foreground">
                  <p>{item.actor}</p>
                  <p>{new Date(item.timestamp).toLocaleDateString("en-KE")}</p>
                </div>
              </div>
            ))}
          </div>
        </TabsContent>
      </Tabs>
    </div>
  );
}
