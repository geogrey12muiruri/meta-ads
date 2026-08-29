/* eslint-disable @next/next/no-img-element -- Meta CDN hosts creatives on rotating hostnames */
import { Card, CardContent } from "@/components/ui/card";
import { Badge } from "@/components/ui/badge";
import type { Creative } from "@/lib/types";
import { formatCurrency } from "@/lib/utils/format";
import { cn } from "@/lib/utils";

interface CreativeCardProps {
  creative: Creative;
  selected?: boolean;
  onSelect?: () => void;
  className?: string;
}

export function CreativeCard({ creative, selected, onSelect, className }: CreativeCardProps) {
  const preview = creative.imageUrl?.startsWith("http") ? creative.imageUrl : null;
  const hasMetrics = creative.spend > 0 || creative.results > 0;

  return (
    <Card
      className={cn(
        "cursor-pointer overflow-hidden transition-shadow hover:shadow-md",
        selected && "ring-2 ring-primary",
        className
      )}
      onClick={onSelect}
      role={onSelect ? "button" : undefined}
      aria-pressed={onSelect ? selected : undefined}
      tabIndex={onSelect ? 0 : undefined}
      onKeyDown={
        onSelect
          ? (e) => {
              if (e.key === "Enter" || e.key === " ") onSelect();
            }
          : undefined
      }
    >
      <div className="aspect-video bg-muted flex items-center justify-center">
        {preview ? (
          <img
            src={preview}
            alt={creative.name}
            className="h-full w-full object-cover"
            loading="lazy"
          />
        ) : (
          <div className="text-center p-4">
            <p className="text-xs font-medium text-muted-foreground uppercase tracking-wide">
              {creative.name}
            </p>
            <p className="mt-2 text-sm font-semibold">{creative.headline}</p>
          </div>
        )}
      </div>
      <CardContent className="space-y-2 p-4">
        {preview && <p className="text-sm font-semibold">{creative.headline}</p>}
        <p className="line-clamp-2 text-xs text-muted-foreground">{creative.primaryText}</p>
        <div className="flex items-center justify-between">
          <Badge variant="outline" className="text-xs">
            {creative.cta}
          </Badge>
          <Badge
            variant={creative.status === "active" ? "default" : "secondary"}
            className="text-xs capitalize"
          >
            {creative.status}
          </Badge>
        </div>
        {hasMetrics && (
          <div className="flex justify-between text-xs text-muted-foreground pt-1">
            <span>{formatCurrency(creative.spend)} spent</span>
            <span>{creative.results} results · {creative.ctr}% CTR</span>
          </div>
        )}
      </CardContent>
    </Card>
  );
}
