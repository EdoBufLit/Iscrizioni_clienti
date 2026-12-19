// API domain module: superAdminMembers. Generated from the Phase 4 api.ts surface without semantic changes.
import { AuthError, fetch, parseApiErrorDetail } from "./http";
import { correctMemberMembershipType } from "./members";

export type SuperAdminMemberDetail = {
  membership_type?: "annual" | "temporary" | null;
  can_correct_membership_type?: boolean;
  id: number;
  first_name: string;
  last_name: string;
  email: string | null;
  phone: string | null;
  fiscal_code: string | null;
  payment_method: string | null;
  status: string;
  workflow_status?: string | null;
  is_active?: boolean;
  deleted_at?: string | null;
  card_no: number | null;
  card_namespace?: string | null;
  card_number_label?: string | null;
  card_number?: number | null;
  card_year?: number | null;
  joined_at: string | null;
  member_type?: string | null;
  internal_notes?: string | null;
  is_manual?: boolean;
  organization?: {
    id: number;
    name: string;
    slug: string;
  } | null;
};

export type SuperAdminRegistryMember = {
  id: number;
  organization_id: number | null;
  organization_name: string | null;
  organization_slug: string | null;
  first_name: string;
  last_name: string;
  full_name: string;
  email: string | null;
  phone: string | null;
  fiscal_code: string | null;
  status: string;
  workflow_status?: string | null;
  is_active: boolean;
  card_no: number | null;
  card_namespace?: string | null;
  card_number_label?: string | null;
  card_year: number | null;
  joined_at: string | null;
};

export type SuperAdminMemberRegistryResponse = {
  items: SuperAdminRegistryMember[];
  total: number;
  kpis: {
    total: number;
    active: number;
    pending: number;
    expired: number;
    rejected: number;
  };
};

export async function fetchSuperAdminMemberDetail(
  memberId: number,
): Promise<SuperAdminMemberDetail> {
  const res = await fetch(`/api/super-admin/members/${memberId}`);
  if (res.status === 401) throw new AuthError("Not authenticated");
  if (res.status === 404) throw new Error("Socio non trovato");
  if (!res.ok) throw new Error("Errore nel caricamento del socio");
  return res.json();
}

export async function fetchSuperAdminMemberRegistry(params?: {
  orgId?: number;
  q?: string;
  status?: string;
  order?: string;
  limit?: number;
  offset?: number;
}): Promise<SuperAdminMemberRegistryResponse> {
  const sp = new URLSearchParams();
  if (params?.orgId != null) sp.set("org_id", String(params.orgId));
  if (params?.q) sp.set("q", params.q);
  if (params?.status) sp.set("status", params.status);
  if (params?.order) sp.set("order", params.order);
  if (params?.limit != null) sp.set("limit", String(params.limit));
  if (params?.offset != null) sp.set("offset", String(params.offset));
  const qs = sp.toString();
  const res = await fetch(`/api/super-admin/members${qs ? `?${qs}` : ""}`);
  if (res.status === 401) throw new AuthError("Not authenticated");
  if (!res.ok) throw new Error(await parseApiErrorDetail(res, "Errore nel caricamento del libro soci"));
  return res.json();
}

export const correctSuperAdminMemberMembershipType = (memberId: number) =>
  correctMemberMembershipType<SuperAdminMemberDetail>("super-admin", memberId);
