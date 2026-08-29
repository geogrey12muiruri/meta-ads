"use client";

import { useCallback, useEffect, useState, Suspense } from "react";
import { useSearchParams } from "next/navigation";
import { CheckCircle2, Circle } from "lucide-react";
import { Card, CardContent, CardHeader, CardTitle, CardDescription } from "@/components/ui/card";
import { Input } from "@/components/ui/input";
import { Label } from "@/components/ui/label";
import { Separator } from "@/components/ui/separator";
import { workspace as mockWorkspace, metaConnection as mockMetaConnection } from "@/lib/mock/assistant";
import { Badge } from "@/components/ui/badge";
import { Button } from "@/components/ui/button";
import { useLiveData } from "@/hooks/useLiveData";
import { beginMetaOAuth, connectMetaFromEnv, fetchWorkspaceSettings } from "@/lib/data/live";
import { ApiError } from "@/lib/api/http";
import { apiBaseUrl } from "@/lib/api/config";

function SettingsContent() {
  const searchParams = useSearchParams();
  const [tick, setTick] = useState(0);
  const fetcher = useCallback(() => fetchWorkspaceSettings(), [tick]);
  const settings = useLiveData(fetcher, {
    workspace: mockWorkspace,
    connection: mockMetaConnection,
  });
  const { workspace, connection } = settings.data;

  const [businessName, setBusinessName] = useState(workspace.businessName);
  const [timezone, setTimezone] = useState(workspace.timezone);
  const [compactMode, setCompactMode] = useState(false);
  const [busy, setBusy] = useState<"oauth" | "env" | null>(null);
  const [notice, setNotice] = useState<string | null>(null);

  useEffect(() => {
    setBusinessName(workspace.businessName);
    setTimezone(workspace.timezone);
  }, [workspace.businessName, workspace.timezone]);

  useEffect(() => {
    const oauth = searchParams.get("oauth");
    if (oauth === "success") {
      setNotice("Meta connected successfully. You can now create campaigns from the assistant.");
      setTick((n) => n + 1);
    } else if (oauth === "error") {
      setNotice(searchParams.get("detail") || "Meta OAuth failed. Try connecting again.");
    }
  }, [searchParams]);

  const handleOAuth = async () => {
    setBusy("oauth");
    setNotice(null);
    try {
      window.location.href = await beginMetaOAuth();
    } catch (error) {
      setNotice(error instanceof ApiError ? error.message : "Could not start Meta OAuth");
      setBusy(null);
    }
  };

  const handleSyncEnv = async () => {
    setBusy("env");
    setNotice(null);
    try {
      const result = await connectMetaFromEnv();
      setNotice(
        result.connected
          ? "Meta connected from .env."
          : "Meta is still disconnected."
      );
      setTick((n) => n + 1);
    } catch (error) {
      setNotice(error instanceof ApiError ? error.message : "Could not sync Meta from .env");
    } finally {
      setBusy(null);
    }
  };

  return (
    <div className="mx-auto max-w-2xl space-y-6">
      <div className="space-y-1">
        <div className="flex items-center gap-2">
          <h1 className="text-2xl font-semibold tracking-tight">Settings</h1>
          {!settings.live && <Badge variant="secondary">Demo data</Badge>}
        </div>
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
            <Badge variant={connection.connected ? "default" : "secondary"} className="gap-1">
              {connection.connected ? (
                <CheckCircle2 className="h-3 w-3" />
              ) : (
                <Circle className="h-3 w-3" />
              )}
              {connection.connected ? "Connected" : "Not connected"}
            </Badge>
          </div>
        </CardHeader>
        <CardContent className="space-y-3">
          {[
            { label: "Ad Account", value: connection.adAccount },
            { label: "Facebook Page", value: connection.facebookPage },
            { label: "Instagram Account", value: connection.instagramAccount },
            { label: "Pixel / Dataset", value: connection.pixel },
            {
              label: "ads_management",
              value: connection.hasAdsManagement ? "Granted" : "Missing",
            },
            {
              label: "API backend",
              value: apiBaseUrl(),
            },
          ].map((item) => (
            <div key={item.label} className="flex items-center justify-between text-sm">
              <span className="text-muted-foreground">{item.label}</span>
              <span className="font-medium">{item.value}</span>
            </div>
          ))}
          <div className="flex flex-wrap gap-2 pt-2">
            <Button type="button" size="sm" onClick={handleOAuth} disabled={busy !== null}>
              {busy === "oauth" ? "Redirecting…" : "Connect with Facebook"}
            </Button>
            <Button
              type="button"
              size="sm"
              variant="outline"
              onClick={handleSyncEnv}
              disabled={busy !== null}
            >
              {busy === "env" ? "Syncing…" : "Sync token from .env"}
            </Button>
          </div>
          {notice && <p className="text-xs text-muted-foreground">{notice}</p>}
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

export default function SettingsPage() {
  return (
    <Suspense>
      <SettingsContent />
    </Suspense>
  );
}
