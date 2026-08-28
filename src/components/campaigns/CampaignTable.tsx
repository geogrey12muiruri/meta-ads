import Link from "next/link";
import { TrendingDown, TrendingUp, Minus } from "lucide-react";
import {
  Table,
  TableBody,
  TableCell,
  TableHead,
  TableHeader,
  TableRow,
} from "@/components/ui/table";
import { CampaignStatusBadge } from "./CampaignStatusBadge";
import type { Campaign } from "@/lib/types";
import { formatCurrency, objectiveLabel } from "@/lib/utils/format";
import { cn } from "@/lib/utils";

interface CampaignTableProps {
  campaigns: Campaign[];
  compact?: boolean;
  className?: string;
}

function TrendIcon({ trend }: { trend: Campaign["trend"] }) {
  if (trend === "up") return <TrendingUp className="h-3.5 w-3.5 text-emerald-600" />;
  if (trend === "down") return <TrendingDown className="h-3.5 w-3.5 text-red-600" />;
  return <Minus className="h-3.5 w-3.5 text-muted-foreground" />;
}

export function CampaignTable({ campaigns, compact, className }: CampaignTableProps) {
  return (
    <div className={cn("overflow-x-auto rounded-lg border", className)}>
      <Table>
        <TableHeader>
          <TableRow>
            <TableHead>Campaign</TableHead>
            <TableHead>Status</TableHead>
            {!compact && <TableHead className="hidden md:table-cell">Objective</TableHead>}
            <TableHead className="text-right">Spend</TableHead>
            <TableHead className="text-right">Results</TableHead>
            {!compact && (
              <TableHead className="hidden sm:table-cell text-right">Cost/Result</TableHead>
            )}
            <TableHead className="text-right">Trend</TableHead>
          </TableRow>
        </TableHeader>
        <TableBody>
          {campaigns.map((campaign) => (
            <TableRow key={campaign.id}>
              <TableCell>
                <Link
                  href={`/campaigns/${campaign.id}`}
                  className="font-medium hover:underline"
                >
                  {campaign.name}
                </Link>
              </TableCell>
              <TableCell>
                <CampaignStatusBadge status={campaign.status} />
              </TableCell>
              {!compact && (
                <TableCell className="hidden md:table-cell text-muted-foreground">
                  {objectiveLabel(campaign.objective)}
                </TableCell>
              )}
              <TableCell className="text-right tabular-nums">
                {formatCurrency(campaign.spend)}
              </TableCell>
              <TableCell className="text-right tabular-nums">{campaign.results}</TableCell>
              {!compact && (
                <TableCell className="hidden sm:table-cell text-right tabular-nums">
                  {formatCurrency(campaign.costPerResult)}
                </TableCell>
              )}
              <TableCell className="text-right">
                <div className="flex items-center justify-end gap-1">
                  <TrendIcon trend={campaign.trend} />
                  {campaign.trendPercent > 0 && (
                    <span className="text-xs text-muted-foreground">
                      {campaign.trendPercent}%
                    </span>
                  )}
                </div>
              </TableCell>
            </TableRow>
          ))}
        </TableBody>
      </Table>
    </div>
  );
}
