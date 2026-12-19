// API domain module: members. Generated from the Phase 4 api.ts surface without semantic changes.
import { AuthError, fetch, parseApiErrorDetail } from "./http";
import { membersCacheKey } from "../dashboardCacheKeys";
import { withSwrCache } from "../swrCache";

export type OrgAdminMember = {
  id: number;
  name: string;
  search_match?: "exact" | "similar";
  email: string | null;
  status: string | null;
  workflow_status?: string | null;
  is_active: boolean;
  deleted_at: string | null;
  card_no: number | null;
  card_namespace?: string | null;
  card_number_label?: string | null;
  card_number: number | null;
  card_year?: number | null;
  membership_type?: "annual" | "temporary" | null;
  membership_type_label?: string | null;
  valid_from?: string | null;
  valid_until?: string | null;
  membership_fee_snapshot?: number | null;
  joined_at: string | null;
  created_at?: string | null;
  docs_count: number;
  document_status?: string | null;
  is_paid?: boolean;
  last_payment_at?: string | null;
  has_access?: boolean;
  is_manual?: boolean;
  signup_source?: string | null;
  external_customer_id?: string | null;
};

export type OrgAdminMembersResponse = {
  items: OrgAdminMember[];
  total: number;
  summary?: {
    total_theoretical_membership_fees: number;
    issued_members_count: number;
  };
};

export type CreateOrgAdminMemberInput = {
  first_name: string;
  last_name: string;
  email?: string;
  phone?: string;
  fiscal_code?: string;
  payment_method?: "CASH" | "BONIFICO";
  joined_at?: string;
  member_type?: string;
  membership_type?: "annual" | "temporary";
  membership_fee_snapshot?: number | null;
  internal_notes?: string;
  is_manual?: boolean;
  send_access_email?: boolean;
};

export type OrgAdminMemberCreated = {
  id: number;
  first_name: string;
  last_name: string;
  email: string | null;
  phone: string | null;
  fiscal_code: string | null;
  signup_source?: string | null;
  external_customer_id?: string | null;
  payment_method?: string | null;
  status: string | null;
  joined_at: string | null;
  member_type: string | null;
  membership_type?: "annual" | "temporary" | null;
  membership_type_label?: string | null;
  valid_from?: string | null;
  valid_until?: string | null;
  membership_fee_snapshot?: number | null;
  internal_notes: string | null;
  is_manual: boolean;
  email_sent: boolean;
  email_status?: string;
  registration_email_status?: string;
};

export type OrgAdminMemberDocument = {
  id: number;
  type: string;
  filename: string;
  mime_type?: string;
  size_bytes?: number;
  download_url?: string;
  uploaded_at: string;
  status: string;
  review_notes?: string;
  rejection_note?: string | null;
  reviewed_at?: string;
  replaces_document_id?: number | null;
};

export type OrgAdminMemberPayment = {
  id: number;
  amount_cents: number;
  amount: number;
  method: string;
  paid_at: string | null;
  notes?: string | null;
  created_at?: string | null;
};

export type OrgAdminMembershipPayment = {
  id: number;
  provider: string;
  source: string;
  status: string;
  payment_reason?: string | null;
  amount: number | null;
  currency: string | null;
  checkout_reference?: string | null;
  sumup_checkout_id?: string | null;
  hosted_checkout_url?: string | null;
  confirmed_at?: string | null;
  created_at?: string | null;
  updated_at?: string | null;
  notes?: string | null;
};

export type OrgAdminMemberActivity = {
  id: number;
  action: string;
  created_at: string | null;
  actor_admin_id?: number | null;
  actor_admin_email?: string | null;
  actor_member_id?: number | null;
  actor_member_name?: string | null;
  actor_role?: string | null;
  entity_type?: string | null;
  entity_id?: number | null;
  metadata?: Record<string, unknown> | null;
};

export type OrgAdminMemberDetail = {
  can_correct_membership_type?: boolean;
  id: number;
  first_name: string;
  last_name: string;
  email: string | null;
  phone: string | null;
  signup_source?: string | null;
  birth_date?: string | null;
  birth_place?: string | null;
  birth_place_code?: string | null;
  fiscal_code: string | null;
  payment_method?: string | null;
  payment_required?: boolean;
  payment_status?: string | null;
  payment_completed_at?: string | null;
  card_is_paid?: boolean;
  card_paid_at?: string | null;
  card_payment_status?: string | null;
  status: string;
  workflow_status?: string | null;
  is_active: boolean;
  deleted_at?: string | null;
  card_no?: number | null;
  card_namespace?: string | null;
  card_number_label?: string | null;
  card_number?: number | null;
  card_year?: number | null;
  card_design_variant?: string | null;
  membership_type?: "annual" | "temporary" | null;
  membership_type_label?: string | null;
  valid_from?: string | null;
  valid_until?: string | null;
  membership_fee_snapshot?: number | null;
  card_token?: string | null;
  card_verification_url?: string | null;
  joined_at?: string | null;
  member_type?: string | null;
  internal_notes?: string | null;
  is_manual?: boolean;
  has_access?: boolean;
  last_access_email_at?: string | null;
  document_status?: string;
  documents: OrgAdminMemberDocument[];
  payments?: OrgAdminMemberPayment[];
  membership_payments?: OrgAdminMembershipPayment[];
  activities?: OrgAdminMemberActivity[];
  decision_notes?: string | null;
  decision_at?: string | null;
  decision_by_admin_id?: number | null;
};

export type UpdateOrgAdminMemberProfileInput = {
  first_name: string;
  last_name: string;
  email?: string | null;
  phone?: string | null;
  birth_date?: string | null;
  birth_place?: string | null;
  birth_place_code?: string | null;
  fiscal_code?: string | null;
  membership_type?: "annual" | "temporary";
  membership_fee_snapshot?: number | null;
  internal_notes?: string | null;
};

export type MemberImportRow = {
  id: number;
  row_number: number;
  status: "valid" | "invalid" | "imported" | "skipped" | "rolled_back";
  errors: Array<{ field: string; code: string; message: string }>;
  member_id: number | null;
  preview: {
    first_name?: string | null;
    last_name?: string | null;
    email?: string | null;
    fiscal_code?: string | null;
  };
};

export type MemberImportBatch = {
  id: number;
  status: "previewed" | "committed" | "rolled_back";
  total_rows: number;
  valid_rows: number;
  error_rows: number;
  imported_rows: number;
  activation_mode: "pending" | "active" | null;
  commit_policy: "all_or_nothing" | "valid_only" | null;
  created_at: string | null;
  committed_at: string | null;
  rolled_back_at: string | null;
  rows?: MemberImportRow[];
  rows_truncated?: boolean;
};

export async function fetchOrgAdminMembers(params?: {
  q?: string;
  status?: string;
  access?: string;
  source?: string;
  docs?: string;
  order?: string;
  limit?: number;
  offset?: number;
  include_summary?: boolean;
}): Promise<OrgAdminMembersResponse> {
  const sp = new URLSearchParams();
  if (params?.q) sp.set("q", params.q);
  if (params?.status) sp.set("status", params.status);
  if (params?.access) sp.set("access", params.access);
  if (params?.source) sp.set("source", params.source);
  if (params?.docs) sp.set("docs", params.docs);
  if (params?.order) sp.set("order", params.order);
  if (params?.limit != null) sp.set("limit", String(params.limit));
  if (params?.offset != null) sp.set("offset", String(params.offset));
  if (params?.include_summary !== true) sp.set("include_summary", "false");
  const qs = sp.toString();
  return withSwrCache(membersCacheKey(params ?? {}), 30_000, async () => {
    const res = await fetch(`/api/org-admin/members${qs ? `?${qs}` : ""}`);
    if (res.status === 401) throw new AuthError("Not authenticated");
    if (!res.ok) throw new Error("Failed to fetch members");
    return res.json();
  });
}

export async function createOrgAdminMember(
  data: CreateOrgAdminMemberInput,
): Promise<OrgAdminMemberCreated> {
  const res = await fetch("/api/org-admin/members", {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify(data),
  });
  if (res.status === 401) throw new AuthError("Not authenticated");
  if (res.status === 400 || res.status === 422) {
    throw new Error(await parseApiErrorDetail(res, "Dati non validi. Controlla nome, cognome e indirizzo email."));
  }
  if (!res.ok) throw new Error("Errore nella creazione del socio");
  return res.json();
}

export async function sendOrgAdminMemberOnboarding(memberId: number): Promise<{ ok: boolean; email_status: string; registration_email_status?: string }> {
  const res = await fetch(`/api/org-admin/members/${memberId}/send-onboarding`, { method: "POST" });
  if (res.status === 401) throw new AuthError("Not authenticated");
  if (!res.ok) throw new Error(await parseApiErrorDetail(res, "Impossibile accodare l'invito al completamento dell'iscrizione."));
  return res.json();
}

export async function fetchOrgAdminMemberDetail(
  memberId: number,
): Promise<OrgAdminMemberDetail> {
  const res = await fetch(`/api/org-admin/members/${memberId}`);
  if (res.status === 401) throw new AuthError("Not authenticated");
  if (res.status === 404) throw new Error("Socio non trovato");
  if (!res.ok) throw new Error(await parseApiErrorDetail(res, "Errore nel caricamento del socio"));
  return res.json();
}

export async function updateOrgAdminMemberProfile(
  memberId: number,
  payload: UpdateOrgAdminMemberProfileInput,
): Promise<OrgAdminMemberDetail> {
  const res = await fetch(`/api/org-admin/members/${memberId}/profile`, {
    method: "PATCH",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify(payload),
  });
  if (res.status === 401) throw new AuthError("Not authenticated");
  if (res.status === 404) throw new Error("Socio non trovato");
  if (res.status === 409) throw new Error(await parseApiErrorDetail(res, "Operazione bloccata"));
  if (res.status === 422) throw new Error(await parseApiErrorDetail(res, "Dati anagrafici non validi"));
  if (!res.ok) throw new Error(await parseApiErrorDetail(res, "Errore salvataggio anagrafica"));
  return res.json();
}

export async function correctMemberMembershipType<T>(scope: "org-admin" | "super-admin", memberId: number): Promise<T> {
  const res = await fetch(`/api/${scope}/members/${memberId}/membership-type`, {
    method: "PATCH", headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ membership_type: "annual" }),
  });
  if (res.status === 401) throw new AuthError("Sessione scaduta. Accedi nuovamente.");
  if (!res.ok) throw new Error(await parseApiErrorDetail(res, "Impossibile correggere il tipo tessera."));
  return res.json();
}

export const correctOrgAdminMemberMembershipType = (memberId: number) =>
  correctMemberMembershipType<OrgAdminMemberDetail>("org-admin", memberId);

export async function sendOrgAdminMemberCardEmail(
  memberId: number,
): Promise<{ ok: boolean; queued: boolean; outbox_id?: string | null }> {
  const res = await fetch(`/api/org-admin/members/${memberId}/card-email`, {
    method: "POST",
  });
  if (res.status === 401) throw new AuthError("Not authenticated");
  if (res.status === 404) throw new Error("Socio non trovato");
  if (res.status === 409 || res.status === 400) {
    throw new Error(await parseApiErrorDetail(res, "Invio tessera non disponibile"));
  }
  if (!res.ok) throw new Error(await parseApiErrorDetail(res, "Errore invio tessera"));
  return res.json();
}

export type ManualPaymentInput = {
  amount: number;
  method: string;
  paid_at: string;
  notes?: string;
};

export type ManualPaymentResult = {
  ok: boolean;
  payment: {
    id: number;
    amount_cents: number;
    amount: number;
    method: string;
    paid_at: string | null;
    notes?: string | null;
  };
  member_status: string | null;
  card_assigned: boolean;
  membership_payment?: {
    id: number;
    status: string;
    source: string;
    amount: number;
    currency: string;
    payment_reason?: string | null;
    confirmed_at?: string | null;
    notes?: string | null;
  };
};

export async function createManualPayment(
  memberId: number,
  payload: ManualPaymentInput,
): Promise<ManualPaymentResult> {
  const res = await fetch(`/api/org-admin/members/${memberId}/payments/manual`, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify(payload),
  });
  if (res.status === 401) throw new AuthError("Not authenticated");
  if (res.status === 400) {
    const data = await res.json().catch(() => null);
    throw new Error(data?.detail ?? "Dati non validi");
  }
  if (res.status === 403) throw new Error("Permesso negato");
  if (res.status === 404) throw new Error("Socio non trovato");
  if (!res.ok) throw new Error("Errore durante il salvataggio del pagamento");
  return res.json();
}

export async function previewOrgAdminMemberImport(file: File): Promise<MemberImportBatch> {
  const form = new FormData();
  form.append("upload", file);
  const res = await fetch("/api/org-admin/members/imports/preview", {
    method: "POST",
    body: form,
  });
  if (res.status === 401) throw new AuthError("Not authenticated");
  if (!res.ok) throw new Error(await parseApiErrorDetail(res, "Anteprima non disponibile"));
  return res.json();
}

export async function commitOrgAdminMemberImport(
  batchId: number,
  payload: {
    policy: "all_or_nothing" | "valid_only";
    activation_mode: "pending" | "active";
    confirmation: string;
  },
): Promise<MemberImportBatch> {
  const res = await fetch(`/api/org-admin/members/imports/${batchId}/commit`, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify(payload),
  });
  if (!res.ok) throw new Error(await parseApiErrorDetail(res, "Importazione non riuscita"));
  const data = await res.json();
  return data.batch;
}

export async function rollbackOrgAdminMemberImport(batchId: number): Promise<MemberImportBatch> {
  const res = await fetch(`/api/org-admin/members/imports/${batchId}/rollback`, { method: "POST" });
  if (!res.ok) throw new Error(await parseApiErrorDetail(res, "Annullamento non riuscito"));
  const data = await res.json();
  return data.batch;
}
