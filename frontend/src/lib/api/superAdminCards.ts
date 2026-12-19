// API domain module: superAdminCards. Generated from the Phase 4 api.ts surface without semantic changes.
import type { CardReplenishmentRequest, CardReplenishmentSummary } from "./cards";
import { AuthError, downloadAuthenticatedFile, fetch, parseApiErrorDetail } from "./http";
import type { OrganizationNumberingConfig } from "./superAdminOrganizations";

export type AnnualCardDeactivationPreview = {
  ok: boolean;
  membership_year: number;
  valid_through: string;
  deactivates_at: string;
  can_execute: boolean;
  total_count: number;
  organizations: Array<{ org_id: number; organization_name: string; count: number }>;
  preview_hash: string;
};

export type AnnualCardDeactivationResult = {
  ok: boolean;
  membership_year: number;
  valid_through: string;
  deactivated_count: number;
  executed_at: string;
  already_executed: boolean;
  run_id: number;
};

export async function previewAnnualCardDeactivation(
  membershipYear: number,
): Promise<AnnualCardDeactivationPreview> {
  const res = await fetch("/api/super-admin/annual-cards/deactivation/preview", {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ membership_year: membershipYear }),
  });
  if (res.status === 401) throw new AuthError("Not authenticated");
  if (!res.ok) throw new Error(await parseApiErrorDetail(res, "Anteprima non disponibile"));
  return res.json();
}

export async function executeAnnualCardDeactivation(
  membershipYear: number,
  previewHash: string,
  confirmation: string,
): Promise<AnnualCardDeactivationResult> {
  const res = await fetch("/api/super-admin/annual-cards/deactivation/execute", {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({
      membership_year: membershipYear,
      preview_hash: previewHash,
      confirmation,
    }),
  });
  if (res.status === 401) throw new AuthError("Not authenticated");
  if (!res.ok) throw new Error(await parseApiErrorDetail(res, "Disattivazione non riuscita"));
  return res.json();
}

export async function setOrganizationCardRange(
  orgId: number,
  from: number,
  to: number,
): Promise<void> {
  const res = await fetch(`/api/super-admin/organizations/${orgId}/card-range`, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ from_no: from, to_no: to }),
  });
  if (res.status === 401) throw new AuthError("Not authenticated");
  if (res.status === 400 || res.status === 409) {
    const data = await res.json().catch(() => null);
    throw new Error(data?.detail ?? "Errore nel set range");
  }
  if (!res.ok) throw new Error("Failed to set card range");
}

export type AddBatchResult = {
  ok: boolean;
  batch_id: number;
  start_no: number;
  end_no: number;
  cards_total: number;
  cards_remaining: number;
};

export async function addOrgCardBatch(
  orgId: number,
  fromNo: number,
  toNo: number,
): Promise<AddBatchResult> {
  const res = await fetch(`/api/super-admin/orgs/${orgId}/cards/add-batch`, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ from_no: fromNo, to_no: toNo }),
  });
  if (res.status === 401) throw new AuthError("Not authenticated");
  if (res.status === 409) {
    const data = await res.json().catch(() => null);
    throw new Error(data?.detail ?? "Range in conflitto con altro lotto");
  }
  if (res.status === 400) {
    const data = await res.json().catch(() => null);
    throw new Error(data?.detail ?? "Dati non validi");
  }
  if (res.status === 404) throw new Error("Organizzazione non trovata");
  if (!res.ok) throw new Error("Errore nell'aggiunta lotto tessere");
  return res.json();
}

export type OrgBatch = {
  id: number;
  start_no: number;
  end_no: number;
  start_label?: string;
  end_label?: string;
  next_no: number;
  year: number;
  issuance_year?: number | null;
  effective_issuance_year?: number;
  is_enabled: boolean;
  is_active: boolean;
  status_label: string;
  closed_by_year?: boolean;
  notes: string | null;
  total: number;
  assigned: number;
  remaining: number;
  linked_members: number;
  range_editable: boolean;
  deletable: boolean;
  numbering_scope_id?: number | null;
  numbering_scope_name?: string | null;
  numbering_scope_type?: string | null;
  owner_org_id?: number | null;
  owner_org_name?: string | null;
  is_legacy_fallback_batch?: boolean;
};

export type OrganizationCardYearBatch = {
  id: number;
  year: number;
  issuance_year: number | null;
  effective_issuance_year: number;
  next_year_enabled: boolean;
  start_no: number;
  end_no: number;
  start_label: string;
  end_label: string;
  total: number;
  assigned: number;
  reserved: number;
  remaining: number;
  created_at: string | null;
  recharge_request_id: number | null;
  editable: boolean;
};

export type OrganizationCardYearSettings = {
  organization_id: number;
  current_year: number;
  next_year: number;
  next_year_expires_on: string;
  future_requests_next_year: boolean;
  future_requests_source_year: number | null;
  annual_card_rolling_validity?: boolean;
  rolling_validity_eligible?: boolean;
  batches: OrganizationCardYearBatch[];
};

export type PatchOrganizationCardYearSettings = {
  annual_card_rolling_validity?: boolean;
  future_requests_next_year?: boolean;
  batch_id?: number;
  batch_next_year?: boolean;
};

export async function fetchOrganizationCardYearSettings(
  orgId: number,
): Promise<OrganizationCardYearSettings> {
  const res = await fetch(`/api/super-admin/organizations/${orgId}/card-year-settings`);
  if (res.status === 401) throw new AuthError("Not authenticated");
  if (!res.ok) throw new Error(await parseApiErrorDetail(res, "Impossibile caricare le annualità tessere"));
  return res.json();
}

export async function patchOrganizationCardYearSettings(
  orgId: number,
  payload: PatchOrganizationCardYearSettings,
): Promise<OrganizationCardYearSettings> {
  const res = await fetch(`/api/super-admin/organizations/${orgId}/card-year-settings`, {
    method: "PATCH",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify(payload),
  });
  if (res.status === 401) throw new AuthError("Not authenticated");
  if (!res.ok) throw new Error(await parseApiErrorDetail(res, "Impossibile salvare le annualità tessere"));
  return res.json();
}

export type OrgBatchesResult = {
  current_year: number;
  next_reset_at: string;
  batches: OrgBatch[];
  numbering?: Omit<OrganizationNumberingConfig, "organization_id" | "organization_name">;
  summary: {
    total: number;
    assigned: number;
    remaining: number;
  };
};

export async function fetchOrgBatches(orgId: number): Promise<OrgBatchesResult> {
  const res = await fetch(`/api/super-admin/organizations/${orgId}/batches`);
  if (res.status === 401) throw new AuthError("Not authenticated");
  if (res.status === 404) throw new Error("Organizzazione non trovata");
  if (!res.ok) throw new Error("Errore nel caricamento lotti");
  return res.json();
}

export type CardLotRegistryItem = {
  id: number;
  batch_id: number;
  organization_id: number | null;
  organization_name: string | null;
  numbering_scope_id: number | null;
  numbering_scope_name: string | null;
  year: number;
  issuance_year?: number | null;
  effective_issuance_year?: number;
  range_start: number;
  range_end: number;
  range_start_label: string;
  range_end_label: string;
  quantity: number;
  status_label: string;
  closed_by_year?: boolean;
  next_no: number | null;
  assigned: number;
  reserved: number;
  remaining: number;
  recharge_request_id: number | null;
  created_at: string | null;
  released_at: string | null;
  notes: string | null;
};

export type CardLotRegistryResponse = {
  items: CardLotRegistryItem[];
  total: number;
};

export async function fetchCardLotRegistry(): Promise<CardLotRegistryResponse> {
  const res = await fetch("/api/super-admin/card-lots");
  if (res.status === 401) throw new AuthError("Not authenticated");
  if (!res.ok) throw new Error(await parseApiErrorDetail(res, "Errore nel caricamento del registro lotti"));
  return res.json();
}

export type CardLotPreview = {
  organization_id: number;
  organization_name: string;
  quantity: number;
  year: number;
  numbering_scope_id: number | null;
  numbering_scope_name: string | null;
  range_start: number;
  range_end: number;
  range_start_label: string;
  range_end_label: string;
};

export class CardLotStepUpRequiredError extends Error {}

export async function previewAutomaticCardLot(
  organizationId: number, quantity: number, signal?: AbortSignal,
): Promise<CardLotPreview> {
  const params = new URLSearchParams({ organization_id: String(organizationId), quantity: String(quantity) });
  const res = await fetch(`/api/super-admin/card-lots/preview?${params}`, { signal });
  if (res.status === 401) throw new AuthError("Not authenticated");
  if (!res.ok) throw new Error(await parseApiErrorDetail(res, "Impossibile calcolare il nuovo lotto"));
  return res.json();
}

export async function createAutomaticCardLot(payload: {
  organization_id: number;
  quantity: number;
  year: number;
  idempotency_key: string;
}): Promise<{ ok: boolean; item: CardLotRegistryItem; reused: boolean }> {
  const res = await fetch("/api/super-admin/card-lots", {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify(payload),
  });
  if (res.status === 401) throw new AuthError("Not authenticated");
  if (!res.ok) {
    const message = await parseApiErrorDetail(res, "Impossibile creare il lotto");
    if (res.status === 403 && message === "Recent MFA verification required") {
      throw new CardLotStepUpRequiredError("Conferma il codice di autenticazione per creare il lotto.");
    }
    throw new Error(message);
  }
  return res.json();
}

export async function downloadCardLotRegistryExcel(): Promise<void> {
  return downloadAuthenticatedFile(
    "/api/super-admin/card-lots/export.xlsx",
    "registro-lotti.xlsx",
    "Impossibile scaricare il registro lotti",
  );
}

export type SuperAdminRechargeCreditsResponse = {
  items: CardReplenishmentRequest[];
  total: number;
  summary: CardReplenishmentSummary;
};

export async function fetchSuperAdminRechargeCredits(params?: {
  billing_status?: "all" | "unpaid" | "paid" | "not_applicable";
  allocation_status?: string;
  org_id?: number;
  q?: string;
  scope?: "portal" | "whatsapp" | "historical" | "all";
  limit?: number;
  offset?: number;
  signal?: AbortSignal;
}): Promise<SuperAdminRechargeCreditsResponse> {
  const search = new URLSearchParams();
  if (params?.billing_status) search.set("billing_status", params.billing_status);
  if (params?.allocation_status) search.set("allocation_status", params.allocation_status);
  if (params?.org_id != null) search.set("org_id", String(params.org_id));
  if (params?.q) search.set("q", params.q);
  if (params?.scope) search.set("scope", params.scope);
  if (params?.limit != null) search.set("limit", String(params.limit));
  if (params?.offset != null) search.set("offset", String(params.offset));
  const query = search.toString();
  const res = await fetch(`/api/super-admin/recharge-credits${query ? `?${query}` : ""}`, {
    signal: params?.signal,
  });
  if (res.status === 401) throw new AuthError("Not authenticated");
  if (!res.ok) {
    throw new Error(await parseApiErrorDetail(res, "Errore nel caricamento dei crediti tessere"));
  }
  return res.json();
}

export async function patchSuperAdminRechargeCreditAccounting(
  requestId: number,
  payload: {
    billing_status: "unpaid" | "paid";
    paid_at?: string | null;
    payment_reference?: string | null;
    accounting_note?: string | null;
  },
): Promise<{ ok: boolean; item: CardReplenishmentRequest }> {
  const res = await fetch(`/api/super-admin/recharge-credits/${requestId}/accounting`, {
    method: "PATCH",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify(payload),
  });
  if (res.status === 401) throw new AuthError("Not authenticated");
  if (!res.ok) {
    throw new Error(await parseApiErrorDetail(res, "Errore nell'aggiornamento contabile"));
  }
  return res.json();
}

export async function retrySuperAdminRechargeCreditAllocation(
  requestId: number,
): Promise<{ ok: boolean; message: string; item: CardReplenishmentRequest }> {
  const res = await fetch(`/api/super-admin/recharge-credits/${requestId}/retry-allocation`, {
    method: "POST",
  });
  if (res.status === 401) throw new AuthError("Not authenticated");
  if (!res.ok) {
    throw new Error(await parseApiErrorDetail(res, "Errore nel nuovo tentativo di allocazione"));
  }
  return res.json();
}

export type PatchOrgCardLotPayload = {
  status?: "active" | "inactive";
  year?: number;
  notes?: string | null;
  range_start?: number;
  range_end?: number;
};

export async function patchOrgCardLot(
  orgId: number,
  lotId: number,
  payload: PatchOrgCardLotPayload,
): Promise<{ ok: boolean; item: OrgBatch }> {
  const res = await fetch(`/api/admin/organizations/${orgId}/card-lots/${lotId}`, {
    method: "PATCH",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify(payload),
  });
  if (res.status === 401) throw new AuthError("Not authenticated");
  if (res.status === 404) throw new Error("Lotto tessere non trovato");
  if (res.status === 409) {
    throw new Error(await parseApiErrorDetail(res, "Operazione bloccata"));
  }
  if (res.status === 400) {
    throw new Error(await parseApiErrorDetail(res, "Dati lotto non validi"));
  }
  if (!res.ok) throw new Error(await parseApiErrorDetail(res, "Errore nella modifica del lotto"));
  return res.json();
}

export async function deleteOrgCardLot(
  orgId: number,
  lotId: number,
): Promise<{ ok: boolean; deleted_lot_id: number }> {
  const res = await fetch(`/api/admin/organizations/${orgId}/card-lots/${lotId}`, {
    method: "DELETE",
  });
  if (res.status === 401) throw new AuthError("Not authenticated");
  if (res.status === 404) throw new Error("Lotto tessere non trovato");
  if (res.status === 409) {
    throw new Error(await parseApiErrorDetail(res, "Operazione bloccata"));
  }
  if (!res.ok) throw new Error(await parseApiErrorDetail(res, "Errore nell'eliminazione del lotto"));
  return res.json();
}
