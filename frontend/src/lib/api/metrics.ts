// API domain module: metrics. Generated from the Phase 4 api.ts surface without semantic changes.
import { AuthError, fetch } from "./http";
import { withSwrCache } from "../swrCache";

export type OrgAdminMetrics = {
  members_to_review_count?: number;
  expiring_members_count?: number;
  expired_members_count?: number;
  members_count: number;
  active_members_count?: number | null;
  cards_total: number | null;
  cards_used: number | null;
  cards_remaining: number | null;
  pending_requests_count: number | null;
  documents_pending_review?: number | null;
  members_pending_documents_review_count?: number | null;
  documents_rejected?: number | null;
};

export async function fetchOrgAdminMetrics(waitForRefresh = false): Promise<OrgAdminMetrics> {
  return withSwrCache("org-admin:metrics", 30_000, async () => {
      const res = await fetch("/api/org-admin/metrics");
      if (res.status === 401) throw new AuthError("Not authenticated");
      if (!res.ok) throw new Error("Failed to fetch metrics");
      return res.json();
  }, waitForRefresh);
}

export type MembershipTrendPeriodKey = "day" | "week" | "month";

export type MembershipTrendPeriod = {
  start: string;
  end: string;
  points: { label: string; count: number }[];
};

export type OrgAdminMembershipTrend = {
  periods: Record<MembershipTrendPeriodKey, MembershipTrendPeriod>;
};

export type OrgAdminAttendanceLeaderboard = {
  enabled: boolean;
  available_months: string[];
  entries: { member_id: number; name: string; total: number }[];
};

export type OrgAdminMemberAttendance = {
  enabled: boolean;
  total: number;
  months: { month: string; total: number }[];
};

async function fetchOrgAdminAnalytics<T>(path: string, signal?: AbortSignal): Promise<T> {
  const res = await fetch(`/api/org-admin/analytics/${path}`, { signal, cache: "no-store" });
  if (res.status === 401) throw new AuthError("Not authenticated");
  if (!res.ok) throw new Error("Statistiche non disponibili.");
  return res.json();
}

export function fetchOrgAdminMembershipTrend(signal?: AbortSignal) {
  return fetchOrgAdminAnalytics<OrgAdminMembershipTrend>("membership", signal);
}

export function fetchOrgAdminAttendanceLeaderboard(month: string, signal?: AbortSignal) {
  const query = month ? `?${new URLSearchParams({ month })}` : "";
  return fetchOrgAdminAnalytics<OrgAdminAttendanceLeaderboard>(`attendance${query}`, signal);
}

export function fetchOrgAdminMemberAttendance(memberId: number, signal?: AbortSignal) {
  return fetchOrgAdminAnalytics<OrgAdminMemberAttendance>(`attendance/members/${memberId}`, signal);
}
