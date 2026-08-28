"use client";

import Link from "next/link";
import { useCallback } from "react";
import { ArrowRight } from "lucide-react";
import { AICommandBar } from "@/components/ai/AICommandBar";
import { MetricCard } from "@/components/analytics/MetricCard";
import { PerformanceChart } from "@/components/analytics/PerformanceChart";
import { CampaignTable } from "@/components/campaigns/CampaignTable";
import { Badge } from "@/components/ui/badge";
import { useDateRange } from "@/hooks/useDateRange";
import { useLiveData } from "@/hooks/useLiveData";
import { fetchCampaigns, fetchDashboard } from "@/lib/data/live";
import { mockAdsProvider, mockAIProvider } from "@/lib/providers";
import { formatCurrency, formatRoas, getGreeting } from "@/lib/utils/format";
import { Button } from "@/components/ui/button";

export function DashboardContent() {
  const { range, setRange } = useDateRange(7);
  const dashboardFetcher = useCallback(() => fetchDashboard(range), [range]);
  const dashboard = useLiveData(dashboardFetcher, {
    metrics: mockAdsProvider.getDashboardMetrics(),
    performance: mockAdsProvider.getPerformanceData(range),
  });
  const campaigns = useLiveData(fetchCampaigns, mockAdsProvider.listCampaigns());
  const prompts = mockAIProvider.getSuggestedPrompts();
  const { metrics, performance } = dashboard.data;

  return (
    <div className="mx-auto max-w-6xl space-y-8">
      <div className="space-y-1">
        <div className="flex items-center gap-2">
          <h1 className="text-2xl font-semibold tracking-tight">{getGreeting()}</h1>
          {!dashboard.live && <Badge variant="secondary">Demo data</Badge>}
        </div>
        <p className="text-muted-foreground">
          Here&apos;s how your advertising is performing.
        </p>
      </div>

      <AICommandBar prompts={prompts} />

      <div className="grid gap-4 sm:grid-cols-2 lg:grid-cols-4">
        <MetricCard label="Spend" value={formatCurrency(metrics.spend)} trend="up" change="+8% vs last period" />
        <MetricCard label="Results" value={metrics.results.toString()} trend="up" change="+12% vs last period" />
        <MetricCard label="Cost / Result" value={formatCurrency(metrics.costPerResult)} trend="down" change="-5% vs last period" />
        <MetricCard label="ROAS" value={formatRoas(metrics.roas)} trend="up" change="+0.3x vs last period" />
      </div>

      <div className="rounded-xl border bg-card p-4 lg:p-6">
        <PerformanceChart data={performance} range={range} onRangeChange={setRange} />
      </div>

      <div className="space-y-4">
        <div className="flex items-center justify-between">
          <h2 className="text-sm font-medium">Campaigns</h2>
          <Button variant="ghost" size="sm" nativeButton={false} render={<Link href="/campaigns" />}>
            View all
            <ArrowRight className="ml-1 h-3.5 w-3.5" />
          </Button>
        </div>
        <CampaignTable campaigns={campaigns.data} compact />
      </div>
    </div>
  );
}
