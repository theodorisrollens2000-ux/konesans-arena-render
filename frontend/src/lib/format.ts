export type BadgeVariant = "default" | "gold" | "success" | "live" | "muted";

export function formatShortDate(value?: string | null, includeWeekday = false) {
  if (!value) return "--";
  return new Intl.DateTimeFormat("ht-HT", {
    ...(includeWeekday ? { weekday: "short" as const } : {}),
    day: "2-digit",
    month: "short",
    hour: "2-digit",
    minute: "2-digit",
  }).format(new Date(value));
}

export function matchStatusVariant(status: string): BadgeVariant {
  if (status === "in_progress") return "live";
  if (status === "completed") return "success";
  if (status === "pending" || status === "ready") return "gold";
  return "muted";
}

export function participantStatusVariant(status: string): BadgeVariant {
  if (status === "approved") return "success";
  if (status === "pending") return "gold";
  if (status === "rejected" || status === "banned" || status === "expired") return "live";
  return "muted";
}

export function tournamentStatusVariant(status: string): BadgeVariant {
  if (status === "open") return "success";
  if (status === "in_progress" || status === "live") return "live";
  if (status === "completed" || status === "closed") return "muted";
  return "gold";
}
