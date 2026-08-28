"use client";

import { useState } from "react";
import { CheckCircle2, Circle } from "lucide-react";
import { Card, CardContent, CardHeader, CardTitle, CardDescription } from "@/components/ui/card";
import { Input } from "@/components/ui/input";
import { Label } from "@/components/ui/label";
import { Separator } from "@/components/ui/separator";
import { workspace, metaConnection } from "@/lib/mock/assistant";
import { Badge } from "@/components/ui/badge";

export default function SettingsPage() {
  const [businessName, setBusinessName] = useState(workspace.businessName);
  const [timezone, setTimezone] = useState(workspace.timezone);
  const [compactMode, setCompactMode] = useState(false);

  return (
    <div className="mx-auto max-w-2xl space-y-6">
      <div className="space-y-1">
        <h1 className="text-2xl font-semibold tracking-tight">Settings</h1>
        <p className="text-muted-foreground">
          Manage your workspace and preferences.
        </p>
      </div>

      <Card>
        <CardHeader>
          <CardTitle className="text-base">Workspace</CardTitle>
          <CardDescription>Your business information</CardDescription>
        </CardHeader>
        <CardContent className="space-y-4">
          <div className="space-y-2">
            <Label htmlFor="business-name">Business name</Label>
            <Input
              id="business-name"
              value={businessName}
              onChange={(e) => setBusinessName(e.target.value)}
            />
          </div>
          <div className="space-y-2">
            <Label htmlFor="timezone">Timezone</Label>
            <Input
              id="timezone"
              value={timezone}
              onChange={(e) => setTimezone(e.target.value)}
            />
          </div>
        </CardContent>
      </Card>

      <Card>
        <CardHeader>
          <div className="flex items-center justify-between">
            <div>
              <CardTitle className="text-base">Meta connection</CardTitle>
              <CardDescription>Your connected Meta assets</CardDescription>
            </div>
            <Badge variant="default" className="gap-1">
              <CheckCircle2 className="h-3 w-3" />
              Connected
            </Badge>
          </div>
        </CardHeader>
        <CardContent className="space-y-3">
          {[
            { label: "Ad Account", value: metaConnection.adAccount },
            { label: "Facebook Page", value: metaConnection.facebookPage },
            { label: "Instagram Account", value: metaConnection.instagramAccount },
            { label: "Pixel / Dataset", value: metaConnection.pixel },
          ].map((item) => (
            <div key={item.label} className="flex items-center justify-between text-sm">
              <span className="text-muted-foreground">{item.label}</span>
              <span className="font-medium">{item.value}</span>
            </div>
          ))}
          <p className="text-xs text-muted-foreground pt-2">
            Meta OAuth is not implemented in this prototype. Connection status is simulated.
          </p>
        </CardContent>
      </Card>

      <Card>
        <CardHeader>
          <CardTitle className="text-base">Preferences</CardTitle>
          <CardDescription>Customize your experience</CardDescription>
        </CardHeader>
        <CardContent>
          <button
            type="button"
            onClick={() => setCompactMode(!compactMode)}
            className="flex w-full items-center justify-between text-sm"
            aria-pressed={compactMode}
          >
            <span>Compact mode</span>
            {compactMode ? (
              <CheckCircle2 className="h-4 w-4 text-primary" />
            ) : (
              <Circle className="h-4 w-4 text-muted-foreground" />
            )}
          </button>
          <Separator className="my-3" />
          <p className="text-xs text-muted-foreground">
            UI preferences are stored locally in this session only.
          </p>
        </CardContent>
      </Card>
    </div>
  );
}
