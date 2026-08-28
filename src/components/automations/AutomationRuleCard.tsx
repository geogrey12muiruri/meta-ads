import { Card, CardContent } from "@/components/ui/card";
import { Badge } from "@/components/ui/badge";
import type { AutomationRule } from "@/lib/types";
import { cn } from "@/lib/utils";

interface AutomationRuleCardProps {
  rule: AutomationRule;
  className?: string;
}

export function AutomationRuleCard({ rule, className }: AutomationRuleCardProps) {
  return (
    <Card className={cn("shadow-none", className)}>
      <CardContent className="p-4 space-y-3">
        <div className="flex items-center justify-between">
          <h3 className="font-medium text-sm">{rule.name}</h3>
          <Badge variant={rule.status === "active" ? "default" : "secondary"} className="text-xs capitalize">
            {rule.status}
          </Badge>
        </div>
        <div className="rounded-lg border bg-muted/30 p-3 space-y-2 font-mono text-xs">
          <div>
            <span className="text-muted-foreground uppercase tracking-wide">When</span>
            <p className="mt-0.5 font-medium font-sans">{rule.condition}</p>
          </div>
          <div>
            <span className="text-muted-foreground uppercase tracking-wide">Then</span>
            <p className="mt-0.5 font-medium font-sans">{rule.action}</p>
          </div>
        </div>
        {rule.lastTriggered && (
          <p className="text-xs text-muted-foreground">
            Last triggered: {new Date(rule.lastTriggered).toLocaleDateString("en-KE")}
          </p>
        )}
      </CardContent>
    </Card>
  );
}
