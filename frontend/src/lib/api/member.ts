// API domain module: member. Generated from the Phase 4 api.ts surface without semantic changes.
import { AuthError, downloadAuthenticatedFile, fetch, parseApiErrorDetail } from "./http";
import { withSwrCache } from "../swrCache";

export type MemberProfile = {
  id: number;
  account?: { id: number; email: string | null } | null;
  first_name: string;
  last_name: string;
  email: string;
  phone: string | null;
  fiscal_code: string | null;
  signup_source?: string | null;
  external_customer_id?: string | null;
  payment_method?: string | null;
  status: string;
  card_no: number | null;
  card_namespace?: string | null;
  card_number_label?: string | null;
  card_status?: string | null;
  card_year?: number | null;
  card_design_variant?: string | null;
  membership_type?: "annual" | "temporary" | null;
  membership_type_label?: string | null;
  valid_until?: string | null;
  card_verification_url?: string | null;
  apple_wallet_available?: boolean;
  card?: {
    number: number | null;
    number_label?: string | null;
    status: string | null;
    year: number | null;
    card_design_variant?: string | null;
    verification_url: string | null;
    membership_type?: "annual" | "temporary" | null;
    valid_until?: string | null;
  } | null;
  joined_at: string | null;
  organization: {
    id: number;
    name: string;
    slug: string;
    club_display_name?: string | null;
    card_logo_url?: string | null;
  } | null;
};

export type GoogleWalletSaveLinkResponse = {
  url: string;
  classId: string;
  objectId: string;
};

export async function createMemberGoogleWalletSaveLink(): Promise<GoogleWalletSaveLinkResponse> {
  const res = await fetch("/api/me/wallet/google/save-link", {
    method: "POST",
  });
  if (res.status === 401) throw new AuthError("Not authenticated");
  const payload = await res.json().catch(() => null);
  if (!res.ok) {
    throw new Error(
      payload?.detail ??
        "Impossibile generare link Wallet, riprova.",
    );
  }
  return payload;
}

export type MemberDocumentItem = {
  id: number;
  type: string;
  filename: string;
  mime_type: string | null;
  size_bytes: number | null;
  uploaded_at: string | null;
  status: string;
  rejection_note?: string | null;
  reviewed_at?: string | null;
  replaces_document_id?: number | null;
  download_url: string;
};

export type MemberDocumentsResponse = {
  required_types: string[];
  allowed_types?: string[];
  uploadable_types?: string[];
  items: MemberDocumentItem[];
};

export type MemberDocumentCorrectionResponse = {
  member: {
    display_name: string;
  };
  organization: {
    name: string;
  };
  document: {
    id: number;
    type: string;
    filename: string;
    mime_type: string | null;
    size_bytes: number | null;
    rejection_note: string | null;
    reviewed_at: string | null;
  };
  session_expires_in_seconds: number;
};

export type MemberBookingItem = {
  revision?: string;
  cancel_reason?: string | null;
  id: number;
  status: string;
  customer_name: string;
  booking_date: string | null;
  booking_time: string | null;
  party_size: number | null;
  notes_preview: string | null;
  event_summary: string | null;
  customer_note: string | null;
  customer_note_submitted_at: string | null;
  customer_note_reviewed_at: string | null;
  has_unreviewed_customer_note: boolean;
  created_at: string | null;
  confirmed_at: string | null;
  authorized_at: string | null;
  cancelled_at: string | null;
  source_form: {
    id: number;
    title: string;
  } | null;
};

export type MemberAvailableBookingForm = {
  id: number;
  title: string;
  description: string | null;
  public_slug: string;
  org_slug?: string | null;
};

export type MemberBookingsResponse = {
  items: MemberBookingItem[];
  available_forms?: MemberAvailableBookingForm[];
};

export type MemberOrganizationStatuteResponse = {
  available: boolean;
  filename?: string | null;
  mime_type?: string | null;
  download_url?: string | null;
  size_bytes?: number | null;
};

export async function fetchMemberDocuments(): Promise<MemberDocumentsResponse> {
  return withSwrCache("member:documents", 30_000, async () => {
    const res = await fetch("/api/member/documents");
    if (res.status === 401) throw new AuthError("Not authenticated");
    if (!res.ok) throw new Error("Failed to fetch documents");
    return res.json();
  });
}

export async function uploadMemberDocument(docType: "identity" | "fiscal_code", document: File): Promise<{ ok: boolean; id: number; status: string; type: string; message?: string }> {
  const body = new FormData(); body.append("doc_type", docType); body.append("document", document);
  const response = await fetch("/api/member/documents", { method: "POST", body });
  if (response.status === 401) throw new AuthError("Not authenticated");
  if (!response.ok) throw new Error(await parseApiErrorDetail(response, "Invio non riuscito. Controlla il documento e riprova."));
  return response.json();
}

export async function resendOrgAdminDocumentCorrection(documentId: number): Promise<{ ok: boolean; email_status: string }> {
  const response = await fetch(`/api/org-admin/documents/${documentId}/resend-correction`, { method: "POST" });
  if (response.status === 401) throw new AuthError("Not authenticated");
  if (!response.ok) throw new Error(await parseApiErrorDetail(response, "Impossibile accodare la richiesta di correzione."));
  return response.json();
}

export async function fetchMemberOrganizationStatute(): Promise<MemberOrganizationStatuteResponse> {
  return withSwrCache("member:statute", 30_000, async () => {
    const res = await fetch("/api/me/organization/statute");
    if (res.status === 401) throw new AuthError("Not authenticated");
    if (!res.ok) throw new Error("Errore nel caricamento dello statuto");
    return res.json();
  });
}

export async function downloadMemberOrganizationStatute(
  input?: {
    url?: string | null;
    filename?: string | null;
  },
): Promise<void> {
  const targetUrl = input?.url?.trim() || "/api/me/organization/statute/download";
  const res = await fetch(targetUrl, { method: "GET" });
  if (res.status === 401) throw new AuthError("Not authenticated");
  if (!res.ok) {
    const payload = await res.json().catch(() => null);
    throw new Error(payload?.detail ?? "Impossibile scaricare lo statuto");
  }

  const blob = await res.blob();
  const objectUrl = window.URL.createObjectURL(blob);
  const link = document.createElement("a");
  link.href = objectUrl;
  link.download = input?.filename?.trim() || "statuto.pdf";
  document.body.appendChild(link);
  link.click();
  link.remove();
  window.URL.revokeObjectURL(objectUrl);
}

export async function downloadMemberDocument(input: {
  url: string;
  filename?: string | null;
}): Promise<void> {
  const parsed = new URL(input.url, window.location.origin);
  if (parsed.origin !== window.location.origin) {
    throw new Error("Indirizzo del documento non valido.");
  }
  await downloadAuthenticatedFile(
    `${parsed.pathname}${parsed.search}`,
    input.filename?.trim() || "documento",
    "Impossibile scaricare il documento",
  );
}

export async function resubmitMemberDocument(
  docId: number,
  file: File,
): Promise<{ ok: boolean; id: number; status: string }> {
  const body = new FormData();
  body.append("document", file);
  const res = await fetch(`/api/member/documents/${docId}/resubmit`, {
    method: "POST",
    body,
  });
  if (res.status === 401) throw new AuthError("Not authenticated");
  if (res.status === 400) {
    const payload = await res.json().catch(() => null);
    throw new Error(payload?.detail ?? "Dati non validi");
  }
  if (!res.ok) throw new Error("Errore durante il reinvio del documento");
  return res.json();
}

async function throwDocumentCorrectionError(
  response: Response,
  fallback: string,
): Promise<never> {
  const payload = await response.json().catch(() => null);
  throw new Error(payload?.detail ?? fallback);
}

export async function establishMemberDocumentCorrectionSession(
  token: string,
): Promise<MemberDocumentCorrectionResponse> {
  const res = await fetch("/api/member/document-correction/session", {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ token }),
  });
  if (!res.ok) {
    return throwDocumentCorrectionError(res, "Link di correzione non valido o scaduto.");
  }
  return res.json();
}

export async function fetchMemberDocumentCorrection(): Promise<MemberDocumentCorrectionResponse> {
  const res = await fetch("/api/member/document-correction");
  if (!res.ok) {
    return throwDocumentCorrectionError(res, "Sessione di correzione non disponibile.");
  }
  return res.json();
}

export async function resubmitMemberDocumentCorrection(
  docId: number,
  file: File,
): Promise<{ ok: boolean; id: number; status: string }> {
  const body = new FormData();
  body.append("document", file);
  const res = await fetch(
    `/api/member/document-correction/documents/${encodeURIComponent(String(docId))}/resubmit`,
    {
      method: "POST",
      body,
    },
  );
  if (!res.ok) {
    return throwDocumentCorrectionError(res, "Errore durante il reinvio del documento.");
  }
  return res.json();
}

export async function changePassword(
  newPassword: string,
): Promise<{ status: string; message: string }> {
  const body = new FormData();
  body.append("new_password", newPassword);
  const res = await fetch("/api/auth/change-password", { method: "POST", body });
  if (res.status === 401) throw new AuthError("Not authenticated");
  if (res.status === 400) {
    const data = await res.json().catch(() => null);
    throw new Error(data?.detail ?? "Dati non validi");
  }
  if (!res.ok) throw new Error("Errore nel cambio password");
  return res.json();
}

export type MemberOnboardingContext = {
  member: { display_name: string; email: string | null; has_password: boolean; is_active: boolean; status: string };
  organization: { name: string; require_identity_document: boolean };
  documents: Array<{ id: number; type: string; filename: string; status: string; rejection_note: string | null }>;
  completed: boolean;
  card_wallet_apple_url?: string | null;
  session_expires_in_seconds: number;
};

export class MemberOnboardingError extends Error {
  constructor(message: string, public status: number) { super(message); this.name = "MemberOnboardingError"; }
}

async function readMemberOnboardingResponse(res: Response): Promise<MemberOnboardingContext> {
  if (!res.ok) throw new MemberOnboardingError(await parseApiErrorDetail(res, "Il completamento dell'iscrizione non è disponibile. Riapri il link ricevuto o contatta la tua associazione."), res.status);
  return res.json();
}

export async function establishMemberOnboardingSession(token: string): Promise<MemberOnboardingContext> {
  return readMemberOnboardingResponse(await fetch("/api/member/onboarding/session", {
    method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify({ token }), cache: "no-store",
  }));
}

export async function fetchMemberOnboarding(): Promise<MemberOnboardingContext> {
  return readMemberOnboardingResponse(await fetch("/api/member/onboarding", { cache: "no-store" }));
}

export async function completeMemberOnboarding(data: { newPassword?: string; identityDocument?: File | null; fiscalCodeDocument?: File | null }): Promise<MemberOnboardingContext & { ok: boolean; message?: string }> {
  const body = new FormData();
  if (data.newPassword) body.append("new_password", data.newPassword);
  if (data.identityDocument) body.append("identity_document", data.identityDocument);
  if (data.fiscalCodeDocument) body.append("fiscal_code_document", data.fiscalCodeDocument);
  const res = await fetch("/api/member/onboarding/complete", { method: "POST", body, cache: "no-store" });
  return readMemberOnboardingResponse(res) as Promise<MemberOnboardingContext & { ok: boolean; message?: string }>;
}

export type MemberContactChange = {
  id: number;
  field: "email" | "phone";
  masked_new_value: string;
  status: "pending" | "confirmed" | "cancelled" | "expired";
  expires_at: string | null;
  created_at: string | null;
  confirmed_at: string | null;
};

export async function fetchMemberContactChanges(): Promise<MemberContactChange[]> {
  const res = await fetch("/api/member/contact-changes");
  if (res.status === 401) throw new AuthError("Not authenticated");
  if (!res.ok) throw new Error("Impossibile caricare le richieste di modifica");
  const payload = await res.json();
  return Array.isArray(payload?.items) ? payload.items : [];
}

export async function requestMemberContactChange(
  field: "email" | "phone",
  newValue: string,
): Promise<MemberContactChange> {
  const res = await fetch("/api/member/contact-changes", {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ field, new_value: newValue }),
  });
  if (res.status === 401) throw new AuthError("Not authenticated");
  const payload = await res.json().catch(() => null);
  if (!res.ok) throw new Error(payload?.detail ?? "Richiesta non riuscita");
  return payload.request;
}

export async function resendMemberContactChange(id: number): Promise<MemberContactChange> {
  const res = await fetch(`/api/member/contact-changes/${id}/resend`, { method: "POST" });
  const payload = await res.json().catch(() => null);
  if (!res.ok) throw new Error(payload?.detail ?? "Invio non riuscito");
  return payload.request;
}

export async function cancelMemberContactChange(id: number): Promise<void> {
  const res = await fetch(`/api/member/contact-changes/${id}`, { method: "DELETE" });
  const payload = await res.json().catch(() => null);
  if (!res.ok) throw new Error(payload?.detail ?? "Annullamento non riuscito");
}

export async function confirmMemberContactChange(token: string): Promise<"email" | "phone"> {
  const res = await fetch("/api/member/contact-changes/confirm", {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ token }),
  });
  const payload = await res.json().catch(() => null);
  if (!res.ok) throw new Error(payload?.detail ?? "Conferma non riuscita");
  return payload.field;
}

export async function authorizeMemberEmailChange(token: string): Promise<void> {
  const res = await fetch("/api/member/contact-changes/authorize", {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ token }),
  });
  const payload = await res.json().catch(() => null);
  if (!res.ok) throw new Error(payload?.detail ?? "Autorizzazione non riuscita");
}

export async function fetchMemberBookings(): Promise<MemberBookingsResponse> {
  return withSwrCache("member:bookings", 30_000, async () => {
    const res = await fetch("/api/member/bookings");
    if (res.status === 401) throw new AuthError("Not authenticated");
    if (!res.ok) throw new Error("Failed to fetch bookings");
    return res.json();
  });
}

export async function cancelMemberBooking(booking: MemberBookingItem): Promise<{ booking: MemberBookingItem }> {
  const res = await fetch("/api/member/bookings/" + booking.id + "/cancel", {
    method: "POST", headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ confirm: true, revision: booking.revision }),
  });
  if (!res.ok) throw new Error(await parseApiErrorDetail(res, "Impossibile annullare la prenotazione."));
  return res.json();
}

export async function submitMemberBookingNote(
  bookingId: number,
  note: string,
): Promise<{ booking: MemberBookingItem }> {
  const res = await fetch(`/api/member/bookings/${bookingId}/note`, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ note }),
  });
  if (res.status === 401) throw new AuthError("Not authenticated");
  const payload = await res.json().catch(() => null);
  if (!res.ok) {
    throw new Error(payload?.detail ?? "Impossibile inviare la richiesta.");
  }
  return payload;
}

export type MemberAreaNotification = {
  id: number;
  type: string;
  title: string;
  body: string;
  href: string;
  is_read: boolean;
  created_at: string | null;
};

export async function fetchMemberNotifications(input: {
  limit?: number;
  unreadOnly?: boolean;
} = {}): Promise<{ items: MemberAreaNotification[]; unread_count: number }> {
  const params = new URLSearchParams();
  if (input.limit != null) params.set("limit", String(input.limit));
  if (input.unreadOnly) params.set("unread_only", "true");
  const suffix = params.size ? `?${params.toString()}` : "";
  return withSwrCache(`member:notifications:${suffix}`, 30_000, async () => {
    const res = await fetch(`/api/member/notifications${suffix}`);
    if (res.status === 401) throw new AuthError("Not authenticated");
    if (!res.ok) throw new Error(await parseApiErrorDetail(res, "Impossibile caricare le notifiche"));
    return res.json();
  });
}

export async function markMemberNotificationRead(notificationId: number): Promise<{ ok: boolean }> {
  const res = await fetch(`/api/member/notifications/${notificationId}/read`, { method: "PATCH" });
  if (res.status === 401) throw new AuthError("Not authenticated");
  if (!res.ok) throw new Error(await parseApiErrorDetail(res, "Impossibile aggiornare la notifica"));
  return res.json();
}
