import { Card, CardContent } from "@/components/ui/card";
import { Button } from "@/components/ui/button";
import type { Recommendation } from "@/lib/types";
import { cn } from "@/lib/utils";

interface RecommendationCardProps {
  recommendation: Recommendation;
  className?: string;
}

export function RecommendationCard({ recommendation, className }: RecommendationCardProps) {
  return (
    <Card className={cn("shadow-none border-primary/20 bg-primary/5", className)}>
      <CardContent className="p-4 space-y-2">
        <h3 className="text-sm font-medium">{recommendation.title}</h3>
        <p className="text-xs text-muted-foreground">{recommendation.description}</p>
        <Button variant="outline" size="xs" className="mt-1">
          {recommendation.action}
        </Button>
      </CardContent>
    </Card>
  );
}
