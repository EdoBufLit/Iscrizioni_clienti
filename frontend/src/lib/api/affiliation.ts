// API domain module: affiliation. Generated from the Phase 4 api.ts surface without semantic changes.
import { AuthError, fetch, parseApiErrorDetail } from "./http";

export type AffiliationDraftPerson = {
  id: number;
  role: string;
  full_name: string | null;
  email: string | null;
  phone: string | null;
  fiscal_code: string | null;
  created_at: string | null;
  updated_at: string | null;
};

export type AffiliationDraftDocument = {
  id: number;
  doc_type: string;
  filename: string | null;
  mime_type: string | null;
  size_bytes: number | null;
  status: string;
  review_notes: string | null;
  rejection_note: string | null;
  uploaded_at: string | null;
  reviewed_at: string | null;
  download_url: string;
};

export type AffiliationVideoJob = {
  id: number;
  application_id: number;
  mode: "review" | "payment_pending" | "approved";
  status: "queued" | "processing" | "done" | "failed";
  provider: string;
  output_url: string | null;
  error_text: string | null;
  requested_at: string | null;
  started_at: string | null;
  finished_at: string | null;
};

export type AffiliationReferral = {
  id: number;
  referrer_org_id: number;
  referrer_org_slug: string | null;
  referrer_org_name: string | null;
  status: "pending" | "approved" | "rewarded";
  wheel_enabled: boolean;
  created_at: string | null;
  approved_at: string | null;
  rewarded_at: string | null;
  wheel_spun_at: string | null;
  wheel_spun_by_org_admin_id: number | null;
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

export type AffiliationDraft = {
  id: number;
  public_token: string;
  status: string;
  docs_status: string;
  payment_method: string | null;
  payment_status: string;
  payment_amount_cents: number;
  organization_name: string | null;
  organization_legal_name: string | null;
  organization_slug_candidate: string | null;
  tax_code: string | null;
  vat_number: string | null;
  address_line1: string | null;
  address_line2: string | null;
  city: string | null;
  province: string | null;
  postal_code: string | null;
  country: string | null;
  applicant_full_name: string | null;
  applicant_email: string | null;
  applicant_phone: string | null;
  notes: string | null;
  manual_preferred_date: string | null;
  manual_preferred_time: string | null;
  manual_contact: string | null;
  submitted_at: string | null;
  reviewed_at: string | null;
  review_notes: string | null;
  approved_at: string | null;
  rejected_at: string | null;
  approved_org_id: number | null;
  activation_pending?: boolean;
  created_at: string | null;
  updated_at: string | null;
  required_document_types: string[];
  resume_url: string;
  payment_config: {
    stripe_enabled: boolean;
    fee_amount: number | null;
    fee_amount_cents: number | null;
    fee_currency: string;
    payment_enabled: boolean;
    bank_iban: string;
    bank_causale_prefix: string;
    cash_location: string;
    reference_code: string | null;
  };
  can_approve: boolean;
  latest_video_job: AffiliationVideoJob | null;
  welcome_video_url: string | null;
  welcome_video_ready: boolean;
  welcome_video_error: string | null;
  referral: AffiliationReferral | null;
  people: AffiliationDraftPerson[];
  documents: AffiliationDraftDocument[];
};

export type AffiliationSubmitResponse = {
  ok: boolean;
  status: string;
  payment_status: string;
  message: string;
  next_steps: string[];
  latest_video_job: AffiliationVideoJob | null;
  application: AffiliationDraft;
};

type AffiliationRequestOptions = {
  idempotencyKey?: string;
};

function buildAffiliationHeaders(
  options?: AffiliationRequestOptions,
  extra?: HeadersInit,
): HeadersInit {
  const headers = new Headers(extra);
  const idempotencyKey = options?.idempotencyKey?.trim();
  if (idempotencyKey) {
    headers.set("Idempotency-Key", idempotencyKey);
  }
  return headers;
}

export async function createAffiliationDraft(
  payload?: {
    applicant_email?: string;
    organization_name?: string;
    organization_legal_name?: string;
    tax_code?: string;
    vat_number?: string;
    referral_slug?: string;
  },
  options?: AffiliationRequestOptions,
): Promise<AffiliationDraft & { resume_url_absolute?: string }> {
  const res = await fetch("/api/affiliazione/draft", {
    method: "POST",
    headers: buildAffiliationHeaders(options, { "Content-Type": "application/json" }),
    body: JSON.stringify(payload ?? {}),
  });
  if (!res.ok) throw new Error(await parseApiErrorDetail(res, "Impossibile creare la bozza."));
  return res.json();
}

export async function fetchAffiliationDraft(
  token: string,
): Promise<AffiliationDraft> {
  const res = await fetch(`/api/affiliazione/draft/${encodeURIComponent(token)}`);
  if (res.status === 404) throw new Error("Bozza affiliazione non trovata");
  if (!res.ok) throw new Error(await parseApiErrorDetail(res, "Errore nel caricamento bozza."));
  return res.json();
}

export async function patchAffiliationDraft(
  token: string,
  payload: Partial<{
    organization_name: string | null;
    organization_legal_name: string | null;
    organization_slug_candidate: string | null;
    tax_code: string | null;
    vat_number: string | null;
    address_line1: string | null;
    address_line2: string | null;
    city: string | null;
    province: string | null;
    postal_code: string | null;
    country: string | null;
    applicant_full_name: string | null;
    applicant_email: string | null;
    applicant_phone: string | null;
    notes: string | null;
    payment_method: "stripe" | "bank_transfer" | "cash" | null;
    manual_preferred_date: string | null;
    manual_preferred_time: string | null;
    manual_contact: string | null;
  }>,
): Promise<AffiliationDraft> {
  const res = await fetch(`/api/affiliazione/draft/${encodeURIComponent(token)}`, {
    method: "PATCH",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify(payload),
  });
  if (!res.ok) throw new Error(await parseApiErrorDetail(res, "Errore salvataggio bozza."));
  return res.json();
}

export async function replaceAffiliationPeople(
  token: string,
  items: Array<{
    role: string;
    full_name?: string | null;
    email?: string | null;
    phone?: string | null;
    fiscal_code?: string | null;
  }>,
): Promise<AffiliationDraft> {
  const res = await fetch(`/api/affiliazione/draft/${encodeURIComponent(token)}/people`, {
    method: "PUT",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ items }),
  });
  if (!res.ok) throw new Error(await parseApiErrorDetail(res, "Errore salvataggio cariche."));
  return res.json();
}

export async function uploadAffiliationDocument(
  token: string,
  docType: string,
  file: File,
): Promise<{ ok: boolean; document: AffiliationDraftDocument; docs_status: string }> {
  const body = new FormData();
  body.append("doc_type", docType);
  body.append("file", file);
  const res = await fetch(`/api/affiliazione/draft/${encodeURIComponent(token)}/documents`, {
    method: "POST",
    body,
  });
  if (!res.ok) throw new Error(await parseApiErrorDetail(res, "Errore upload documento."));
  return res.json();
}

export async function createAffiliationStripeCheckout(
  token: string,
  options?: AffiliationRequestOptions,
): Promise<{ ok: boolean; checkout_url: string; session_id: string; payment_status: string }> {
  const res = await fetch(`/api/affiliazione/draft/${encodeURIComponent(token)}/stripe/checkout`, {
    method: "POST",
    headers: buildAffiliationHeaders(options),
  });
  if (!res.ok) throw new Error(await parseApiErrorDetail(res, "Errore creazione checkout Stripe."));
  return res.json();
}

export async function submitAffiliationDraft(
  token: string,
  options: AffiliationRequestOptions & { termsVersion: string; quotedFeeCents: number | null },
): Promise<AffiliationSubmitResponse> {
  const res = await fetch(`/api/affiliazione/draft/${encodeURIComponent(token)}/submit`, {
    method: "POST",
    headers: buildAffiliationHeaders(options, { "Content-Type": "application/json" }),
    body: JSON.stringify({ terms_version: options.termsVersion, quoted_fee_cents: options.quotedFeeCents }),
  });
  if (!res.ok) throw new Error(await parseApiErrorDetail(res, "Errore invio richiesta affiliazione."));
  return res.json();
}

export async function retryAffiliationWelcomeVideo(
  token: string,
  options?: AffiliationRequestOptions,
): Promise<{
  ok: boolean;
  status: "queued" | "ready";
  welcome_video_url: string | null;
  latest_video_job: AffiliationVideoJob | null;
  application: AffiliationDraft;
}> {
  const res = await fetch(`/api/affiliazione/draft/${encodeURIComponent(token)}/video/retry`, {
    method: "POST",
    headers: buildAffiliationHeaders(options),
  });
  if (!res.ok) {
    throw new Error(await parseApiErrorDetail(res, "Errore riavvio generazione video."));
  }
  return res.json();
}

export type SuperAdminAffiliationListItem = {
  id: number;
  public_token: string | null;
  organization_name: string | null;
  applicant_full_name?: string | null;
  applicant_email: string | null;
  status: string;
  docs_status: string;
  payment_method: string | null;
  payment_status: string;
  submitted_at: string | null;
  created_at: string | null;
  can_approve: boolean;
  activation_pending?: boolean;
  documents_approved?: number;
  documents_required?: number;
};

export type SuperAdminAffiliationsResponse = {
  items: SuperAdminAffiliationListItem[];
  page: number;
  page_size: number;
  total: number;
  total_pages: number;
  summary: {
    total: number;
    in_review: number;
    approved: number;
    rejected: number;
    payment_pending: number;
  };
};

export type SuperAdminAffiliationDetail = Omit<
  AffiliationDraft,
  "public_token" | "resume_url"
> & {
  public_token: string | null;
  resume_url: string | null;
  events: Array<Record<string, unknown>>;
  video_jobs: AffiliationVideoJob[];
};

export async function fetchSuperAdminAffiliations(
  params?: { page?: number; pageSize?: number; q?: string; status?: string; order?: "oldest" | "newest" },
): Promise<SuperAdminAffiliationsResponse> {
  const sp = new URLSearchParams();
  sp.set("page", String(params?.page ?? 1));
  sp.set("page_size", String(params?.pageSize ?? 20));
  if (params?.q) sp.set("q", params.q);
  if (params?.status) sp.set("status", params.status);
  if (params?.order) sp.set("order", params.order);
  const query = sp.toString();
  const res = await fetch(`/api/super-admin/affiliations${query ? `?${query}` : ""}`);
  if (res.status === 401) throw new AuthError("Not authenticated");
  if (res.status === 403) throw new Error("Accesso negato");
  if (!res.ok) throw new Error(await parseApiErrorDetail(res, "Errore caricamento affiliazioni."));
  return res.json();
}

export async function fetchSuperAdminAffiliationDetail(
  applicationId: number,
): Promise<SuperAdminAffiliationDetail> {
  const res = await fetch(`/api/super-admin/affiliations/${applicationId}`);
  if (res.status === 401) throw new AuthError("Not authenticated");
  if (res.status === 404) throw new Error("Affiliazione non trovata");
  if (!res.ok) throw new Error(await parseApiErrorDetail(res, "Errore dettaglio affiliazione."));
  return res.json();
}

export async function reviewSuperAdminAffiliationDocument(
  applicationId: number,
  documentId: number,
  payload: { status: "approved" | "rejected"; notes?: string | null },
): Promise<{ ok: boolean; docs_status: string; application_status: string; document: AffiliationDraftDocument }> {
  const res = await fetch(
    `/api/super-admin/affiliations/${applicationId}/documents/${documentId}/review`,
    {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify(payload),
    },
  );
  if (res.status === 401) throw new AuthError("Not authenticated");
  if (!res.ok) throw new Error(await parseApiErrorDetail(res, "Errore review documento."));
  return res.json();
}

export async function verifySuperAdminAffiliationPayment(
  applicationId: number,
  payload: { verified: boolean; notes?: string | null },
): Promise<{ ok: boolean; payment_status: string; can_approve: boolean; activation_pending: boolean }> {
  const res = await fetch(`/api/super-admin/affiliations/${applicationId}/payment/verify`, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify(payload),
  });
  if (res.status === 401) throw new AuthError("Not authenticated");
  if (!res.ok) throw new Error(await parseApiErrorDetail(res, "Errore verifica pagamento."));
  return res.json();
}

export async function requestChangesSuperAdminAffiliation(
  applicationId: number,
  notes: string,
): Promise<{ ok: boolean; status: string; docs_status: string }> {
  const res = await fetch(`/api/super-admin/affiliations/${applicationId}/request-changes`, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ notes }),
  });
  if (res.status === 401) throw new AuthError("Not authenticated");
  if (!res.ok) throw new Error(await parseApiErrorDetail(res, "Errore richiesta modifiche."));
  return res.json();
}

export async function approveSuperAdminAffiliation(
  applicationId: number,
  notes?: string,
): Promise<{ ok: boolean; status: string; approved_org_id: number; activation_pending: boolean; org_admin_id?: number; organization_slug?: string }> {
  const res = await fetch(`/api/super-admin/affiliations/${applicationId}/approve`, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ notes }),
  });
  if (res.status === 401) throw new AuthError("Not authenticated");
  if (!res.ok) throw new Error(await parseApiErrorDetail(res, "Errore approvazione affiliazione."));
  return res.json();
}

export async function activateSuperAdminAffiliation(applicationId: number): Promise<{ ok: boolean; activation_pending: boolean }> {
  const res = await fetch(`/api/super-admin/affiliations/${applicationId}/activate`, { method: "POST" });
  if (res.status === 401) throw new AuthError("Not authenticated");
  if (!res.ok) throw new Error(await parseApiErrorDetail(res, "Errore attivazione accesso."));
  return res.json();
}

export async function rejectSuperAdminAffiliation(
  applicationId: number,
  notes: string,
): Promise<{ ok: boolean; status: string }> {
  const res = await fetch(`/api/super-admin/affiliations/${applicationId}/reject`, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ notes }),
  });
  if (res.status === 401) throw new AuthError("Not authenticated");
  if (!res.ok) throw new Error(await parseApiErrorDetail(res, "Errore rifiuto affiliazione."));
  return res.json();
}

export async function deleteSuperAdminAffiliationDraft(
  applicationId: number,
): Promise<{ ok: boolean; deleted_id: number }> {
  const res = await fetch(`/api/super-admin/affiliations/${applicationId}`, {
    method: "DELETE",
  });
  if (res.status === 401) throw new AuthError("Not authenticated");
  if (!res.ok) throw new Error(await parseApiErrorDetail(res, "Errore eliminazione bozza."));
  return res.json();
}
