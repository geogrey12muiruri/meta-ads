import type { AutomationRule } from "@/lib/types";

export const automationRules: AutomationRule[] = [
  {
    id: "auto-1",
    name: "Scale winners",
    condition: "ROAS > 3",
    action: "Increase budget by 15%",
    status: "active",
    lastTriggered: "2026-03-10",
  },
  {
    id: "auto-2",
    name: "Pause expensive leads",
    condition: "Cost per result > KSh 500",
    action: "Pause ad",
    status: "active",
    lastTriggered: "2026-03-08",
  },
  {
    id: "auto-3",
    name: "Creative fatigue alert",
    condition: "Creative fatigue detected",
    action: "Notify me",
    status: "active",
    lastTriggered: "2026-03-11",
  },
];
