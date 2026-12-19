// API domain module: membership. Generated from the Phase 4 api.ts surface without semantic changes.
import { AuthError, fetch, parseApiErrorDetail } from "./http";
import { quotesCacheKey } from "../dashboardCacheKeys";
import { withSwrCache } from "../swrCache";

export async function createMembershipPaymentCheckout(
  orgSlug: string,
  data: {
    first_name: string;
    last_name: string;
    birth_date: string;
    birth_place: string;
    birth_place_code: string;
    birth_place_foreign?: boolean;
    gender: "M" | "F";
    email: string;
    phone: string;
    fiscal_code: string;
    password?: string;
    accept_statute: boolean;
    accepted_statute_version: string | null;
    accept_privacy: boolean;
    marketing_email_consent?: boolean;
    membership_type?: "annual" | "temporary";
    id_document?: File | null;
  },
): Promise<{ payment_id: number; hosted_checkout_url: string } | { status: "renewal_verification_required"; email_status: string } | ({ status: "renewal_requested" } & MemberRenewalResponse)> {
  const body = new FormData();
  body.append("first_name", data.first_name);
  body.append("last_name", data.last_name);
  body.append("birth_date", data.birth_date);
  body.append("birth_place", data.birth_place);
  body.append("birth_place_code", data.birth_place_code);
  body.append("birth_place_foreign", String(Boolean(data.birth_place_foreign)));
  body.append("gender", data.gender);
  body.append("email", data.email);
  body.append("phone", data.phone);
  body.append("fiscal_code", data.fiscal_code);
  if (data.password) body.append("password", data.password);
  body.append("accept_statute", String(data.accept_statute));
  if (data.accepted_statute_version) {
    body.append("accepted_statute_version", data.accepted_statute_version);
  }
  body.append("accept_privacy", String(data.accept_privacy));
  body.append("marketing_email_consent", String(Boolean(data.marketing_email_consent)));
  if (data.membership_type) body.append("membership_type", data.membership_type);
  if (data.id_document) {
    body.append("id_document", data.id_document);
  }

  let res: Response;
  try {
    res = await fetch(
      `/api/public/orgs/${encodeURIComponent(orgSlug)}/membership-payment/create-checkout`,
      {
        method: "POST",
        body,
      },
    );
  } catch {
    throw new Error(
      "Connessione interrotta durante la creazione del pagamento. I dati non sono stati inviati: controlla la rete e riprova da questo riepilogo.",
    );
  }
  if (res.status === 404) throw new Error("Associazione non trovata.");
  if (!res.ok) {
    const payload = await res.json().catch(() => null);
    throw new Error(payload?.detail ?? "Errore durante la creazione del checkout.");
  }
  return res.json();
}

export type MembershipPaymentStatusResponse = {
  payment_status: string;
  is_paid: boolean;
  card_status: string;
  message: string;
  can_retry: boolean;
  org_slug?: string | null;
  active_card_page_url?: string | null;
  card_verification_token?: string | null;
  card_verification_url?: string | null;
  card_download_url?: string | null;
  card_wallet_apple_url?: string | null;
  card_wallet_google_url?: string | null;
};

export async function fetchMembershipPaymentStatus(
  paymentId: number,
): Promise<MembershipPaymentStatusResponse> {
  const res = await fetch(`/api/public/membership-payments/${paymentId}/status`);
  if (res.status === 404) throw new Error("Pagamento non trovato.");
  if (!res.ok) {
    const payload = await res.json().catch(() => null);
    throw new Error(payload?.detail ?? "Errore nel recupero dello stato pagamento.");
  }
  return res.json();
}

// ── Annual renewals and Quote Center ───────────────────────────────────────

export type AnnualTermPayment = {
  id: number;
  status: string;
  source: string;
  amount: number;
  currency: string;
  confirmed_at: string | null;
  hosted_checkout_url?: string | null;
};

export type AnnualMembershipTerm = {
  id: number;
  membership_year: number;
  starts_on: string;
  valid_through: string;
  status: string;
  fee_amount: number;
  currency: string;
  card_no: number | null;
  card_namespace?: string | null;
  card_number_label?: string | null;
  card_year: number | null;
  issued_at: string | null;
  payment: AnnualTermPayment | null;
};

export type MemberMembershipResponse = {
  current: AnnualMembershipTerm | null;
  renewal: AnnualMembershipTerm | null;
  renewal_opens_on: string | null;
  can_renew: boolean;
  renewal_year?: number | null;
  renewal_checkout_available?: boolean;
  is_account_only: boolean;
};

export type MemberRenewalResponse = {
  ok: boolean;
  action: string;
  checkout_required: boolean;
  term: AnnualMembershipTerm;
};

export async function fetchMemberMembership(): Promise<MemberMembershipResponse> {
  return withSwrCache("member:membership", 30_000, async () => {
    const res = await fetch("/api/member/membership");
    if (res.status === 401) throw new AuthError("Not authenticated");
    if (!res.ok) throw new Error(await parseApiErrorDetail(res, "Impossibile caricare il rinnovo"));
    return res.json();
  });
}

export async function requestMemberRenewal(): Promise<MemberRenewalResponse> {
  const res = await fetch("/api/member/renewals", { method: "POST" });
  if (res.status === 401) throw new AuthError("Not authenticated");
  if (!res.ok) throw new Error(await parseApiErrorDetail(res, "Impossibile richiedere il rinnovo"));
  return res.json();
}

export async function createMemberRenewalCheckout(
  termId: number,
): Promise<{ payment_id: number; hosted_checkout_url: string }> {
  const res = await fetch(`/api/member/renewals/${termId}/checkout`, { method: "POST" });
  if (res.status === 401) throw new AuthError("Not authenticated");
  if (!res.ok) throw new Error(await parseApiErrorDetail(res, "Impossibile avviare il pagamento"));
  return res.json();
}

export type QuoteCenterRow = {
  member_id: number;
  first_name: string | null;
  last_name: string | null;
  email: string | null;
  source_term_id: number | null;
  renewal_term_id: number | null;
  membership_year: number;
  previous_valid_through: string | null;
  renewal_status: string;
  renewed: boolean;
  fee_amount: number;
  can_confirm_without_payment: boolean;
  currency: string;
  payment_state: "paid" | "pending" | "partial" | "unpaid" | "not_required";
  accounting_balance?: { expected_cents: number; paid_cents: number; outstanding_cents: number; currency: string };
  payment: AnnualTermPayment | null;
  new_card_no: number | null;
  new_card_year: number | null;
};

export type QuoteCenterResponse = {
  year: number;
  renewals_available?: boolean;
  renewal_opens_on?: string | null;
  kpis: {
    due: number;
    renewed: number;
    payment_pending: number;
    unpaid: number;
    paid_waiting_card: number;
    approved_waiting_card: number;
    theoretical_total: number;
    collected_total: number;
    outstanding_total: number;
    currency: string;
  };
  items: QuoteCenterRow[];
  total: number;
};

export async function fetchOrgAdminQuotes(input: {
  year: number;
  memberId?: number;
  status?: string;
  q?: string;
  limit?: number;
  offset?: number;
}): Promise<QuoteCenterResponse> {
  const params = new URLSearchParams({ year: String(input.year) });
  if (input.memberId != null) params.set("member_id", String(input.memberId));
  if (input.status) params.set("status", input.status);
  if (input.q) params.set("q", input.q);
  if (input.limit != null) params.set("limit", String(input.limit));
  if (input.offset != null) params.set("offset", String(input.offset));
  return withSwrCache(quotesCacheKey(input), 30_000, async () => {
    const res = await fetch(`/api/org-admin/quotes?${params.toString()}`);
    if (res.status === 401) throw new AuthError("Not authenticated");
    if (!res.ok) throw new Error(await parseApiErrorDetail(res, "Impossibile caricare quote e rinnovi"));
    return res.json();
  });
}

export async function recordOrgAdminRenewalPayment(
  memberId: number,
  payload: {
    membership_year: number;
    amount: number;
    method: string;
    paid_at: string;
    notes?: string;
  },
): Promise<{ ok: boolean; card_assigned: boolean; term: AnnualMembershipTerm }> {
  const res = await fetch(`/api/org-admin/quotes/members/${memberId}/payments/manual`, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify(payload),
  });
  if (res.status === 401) throw new AuthError("Not authenticated");
  if (!res.ok) throw new Error(await parseApiErrorDetail(res, "Impossibile registrare il pagamento"));
  return res.json();
}

export async function confirmOrgAdminRenewal(
  memberId: number,
  membershipYear: number,
): Promise<{ ok: boolean; card_assigned: boolean; term: AnnualMembershipTerm }> {
  const res = await fetch(`/api/org-admin/quotes/members/${memberId}/confirm`, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ membership_year: membershipYear }),
  });
  if (res.status === 401) throw new AuthError("Not authenticated");
  if (!res.ok) throw new Error(await parseApiErrorDetail(res, "Impossibile confermare il rinnovo"));
  return res.json();
}

export async function sendOrgAdminRenewalReminders(
  membershipYear: number,
  memberIds: number[] = [],
): Promise<{ ok: boolean; queued_count: number }> {
  const res = await fetch("/api/org-admin/quotes/reminders", {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ membership_year: membershipYear, member_ids: memberIds }),
  });
  if (res.status === 401) throw new AuthError("Not authenticated");
  if (!res.ok) throw new Error(await parseApiErrorDetail(res, "Impossibile inviare i promemoria"));
  return res.json();
}
