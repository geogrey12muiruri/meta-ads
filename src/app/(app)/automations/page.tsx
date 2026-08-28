"use client";

import { useState } from "react";
import { Sparkles } from "lucide-react";
import { AutomationRuleCard } from "@/components/automations/AutomationRuleCard";
import { automationRules as initialRules } from "@/lib/mock/automations";
import type { AutomationRule } from "@/lib/types";
import { Input } from "@/components/ui/input";
import { Button } from "@/components/ui/button";
import { EmptyState } from "@/components/shared/EmptyState";
import { Zap } from "lucide-react";

export default function AutomationsPage() {
  const [rules, setRules] = useState<AutomationRule[]>(initialRules);
  const [ruleInput, setRuleInput] = useState("");
  const [parsedRule, setParsedRule] = useState<{ condition: string; action: string } | null>(null);

  const handleParse = () => {
    if (!ruleInput.trim()) return;
    const lower = ruleInput.toLowerCase();
    if (lower.includes("cost per lead") || lower.includes("cost per result")) {
      setParsedRule({
        condition: "Cost per lead > KSh 500",
        action: "Pause ad",
      });
    } else if (lower.includes("roas")) {
      setParsedRule({
        condition: "ROAS > 3",
        action: "Increase budget by 15%",
      });
    } else {
      setParsedRule({
        condition: ruleInput,
        action: "Notify me",
      });
    }
  };

  const handleCreate = () => {
    if (!parsedRule) return;
    const newRule: AutomationRule = {
      id: `auto-${Date.now()}`,
      name: "Custom rule",
      condition: parsedRule.condition,
      action: parsedRule.action,
      status: "active",
    };
    setRules((prev) => [newRule, ...prev]);
    setRuleInput("");
    setParsedRule(null);
  };

  return (
    <div className="mx-auto max-w-6xl space-y-6">
      <div className="space-y-1">
        <h1 className="text-2xl font-semibold tracking-tight">Automations</h1>
        <p className="text-muted-foreground">
          Set rules to automatically manage your advertising.
        </p>
      </div>

      <div className="rounded-xl border bg-card p-4 space-y-3">
        <div className="flex items-center gap-2">
          <Sparkles className="h-4 w-4 text-primary" />
          <span className="text-sm font-medium">Create automation with AI</span>
        </div>
        <Input
          value={ruleInput}
          onChange={(e) => setRuleInput(e.target.value)}
          placeholder='e.g. "Pause an ad when cost per lead exceeds KSh 500"'
          aria-label="Automation rule description"
          onKeyDown={(e) => e.key === "Enter" && handleParse()}
        />
        <Button onClick={handleParse} disabled={!ruleInput.trim()} size="sm">
          Parse rule
        </Button>
        {parsedRule && (
          <div className="space-y-3 border-t pt-3">
            <div className="rounded-lg border bg-muted/30 p-3 font-mono text-xs space-y-2">
              <div>
                <span className="text-muted-foreground uppercase tracking-wide">When</span>
                <p className="mt-0.5 font-medium font-sans">{parsedRule.condition}</p>
              </div>
              <div>
                <span className="text-muted-foreground uppercase tracking-wide">Then</span>
                <p className="mt-0.5 font-medium font-sans">{parsedRule.action}</p>
              </div>
            </div>
            <Button onClick={handleCreate} size="sm">
              Create automation
            </Button>
          </div>
        )}
      </div>

      {rules.length > 0 ? (
        <div className="grid gap-4 sm:grid-cols-2 lg:grid-cols-3">
          {rules.map((rule) => (
            <AutomationRuleCard key={rule.id} rule={rule} />
          ))}
        </div>
      ) : (
        <EmptyState
          icon={<Zap className="h-6 w-6 text-muted-foreground" />}
          title="No automations yet"
          description="Create your first automation rule to automatically manage your ads."
        />
      )}
    </div>
  );
}
