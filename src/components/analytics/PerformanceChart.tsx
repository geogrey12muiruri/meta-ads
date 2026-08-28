"use client";

import {
  Area,
  AreaChart,
  CartesianGrid,
  ResponsiveContainer,
  Tooltip,
  XAxis,
  YAxis,
} from "recharts";
import type { PerformanceDataPoint } from "@/lib/types";
import { Button } from "@/components/ui/button";
import { cn } from "@/lib/utils";

interface PerformanceChartProps {
  data: PerformanceDataPoint[];
  range: 7 | 14 | 30;
  onRangeChange: (range: 7 | 14 | 30) => void;
  className?: string;
}

const ranges: (7 | 14 | 30)[] = [7, 14, 30];

export function PerformanceChart({
  data,
  range,
  onRangeChange,
  className,
}: PerformanceChartProps) {
  const chartData = data.map((d) => ({
    ...d,
    label: new Date(d.date).toLocaleDateString("en-KE", {
      month: "short",
      day: "numeric",
    }),
  }));

  return (
    <div className={cn("space-y-4", className)}>
      <div className="flex items-center justify-between">
        <div>
          <h3 className="text-sm font-medium">Performance</h3>
          <p className="text-xs text-muted-foreground">Spend and results over time</p>
        </div>
        <div className="flex gap-1" role="group" aria-label="Date range">
          {ranges.map((r) => (
            <Button
              key={r}
              variant={range === r ? "default" : "outline"}
              size="xs"
              onClick={() => onRangeChange(r)}
              aria-pressed={range === r}
            >
              {r}d
            </Button>
          ))}
        </div>
      </div>
      <div className="h-[240px] w-full">
        <ResponsiveContainer width="100%" height="100%">
          <AreaChart data={chartData} margin={{ top: 4, right: 4, left: 0, bottom: 0 }}>
            <defs>
              <linearGradient id="spendGradient" x1="0" y1="0" x2="0" y2="1">
                <stop offset="5%" stopColor="var(--chart-2)" stopOpacity={0.3} />
                <stop offset="95%" stopColor="var(--chart-2)" stopOpacity={0} />
              </linearGradient>
            </defs>
            <CartesianGrid strokeDasharray="3 3" className="stroke-border/50" />
            <XAxis
              dataKey="label"
              tick={{ fontSize: 11 }}
              tickLine={false}
              axisLine={false}
            />
            <YAxis
              yAxisId="spend"
              tick={{ fontSize: 11 }}
              tickLine={false}
              axisLine={false}
              tickFormatter={(v) => `${(v / 1000).toFixed(0)}k`}
            />
            <YAxis
              yAxisId="results"
              orientation="right"
              tick={{ fontSize: 11 }}
              tickLine={false}
              axisLine={false}
            />
            <Tooltip
              contentStyle={{
                background: "var(--popover)",
                border: "1px solid var(--border)",
                borderRadius: "8px",
                fontSize: "12px",
              }}
              formatter={(value, name) => [
                name === "spend" ? `KSh ${Number(value).toLocaleString()}` : value,
                name === "spend" ? "Spend" : "Results",
              ]}
            />
            <Area
              yAxisId="spend"
              type="monotone"
              dataKey="spend"
              stroke="var(--chart-2)"
              fill="url(#spendGradient)"
              strokeWidth={2}
            />
            <Area
              yAxisId="results"
              type="monotone"
              dataKey="results"
              stroke="var(--chart-4)"
              fill="transparent"
              strokeWidth={2}
              strokeDasharray="4 4"
            />
          </AreaChart>
        </ResponsiveContainer>
      </div>
    </div>
  );
}
