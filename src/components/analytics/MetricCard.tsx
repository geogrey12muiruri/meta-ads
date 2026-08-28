import { Card, CardContent } from "@/components/ui/card";
import { cn } from "@/lib/utils";

interface MetricCardProps {
  label: string;
  value: string;
  change?: string;
  trend?: "up" | "down" | "flat";
  className?: string;
}

export function MetricCard({ label, value, change, trend, className }: MetricCardProps) {
  return (
    <Card className={cn("border-border/60 shadow-none", className)}>
      <CardContent className="p-4">
        <p className="text-xs font-medium text-muted-foreground">{label}</p>
        <p className="mt-1 text-2xl font-semibold tracking-tight">{value}</p>
        {change && (
          <p
            className={cn(
              "mt-1 text-xs",
              trend === "up" && "text-emerald-600",
              trend === "down" && "text-red-600",
              trend === "flat" && "text-muted-foreground"
            )}
          >
            {change}
          </p>
        )}
      </CardContent>
    </Card>
  );
}
