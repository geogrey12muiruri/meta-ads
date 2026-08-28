"use client";

import { useCallback, useState } from "react";
import { Sparkles } from "lucide-react";
import {
  Bar,
  BarChart,
  CartesianGrid,
  ResponsiveContainer,
  Tooltip,
  XAxis,
  YAxis,
} from "recharts";
import { MetricCard } from "@/components/analytics/MetricCard";
import { PerformanceChart } from "@/components/analytics/PerformanceChart";
import { useDateRange } from "@/hooks/useDateRange";
import { useLiveData } from "@/hooks/useLiveData";
import { getAssistantReply } from "@/lib/assistant/live";
import { fetchCampaigns, fetchDashboard, toCampaignComparison } from "@/lib/data/live";
import { mockAdsProvider } from "@/lib/providers";
import {
  creativePerformance,
  audiencePerformance,
} from "@/lib/mock/analytics";
import { formatCurrency, formatRoas } from "@/lib/utils/format";
import { Button } from "@/components/ui/button";
import { Badge } from "@/components/ui/badge";
import { Input } from "@/components/ui/input";
import { Card, CardContent, CardHeader, CardTitle } from "@/components/ui/card";

const SUGGESTED_QUESTION = "Why did my cost per result change this period?";

export default function AnalyticsPage() {
  const { range, setRange } = useDateRange(30);
  const dashboardFetcher = useCallback(() => fetchDashboard(range), [range]);
  const dashboard = useLiveData(dashboardFetcher, {
    metrics: mockAdsProvider.getDashboardMetrics(),
    performance: mockAdsProvider.getPerformanceData(range),
  });
  const campaigns = useLiveData(fetchCampaigns, mockAdsProvider.listCampaigns());
  const { metrics, performance } = dashboard.data;
  const campaignComparison = toCampaignComparison(campaigns.data);

  const [aiQuestion, setAiQuestion] = useState("");
  const [aiAnswer, setAiAnswer] = useState<string | null>(null);
  const [asking, setAsking] = useState(false);

  const ask = async (question: string) => {
    const trimmed = question.trim();
    if (!trimmed || asking) return;
    setAsking(true);
    try {
      const reply = await getAssistantReply(trimmed, []);
      setAiAnswer(reply.content);
    } finally {
      setAsking(false);
    }
  };

  return (
    <div className="mx-auto max-w-6xl space-y-6">
      <div className="space-y-1">
        <div className="flex items-center gap-2">
          <h1 className="text-2xl font-semibold tracking-tight">Analytics</h1>
          {!dashboard.live && <Badge variant="secondary">Demo data</Badge>}
        </div>
        <p className="text-muted-foreground">
          Deep dive into your advertising performance.
        </p>
      </div>

      <div className="grid gap-4 sm:grid-cols-2 lg:grid-cols-4">
        <MetricCard label="Spend" value={formatCurrency(metrics.spend)} />
        <MetricCard label="Results" value={metrics.results.toString()} />
        <MetricCard label="Cost / Result" value={formatCurrency(metrics.costPerResult)} />
        <MetricCard label="ROAS" value={formatRoas(metrics.roas)} />
      </div>

      <div className="rounded-xl border p-4 lg:p-6">
        <PerformanceChart data={performance} range={range} onRangeChange={setRange} />
      </div>

      <div className="grid gap-6 lg:grid-cols-2">
        <Card>
          <CardHeader>
            <CardTitle className="text-sm">Campaign Comparison</CardTitle>
          </CardHeader>
          <CardContent>
            <div className="h-[200px]">
              <ResponsiveContainer width="100%" height="100%">
                <BarChart data={campaignComparison}>
                  <CartesianGrid strokeDasharray="3 3" className="stroke-border/50" />
                  <XAxis dataKey="name" tick={{ fontSize: 11 }} />
                  <YAxis tick={{ fontSize: 11 }} />
                  <Tooltip />
                  <Bar dataKey="results" fill="var(--chart-2)" radius={[4, 4, 0, 0]} />
                </BarChart>
              </ResponsiveContainer>
            </div>
          </CardContent>
        </Card>

        {!dashboard.live && (
          <Card>
            <CardHeader>
              <CardTitle className="text-sm">Creative Performance</CardTitle>
            </CardHeader>
            <CardContent>
              <div className="h-[200px]">
                <ResponsiveContainer width="100%" height="100%">
                  <BarChart data={creativePerformance}>
                    <CartesianGrid strokeDasharray="3 3" className="stroke-border/50" />
                    <XAxis dataKey="name" tick={{ fontSize: 11 }} />
                    <YAxis tick={{ fontSize: 11 }} />
                    <Tooltip />
                    <Bar dataKey="ctr" fill="var(--chart-4)" radius={[4, 4, 0, 0]} />
                  </BarChart>
                </ResponsiveContainer>
              </div>
            </CardContent>
          </Card>
        )}
      </div>

      {!dashboard.live && (
        <Card>
          <CardHeader>
            <CardTitle className="text-sm">Audience Performance</CardTitle>
          </CardHeader>
          <CardContent>
            <div className="overflow-x-auto">
              <table className="w-full text-sm">
                <thead>
                  <tr className="border-b text-left text-muted-foreground">
                    <th className="pb-2 font-medium">Audience</th>
                    <th className="pb-2 font-medium text-right">Spend</th>
                    <th className="pb-2 font-medium text-right">Results</th>
                    <th className="pb-2 font-medium text-right">Cost/Result</th>
                  </tr>
                </thead>
                <tbody>
                  {audiencePerformance.map((row) => (
                    <tr key={row.name} className="border-b last:border-0">
                      <td className="py-2.5">{row.name}</td>
                      <td className="py-2.5 text-right tabular-nums">{formatCurrency(row.spend)}</td>
                      <td className="py-2.5 text-right tabular-nums">{row.results}</td>
                      <td className="py-2.5 text-right tabular-nums">{formatCurrency(row.cpr)}</td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          </CardContent>
        </Card>
      )}

      <div className="rounded-xl border bg-card p-4 space-y-3">
        <div className="flex items-center gap-2">
          <Sparkles className="h-4 w-4 text-primary" />
          <span className="text-sm font-medium">AI Performance Analysis</span>
        </div>
        <div className="flex gap-2">
          <Input
            value={aiQuestion}
            onChange={(e) => setAiQuestion(e.target.value)}
            placeholder="Ask AI about your performance…"
            className="flex-1"
            aria-label="AI analytics question"
            onKeyDown={(e) => e.key === "Enter" && ask(aiQuestion)}
          />
          <Button onClick={() => ask(aiQuestion)} disabled={!aiQuestion.trim() || asking}>
            {asking ? "Asking…" : "Ask"}
          </Button>
        </div>
        <button
          type="button"
          onClick={() => {
            setAiQuestion(SUGGESTED_QUESTION);
            void ask(SUGGESTED_QUESTION);
          }}
          className="text-xs text-muted-foreground hover:text-foreground transition-colors"
        >
          Suggested: &quot;{SUGGESTED_QUESTION}&quot;
        </button>
        {aiAnswer && (
          <p className="text-sm border-t pt-3 leading-relaxed">{aiAnswer}</p>
        )}
      </div>
    </div>
  );
}
