"use client";

import { useState } from "react";
import { Pencil } from "lucide-react";
import { Button } from "@/components/ui/button";
import { Input } from "@/components/ui/input";
import { Card, CardContent, CardHeader, CardTitle } from "@/components/ui/card";
import type { CampaignPlan } from "@/lib/types";

interface CampaignPlanCardProps {
  plan: CampaignPlan;
  onReview?: () => void;
  onEdit?: () => void;
  editable?: boolean;
}

const fields: (keyof CampaignPlan)[] = [
  "campaignName",
  "objective",
  "audience",
  "budget",
  "placements",
  "creative",
  "cta",
  "destination",
];

const fieldLabels: Record<keyof CampaignPlan, string> = {
  campaignName: "Campaign",
  objective: "Objective",
  audience: "Audience",
  budget: "Budget",
  placements: "Placements",
  creative: "Creative",
  cta: "CTA",
  destination: "Destination",
};

export function CampaignPlanCard({
  plan: initialPlan,
  onReview,
  onEdit,
  editable = true,
}: CampaignPlanCardProps) {
  const [plan, setPlan] = useState(initialPlan);
  const [isEditing, setIsEditing] = useState(false);

  const handleEdit = () => {
    setIsEditing(true);
    onEdit?.();
  };

  return (
    <Card className="text-left shadow-sm">
      <CardHeader className="pb-3">
        <CardTitle className="text-sm font-medium">Campaign Plan</CardTitle>
      </CardHeader>
      <CardContent className="space-y-3">
        {fields.map((field) => (
          <div key={field} className="grid grid-cols-3 gap-2 text-sm">
            <span className="text-muted-foreground">{fieldLabels[field]}</span>
            {isEditing && editable ? (
              <Input
                value={plan[field]}
                onChange={(e) => setPlan({ ...plan, [field]: e.target.value })}
                className="col-span-2 h-7 text-sm"
                aria-label={fieldLabels[field]}
              />
            ) : (
              <span className="col-span-2 font-medium">{plan[field]}</span>
            )}
          </div>
        ))}
        <div className="flex gap-2 pt-2">
          {editable && (
            <Button variant="outline" size="sm" onClick={handleEdit}>
              <Pencil className="mr-1.5 h-3.5 w-3.5" />
              Edit plan
            </Button>
          )}
          {onReview && (
            <Button size="sm" onClick={onReview}>
              Review
            </Button>
          )}
        </div>
      </CardContent>
    </Card>
  );
}
