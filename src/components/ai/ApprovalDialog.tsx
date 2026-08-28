"use client";

import { useState } from "react";
import { CheckCircle2 } from "lucide-react";
import {
  Dialog,
  DialogContent,
  DialogDescription,
  DialogFooter,
  DialogHeader,
  DialogTitle,
} from "@/components/ui/dialog";
import { Button } from "@/components/ui/button";
import type { CampaignPlan } from "@/lib/types";

interface ApprovalDialogProps {
  open: boolean;
  onOpenChange: (open: boolean) => void;
  plan: CampaignPlan;
}

export function ApprovalDialog({ open, onOpenChange, plan }: ApprovalDialogProps) {
  const [published, setPublished] = useState(false);

  const handlePublish = () => {
    setPublished(true);
    setTimeout(() => {
      onOpenChange(false);
      setPublished(false);
    }, 2000);
  };

  return (
    <Dialog open={open} onOpenChange={onOpenChange}>
      <DialogContent className="sm:max-w-md">
        {published ? (
          <div className="flex flex-col items-center gap-3 py-6 text-center">
            <CheckCircle2 className="h-12 w-12 text-emerald-600" aria-hidden="true" />
            <DialogTitle>Campaign published!</DialogTitle>
            <DialogDescription>
              {plan.campaignName} is now live. This is a simulated action.
            </DialogDescription>
          </div>
        ) : (
          <>
            <DialogHeader>
              <DialogTitle>Ready to publish?</DialogTitle>
              <DialogDescription>
                Review the changes below before publishing.
              </DialogDescription>
            </DialogHeader>
            <div className="space-y-4 py-2">
              <div className="space-y-1">
                <p className="text-xs text-muted-foreground">Campaign</p>
                <p className="font-medium">{plan.campaignName}</p>
              </div>
              <div className="space-y-1">
                <p className="text-xs text-muted-foreground">Daily budget</p>
                <p className="font-medium">{plan.budget}</p>
              </div>
              <div className="space-y-1">
                <p className="text-xs text-muted-foreground">Changes</p>
                <ul className="space-y-1 text-sm">
                  <li>• Create campaign</li>
                  <li>• Create ad set</li>
                  <li>• Create ad</li>
                </ul>
              </div>
            </div>
            <DialogFooter>
              <Button variant="outline" onClick={() => onOpenChange(false)}>
                Cancel
              </Button>
              <Button onClick={handlePublish}>Publish</Button>
            </DialogFooter>
          </>
        )}
      </DialogContent>
    </Dialog>
  );
}
