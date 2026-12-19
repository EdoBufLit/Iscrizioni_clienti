// API domain module: superAdminOrganizations. Generated from the Phase 4 api.ts surface without semantic changes.
import type { SuperAdminWhatsAppProviderSettings, WhatsAppProviderName } from "./communications";
import { AuthError, fetch, parseApiErrorDetail } from "./http";

export async function uploadSuperAdminStatute(
  orgId: number,
  file: File,
): Promise<{ statute_version: string; updated_at: string; has_statute: boolean }> {
  const body = new FormData();
  body.append("file", file);
  const res = await fetch(`/api/super-admin/organizations/${orgId}/statute`, {
    method: "POST",
    body,
  });
  if (res.status === 401) throw new AuthError("Not authenticated");
  if (res.status === 413) {
    throw new Error(await parseApiErrorDetail(res, "File troppo grande (max 10 MB)."));
  }
  if (res.status === 415) {
    throw new Error(await parseApiErrorDetail(res, "Formato non valido: carica un PDF."));
  }
  if (res.status === 422) {
    throw new Error(await parseApiErrorDetail(res, "File non valido."));
  }
  if (res.status >= 500) {
    throw new Error("Errore server, riprova.");
  }
  if (!res.ok) throw new Error(await parseApiErrorDetail(res, "Errore nel caricamento dello statuto"));
  return res.json();
}

export type OrgAdmin = {
  id: number;
  email: string;
  org_id: number;
  org_name: string | null;
  is_active: boolean;
  created_at: string | null;
  mfa_enabled?: boolean;
  restored?: boolean;
  created?: boolean;
};

export async function fetchOrgAdmins(
  orgId?: number,
): Promise<OrgAdmin[]> {
  const qs = orgId != null ? `?org_id=${orgId}` : "";
  const res = await fetch(`/api/super-admin/org-admins${qs}`);
  if (res.status === 401) throw new AuthError("Not authenticated");
  if (!res.ok) throw new Error("Failed to fetch org admins");
  return res.json();
}

export type SuperAdminOrganization = {
  id: number;
  name: string;
  slug: string;
  club_display_name?: string | null;
  whatsapp_e164?: string | null;
  card_email_subject?: string | null;
  card_logo_url?: string | null;
  description: string | null;
  is_active: boolean;
  is_archived?: boolean;
  deleted_at?: string | null;
  created_at: string | null;
  city: string | null;
  province: string | null;
  auto_approve_signup?: boolean;
  require_membership_document?: boolean;
  adults_only_banner_enabled?: boolean;
  custom_membership_types_enabled?: boolean;
  accounting_enabled?: boolean;
  communications_enabled?: boolean;
  card_min: number | null;
  card_max: number | null;
  numbering_mode?: "shared_assonam" | "dedicated" | "legacy";
  numbering_scope_id?: number | null;
  numbering_scope_name?: string | null;
  numbering_scope_type?: string | null;
  affiliation_application_id?: number | null;
  affiliation_status?: string | null;
  affiliation_activation_pending?: boolean;
};

export type SuperAdminOrganizationStatusFilter = "all" | "active" | "pending" | "suspended" | "archived";

export type SuperAdminOrganizationsResponse = {
  items: SuperAdminOrganization[];
  page: number;
  page_size: number;
  total: number;
  total_pages: number;
  summary?: {
    total: number;
    active: number;
    archived: number;
    pending: number;
    suspended: number;
    shared: number;
    dedicated: number;
    numbering_configured: number;
    numbering_missing: number;
    auto: number;
  };
  data?: SuperAdminOrganization[];
  meta?: {
    page: number;
    limit: number;
    page_size?: number;
    total: number;
    total_pages?: number;
  };
};

export async function fetchSuperAdminOrganizations(
  params?: {
    page?: number;
    pageSize?: number;
    q?: string;
    sort?: string;
    status?: SuperAdminOrganizationStatusFilter;
    scope?: "all" | "shared" | "dedicated";
    numbering?: "all" | "configured" | "missing";
    signal?: AbortSignal;
  }
): Promise<SuperAdminOrganizationsResponse> {
  const sp = new URLSearchParams();
  sp.set("page", String(params?.page ?? 1));
  sp.set("page_size", String(params?.pageSize ?? 50));
  if (params?.q) sp.set("q", params.q);
  if (params?.sort) sp.set("sort", params.sort);
  if (params?.status && params.status !== "all") sp.set("status", params.status);
  if (params?.scope && params.scope !== "all") sp.set("scope", params.scope);
  if (params?.numbering && params.numbering !== "all") sp.set("numbering", params.numbering);

  const query = sp.toString();
  const res = await fetch(`/api/admin/organizations${query ? `?${query}` : ""}`, {
    signal: params?.signal,
  });
  if (res.status === 401) throw new AuthError("Not authenticated");
  if (res.status === 403) throw new Error("Accesso negato");
  if (!res.ok) throw new Error(await parseApiErrorDetail(res, "Errore nel caricamento associazioni"));
  return res.json();
}

export type SuperAdminIntegrationKey = {
  id: number;
  name: string;
  scopes: string[];
  is_active: boolean;
  created_at: string | null;
  last_used_at: string | null;
  last_used_ip: string | null;
};

export type SuperAdminIntegrationKeysResponse = {
  items: SuperAdminIntegrationKey[];
};

export type SuperAdminIntegrationKeyCreated = {
  id: number;
  created_at: string | null;
  raw_key: string;
  replaced_key_id?: number;
};

export async function fetchSuperAdminIntegrationKeys(
  orgId: number,
  name: string = "pienissimo",
): Promise<SuperAdminIntegrationKeysResponse> {
  const res = await fetch(
    `/api/super-admin/orgs/${orgId}/integration-keys?name=${encodeURIComponent(name)}`,
  );
  if (res.status === 401) throw new AuthError("Not authenticated");
  if (res.status === 403) throw new Error("Accesso negato");
  if (res.status === 404) throw new Error("Organizzazione non trovata");
  if (!res.ok) throw new Error(await parseApiErrorDetail(res, "Errore nel caricamento chiavi"));
  return res.json();
}

export async function createSuperAdminIntegrationKey(
  orgId: number,
  payload: { name?: string; scopes?: string[] } = {},
): Promise<SuperAdminIntegrationKeyCreated> {
  const body = {
    name: payload.name ?? "pienissimo",
    scopes: payload.scopes ?? ["issue_member"],
  };
  const res = await fetch(`/api/super-admin/orgs/${orgId}/integration-keys`, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify(body),
  });
  if (res.status === 401) throw new AuthError("Not authenticated");
  if (res.status === 403) throw new Error("Accesso negato");
  if (res.status === 404) throw new Error("Organizzazione non trovata");
  if (!res.ok) throw new Error(await parseApiErrorDetail(res, "Errore creazione chiave"));
  return res.json();
}

export async function rotateSuperAdminIntegrationKey(
  orgId: number,
  keyId: number,
): Promise<SuperAdminIntegrationKeyCreated> {
  const res = await fetch(`/api/super-admin/orgs/${orgId}/integration-keys/${keyId}/rotate`, {
    method: "POST",
  });
  if (res.status === 401) throw new AuthError("Not authenticated");
  if (res.status === 403) throw new Error("Accesso negato");
  if (res.status === 404) throw new Error("Chiave non trovata");
  if (!res.ok) throw new Error(await parseApiErrorDetail(res, "Errore rotazione chiave"));
  return res.json();
}

export async function disableSuperAdminIntegrationKey(
  orgId: number,
  keyId: number,
): Promise<{ ok: boolean; is_active: boolean }> {
  const res = await fetch(`/api/super-admin/orgs/${orgId}/integration-keys/${keyId}`, {
    method: "DELETE",
  });
  if (res.status === 401) throw new AuthError("Not authenticated");
  if (res.status === 403) throw new Error("Accesso negato");
  if (res.status === 404) throw new Error("Chiave non trovata");
  if (!res.ok) throw new Error(await parseApiErrorDetail(res, "Errore disattivazione chiave"));
  return res.json();
}

export async function createSuperAdminOrganization(data: {
  name: string;
  slug?: string;
  club_display_name?: string;
  whatsapp_e164?: string;
  card_email_subject?: string;
  card_logo_url?: string;
  city?: string;
  province?: string;
  description_short?: string;
  is_active?: boolean;
  auto_approve_signup?: boolean;
  require_membership_document?: boolean;
  adults_only_banner_enabled?: boolean;
  custom_membership_types_enabled?: boolean;
  accounting_enabled?: boolean;
  numbering_mode?: "shared_assonam" | "dedicated";
}): Promise<SuperAdminOrganization> {
  const res = await fetch("/api/super-admin/organizations", {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify(data),
  });
  if (res.status === 401) throw new AuthError("Not authenticated");
  if (res.status === 409) throw new Error("Slug already exists");
  if (!res.ok) throw new Error("Failed to create organization");
  return res.json();
}

export async function patchSuperAdminOrganization(
  orgId: number,
  data: {
    name?: string;
    club_display_name?: string | null;
    whatsapp_e164?: string | null;
    card_email_subject?: string | null;
    card_logo_url?: string | null;
    description?: string;
    is_active?: boolean;
    auto_approve_signup?: boolean;
    require_membership_document?: boolean;
    adults_only_banner_enabled?: boolean;
    custom_membership_types_enabled?: boolean;
    accounting_enabled?: boolean;
    communications_enabled?: boolean;
  },
): Promise<SuperAdminOrganization> {
  const res = await fetch(`/api/super-admin/organizations/${orgId}`, {
    method: "PATCH",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify(data),
  });
  if (res.status === 401) throw new AuthError("Not authenticated");
  if (res.status === 404) throw new Error("Organizzazione non trovata");
  if (!res.ok) throw new Error(await parseApiErrorDetail(res, "Errore aggiornamento associazione"));
  return res.json();
}

export type SuperAdminMembershipPaymentSettings = {
  payment_provider: "none" | "sumup";
  payment_required_before_card: boolean;
  membership_payment_label: string | null;
  membership_fee_amount: number | null;
  temporary_membership_fee_amount?: number | null;
  membership_fee_currency: string | null;
  payment_button_label: string | null;
  custom_membership_types_enabled?: boolean;
  temporary_membership_duration_value?: number;
  temporary_membership_duration_unit?: "hours" | "days";
  sumup_enabled: boolean;
  sumup_api_key_configured: boolean;
  sumup_api_key_last4: string | null;
  sumup_api_key_configured_at: string | null;
};

export async function fetchSuperAdminMembershipPaymentSettings(
  orgId: number,
): Promise<SuperAdminMembershipPaymentSettings> {
  const res = await fetch(`/api/super-admin/organizations/${orgId}/membership-payment-settings`);
  if (res.status === 401) throw new AuthError("Not authenticated");
  if (res.status === 404) throw new Error("Organizzazione non trovata");
  if (!res.ok) throw new Error(await parseApiErrorDetail(res, "Errore caricamento impostazioni pagamento"));
  return res.json();
}

export async function patchSuperAdminMembershipPaymentSettings(
  orgId: number,
  payload: {
    payment_provider: "none" | "sumup";
    payment_required_before_card: boolean;
    membership_payment_label?: string | null;
    membership_fee_amount?: number | null;
    membership_fee_currency?: string | null;
    payment_button_label?: string | null;
  },
): Promise<SuperAdminMembershipPaymentSettings> {
  const res = await fetch(`/api/super-admin/organizations/${orgId}/membership-payment-settings`, {
    method: "PATCH",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify(payload),
  });
  if (res.status === 401) throw new AuthError("Not authenticated");
  if (res.status === 404) throw new Error("Organizzazione non trovata");
  if (!res.ok) throw new Error(await parseApiErrorDetail(res, "Errore salvataggio impostazioni pagamento"));
  return res.json();
}

export async function saveSuperAdminSumUpApiKey(
  orgId: number,
  apiKey: string,
): Promise<SuperAdminMembershipPaymentSettings> {
  const res = await fetch(`/api/super-admin/organizations/${orgId}/sumup-api-key`, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ api_key: apiKey }),
  });
  if (res.status === 401) throw new AuthError("Not authenticated");
  if (res.status === 404) throw new Error("Organizzazione non trovata");
  if (!res.ok) throw new Error(await parseApiErrorDetail(res, "Errore salvataggio chiave SumUp"));
  return res.json();
}

export async function deleteSuperAdminSumUpApiKey(
  orgId: number,
): Promise<SuperAdminMembershipPaymentSettings> {
  const res = await fetch(`/api/super-admin/organizations/${orgId}/sumup-api-key`, {
    method: "DELETE",
  });
  if (res.status === 401) throw new AuthError("Not authenticated");
  if (res.status === 404) throw new Error("Organizzazione non trovata");
  if (!res.ok) throw new Error(await parseApiErrorDetail(res, "Errore rimozione chiave SumUp"));
  return res.json();
}

export async function fetchSuperAdminWhatsAppProviderSettings(
  orgId: number,
): Promise<SuperAdminWhatsAppProviderSettings> {
  const res = await fetch(`/api/super-admin/organizations/${orgId}/whatsapp-provider-settings`);
  if (res.status === 401) throw new AuthError("Not authenticated");
  if (res.status === 404) throw new Error("Organizzazione non trovata");
  if (!res.ok) throw new Error(await parseApiErrorDetail(res, "Errore caricamento impostazioni WhatsApp"));
  return res.json();
}

export async function patchSuperAdminWhatsAppProviderSettings(
  orgId: number,
  payload: {
    provider: WhatsAppProviderName;
    provider_instance_id?: string | null;
    provider_api_url?: string | null;
    provider_token?: string | null;
    webhook_secret?: string | null;
    clear_provider_token?: boolean;
    clear_webhook_secret?: boolean;
  },
): Promise<SuperAdminWhatsAppProviderSettings> {
  const res = await fetch(`/api/super-admin/organizations/${orgId}/whatsapp-provider-settings`, {
    method: "PATCH",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify(payload),
  });
  if (res.status === 401) throw new AuthError("Not authenticated");
  if (res.status === 404) throw new Error("Organizzazione non trovata");
  if (res.status === 409) {
    throw new Error(await parseApiErrorDetail(res, "Istanza Green API gia configurata su un'altra associazione"));
  }
  if (!res.ok) throw new Error(await parseApiErrorDetail(res, "Errore salvataggio impostazioni WhatsApp"));
  return res.json();
}

export async function refreshSuperAdminWhatsAppProviderState(
  orgId: number,
): Promise<SuperAdminWhatsAppProviderSettings> {
  const res = await fetch(`/api/super-admin/organizations/${orgId}/whatsapp-provider-settings/state`, {
    method: "POST",
  });
  if (res.status === 401) throw new AuthError("Not authenticated");
  if (res.status === 404) throw new Error("Connessione WhatsApp non configurata");
  if (!res.ok) throw new Error(await parseApiErrorDetail(res, "Errore verifica stato WhatsApp"));
  return res.json();
}

export async function refreshSuperAdminWhatsAppProviderQr(
  orgId: number,
): Promise<SuperAdminWhatsAppProviderSettings> {
  const res = await fetch(`/api/super-admin/organizations/${orgId}/whatsapp-provider-settings/qr`, {
    method: "POST",
  });
  if (res.status === 401) throw new AuthError("Not authenticated");
  if (res.status === 404) throw new Error("Connessione WhatsApp non configurata");
  if (!res.ok) throw new Error(await parseApiErrorDetail(res, "Errore caricamento QR WhatsApp"));
  return res.json();
}

export type DeleteAssociationMode = "archive" | "purge";

export type DeleteAssociationResult = {
  ok: boolean;
  mode: DeleteAssociationMode;
  releasedRange: { start: number; end: number } | null;
  archivedAssociationId: number | null;
  purgedAssociationId: number | null;
};

export async function deleteOrganization(
  orgId: number,
  options?: {
    mode?: DeleteAssociationMode;
    releaseRange?: boolean;
    force?: boolean;
  }
): Promise<DeleteAssociationResult> {
  const mode = options?.mode ?? "archive";
  const releaseRange = options?.releaseRange ?? true;
  const force = options?.force ?? false;
  const query = new URLSearchParams({
    mode,
    release_range: String(releaseRange),
    force: String(force),
  });

  const res = await fetch(`/api/admin/associations/${orgId}?${query.toString()}`, {
    method: "DELETE",
  });
  if (res.status === 401) throw new AuthError("Not authenticated");
  if (res.status === 403) throw new Error("Operazione consentita solo a super-admin");
  if (res.status === 404) throw new Error("Associazione non trovata");
  if (res.status === 409) throw new Error(await parseApiErrorDetail(res, "Operazione bloccata"));
  if (!res.ok) throw new Error(await parseApiErrorDetail(res, "Failed to delete organization"));
  return res.json();
}

export async function createOrgAdmin(
  email: string,
  orgId: number,
): Promise<OrgAdmin> {
  const res = await fetch("/api/super-admin/org-admins", {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ email, org_id: orgId }),
  });
  if (res.status === 401) throw new AuthError("Not authenticated");
  if (res.status === 409) {
    const data = await res.json().catch(() => null);
    if (data?.detail === "admin_exists") throw new Error("admin_exists");
    throw new Error("Email già registrata");
  }
  if (res.status === 404) throw new Error("Organizzazione non trovata");
  if (!res.ok) throw new Error("Failed to create org admin");
  return res.json();
}

export async function patchOrgAdmin(
  adminId: number,
  isActive: boolean,
): Promise<void> {
  const res = await fetch(`/api/super-admin/org-admins/${adminId}`, {
    method: "PATCH",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ is_active: isActive }),
  });
  if (res.status === 401) throw new AuthError("Not authenticated");
  if (!res.ok) throw new Error("Failed to update org admin");
}

export async function deleteOrgAdmin(
  adminId: number,
): Promise<{ ok: boolean; already_deleted?: boolean }> {
  const res = await fetch(`/api/super-admin/org-admins/${adminId}`, {
    method: "DELETE",
  });
  if (res.status === 401) throw new AuthError("Not authenticated");
  if (res.status === 409) {
    const data = await res.json().catch(() => null);
    throw new Error(data?.detail ?? "Impossibile eliminare l'amministratore");
  }
  if (!res.ok) throw new Error("Failed to delete org admin");
  return res.json();
}

export async function restoreOrgAdmin(
  adminId: number,
): Promise<{ ok: boolean; already_active?: boolean }> {
  const res = await fetch(`/api/super-admin/org-admins/${adminId}/restore`, {
    method: "POST",
  });
  if (res.status === 401) throw new AuthError("Not authenticated");
  if (!res.ok) throw new Error("Failed to restore org admin");
  return res.json();
}

export type OrganizationNumberingConfig = {
  organization_id: number;
  organization_name: string;
  numbering_mode: "shared_assonam" | "dedicated" | "legacy";
  numbering_scope_id: number | null;
  numbering_scope_name: string | null;
  numbering_scope_type: string | null;
  numbering_scope_prefix: string | null;
  numbering_scope_description: string | null;
  numbering_scope_is_system: boolean;
  is_freely_editable: boolean;
  is_sensitive: boolean;
  members_with_cards: number;
  total_batches: number;
  real_used_batches: number;
  batches_with_linked_members: number;
  warning_message: string | null;
};

export async function fetchOrganizationNumberingConfig(
  orgId: number,
): Promise<OrganizationNumberingConfig> {
  const res = await fetch(`/api/super-admin/organizations/${orgId}/numbering`);
  if (res.status === 401) throw new AuthError("Not authenticated");
  if (res.status === 404) throw new Error("Organizzazione non trovata");
  if (!res.ok) throw new Error(await parseApiErrorDetail(res, "Errore caricamento numerazione"));
  return res.json();
}

export async function patchOrganizationNumberingConfig(
  orgId: number,
  numberingMode: "shared_assonam" | "dedicated",
): Promise<{
  ok: boolean;
  organization_id: number;
  organization_name: string;
  batch_backfill_count: number;
} & Omit<OrganizationNumberingConfig, "organization_id" | "organization_name">> {
  const res = await fetch(`/api/super-admin/organizations/${orgId}/numbering`, {
    method: "PATCH",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ numbering_mode: numberingMode }),
  });
  if (res.status === 401) throw new AuthError("Not authenticated");
  if (res.status === 404) throw new Error("Organizzazione non trovata");
  if (!res.ok) throw new Error(await parseApiErrorDetail(res, "Errore aggiornamento numerazione"));
  return res.json();
}

export async function resetOrgAdminMfa(
  adminId: number,
): Promise<{ ok: boolean; mfa_reset: boolean; revoked_sessions: number }> {
  const res = await fetch(`/api/super-admin/org-admins/${adminId}/mfa/reset`, {
    method: "POST",
  });
  if (res.status === 401) throw new AuthError("Not authenticated");
  if (res.status === 403) {
    throw new Error("Conferma prima l'MFA nella pagina Sicurezza del Super Admin.");
  }
  if (!res.ok) throw new Error("Impossibile reimpostare l'MFA");
  return res.json();
}
