import { Card, CardContent } from "@/components/ui/card";
import { Badge } from "@/components/ui/badge";
import type { Audience } from "@/lib/types";
import { formatAudienceSize } from "@/lib/utils/format";
import { cn } from "@/lib/utils";

interface AudienceCardProps {
  audience: Audience;
  className?: string;
}

export function AudienceCard({ audience, className }: AudienceCardProps) {
  return (
    <Card className={cn("shadow-none", className)}>
      <CardContent className="p-4 space-y-3">
        <div className="flex items-start justify-between gap-2">
          <div>
            <h3 className="font-medium">{audience.name}</h3>
            <p className="mt-0.5 text-xs text-muted-foreground">{audience.description}</p>
          </div>
          <Badge variant="outline" className="shrink-0 capitalize text-xs">
            {audience.type}
          </Badge>
        </div>
        <div className="flex items-center justify-between text-xs text-muted-foreground">
          <span>{formatAudienceSize(audience.estimatedSize)} people</span>
          <span>{audience.source}</span>
        </div>
      </CardContent>
    </Card>
  );
}
