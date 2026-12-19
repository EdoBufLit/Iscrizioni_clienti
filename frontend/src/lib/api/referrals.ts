// API domain module: referrals. Generated from the Phase 4 api.ts surface without semantic changes.
import { AuthError, fetch, parseApiErrorDetail } from "./http";
import { withSwrCache } from "../swrCache";

export type OrgAdminReferralStats = {
  sent: number;
  approved: number;
  rewarded: number;
};

export type OrgAdminReferralListItem = {
  id: number;
  application_id: number;
  status: "pending" | "approved" | "rewarded";
  invite_status: "invited" | "completed_by_association" | "under_review" | "approved" | "rejected";
  wheel_enabled: boolean;
  created_at: string | null;
  approved_at: string | null;
  rewarded_at: string | null;
  wheel_spun_at: string | null;
  wheel_spun_by_org_admin_id: number | null;
  organization_name: string;
  applicant_email: string | null;
  reward_code: string | null;
  reward_title: string | null;
  reward_description: string | null;
  reward_delivery_timing: string | null;
  wheel_result: {
    code: string | null;
    title: string | null;
    description: string | null;
    delivery_timing: string | null;
  } | null;
};

export type OrgAdminReferralReward = {
  code: string | null;
  title: string | null;
  description: string | null;
  delivery_timing: string | null;
  rewarded_at: string | null;
};

export type OrgAdminReferralSummary = {
  referral_slug: string;
  referral_link: string;
  invite_route: string;
  stats: OrgAdminReferralStats;
  pending_reward_referrals: OrgAdminReferralListItem[];
  recent_referrals: OrgAdminReferralListItem[];
  latest_reward: OrgAdminReferralReward | null;
  reward_options: Array<{ code: string; title: string; delivery_timing: string }>;
};

export type OrgAdminReferralInvitesResponse = {
  items: OrgAdminReferralListItem[];
  page: number;
  page_size: number;
  total: number;
  total_pages: number;
};

export type OrgAdminReferralInviteResponse = {
  ok: boolean;
  application_id: number;
  status: string;
  invite_url: string;
  referral_id: number | null;
  invite_status?: "invited" | "completed_by_association" | "under_review" | "approved" | "rejected";
  wheel_enabled?: boolean;
};

export async function fetchOrgAdminReferralSummary(): Promise<OrgAdminReferralSummary> {
  return withSwrCache("org-admin:referral-summary", 30_000, async () => {
    const res = await fetch("/api/org-admin/referrals/summary");
    if (res.status === 401) throw new AuthError("Not authenticated");
    if (!res.ok) throw new Error(await parseApiErrorDetail(res, "Errore caricamento referral."));
    return res.json();
  });
}

export async function spinOrgAdminReferralReward(
  referralId: number,
): Promise<{
  ok: boolean;
  referral_id: number;
  status: "approved" | "rewarded";
  reward: OrgAdminReferralReward;
  wheel_result: {
    code: string | null;
    title: string | null;
    description: string | null;
    delivery_timing: string | null;
  } | null;
  wheel_spun_at: string | null;
  wheel_spun_by_org_admin_id: number | null;
  message: string;
  super_admin_note: string;
}> {
  const res = await fetch(`/api/org-admin/referrals/${referralId}/spin`, {
    method: "POST",
  });
  if (res.status === 401) throw new AuthError("Not authenticated");
  if (!res.ok) throw new Error(await parseApiErrorDetail(res, "Errore durante la ruota premi."));
  return res.json();
}

export async function fetchOrgAdminReferralInvites(
  params?: { page?: number; pageSize?: number; q?: string; status?: string },
): Promise<OrgAdminReferralInvitesResponse> {
  const sp = new URLSearchParams();
  sp.set("page", String(params?.page ?? 1));
  sp.set("page_size", String(params?.pageSize ?? 20));
  if (params?.q) sp.set("q", params.q);
  if (params?.status) sp.set("status", params.status);
  const query = sp.toString();
  const res = await fetch(`/api/org-admin/referrals/invites${query ? `?${query}` : ""}`);
  if (res.status === 401) throw new AuthError("Not authenticated");
  if (!res.ok) throw new Error(await parseApiErrorDetail(res, "Errore caricamento inviti."));
  return res.json();
}

export async function createOrgAdminReferralInvite(payload: {
  applicant_email: string;
  organization_name: string;
  notes?: string;
}): Promise<OrgAdminReferralInviteResponse> {
  const res = await fetch("/api/org-admin/referrals/invite", {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify(payload),
  });
  if (res.status === 401) throw new AuthError("Not authenticated");
  if (!res.ok) throw new Error(await parseApiErrorDetail(res, "Errore creazione invito."));
  return res.json();
}
