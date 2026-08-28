import { Badge } from "@/components/ui/badge";
import type { CampaignStatus } from "@/lib/types";
import { cn } from "@/lib/utils";

const statusConfig: Record<
  CampaignStatus,
  { label: string; variant: "default" | "secondary" | "outline" | "destructive" }
> = {
  active: { label: "Active", variant: "default" },
  paused: { label: "Paused", variant: "secondary" },
  draft: { label: "Draft", variant: "outline" },
  completed: { label: "Completed", variant: "secondary" },
};

interface CampaignStatusBadgeProps {
  status: CampaignStatus;
  className?: string;
}

export function CampaignStatusBadge({ status, className }: CampaignStatusBadgeProps) {
  const config = statusConfig[status];
  return (
    <Badge variant={config.variant} className={cn("font-normal", className)}>
      {config.label}
    </Badge>
  );
}
