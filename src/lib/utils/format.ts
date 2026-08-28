export function formatCurrency(amount: number): string {
  return `KSh ${amount.toLocaleString("en-KE")}`;
}

export function formatNumber(num: number): string {
  return num.toLocaleString("en-KE");
}

export function formatRoas(roas: number): string {
  return `${roas.toFixed(2)}x`;
}

export function formatAudienceSize(size: number): string {
  if (size >= 1_000_000) {
    return `${(size / 1_000_000).toFixed(1)}M`;
  }
  if (size >= 1_000) {
    return `${(size / 1_000).toFixed(0)}K`;
  }
  return size.toString();
}

export function getGreeting(): string {
  const hour = new Date().getHours();
  if (hour < 12) return "Good morning.";
  if (hour < 17) return "Good afternoon.";
  return "Good evening.";
}

export function objectiveLabel(objective: string): string {
  const labels: Record<string, string> = {
    lead_generation: "Lead Generation",
    conversions: "Conversions",
    traffic: "Traffic",
    awareness: "Awareness",
  };
  return labels[objective] ?? objective;
}
