// API domain module: cards. Generated from the Phase 4 api.ts surface without semantic changes.
import { AuthError, fetch, parseApiErrorDetail } from "./http";
import { withSwrCache } from "../swrCache";

export type CardStock = {
  total: number;
  used: number;
  remaining: number;
};

export async function fetchCardStock(): Promise<CardStock> {
  return withSwrCache("org-admin:card-stock", 30_000, async () => {
    const res = await fetch("/api/org-admin/cards");
    if (res.status === 401) throw new AuthError("Not authenticated");
    if (!res.ok) throw new Error("Failed to fetch card stock");
    return res.json();
  });
}

export type CardMovement = {
  id: number;
  created_at: string | null;
  year: number;
  issuance_year?: number | null;
  effective_issuance_year?: number;
  range_start: number;
  range_end: number;
  range_start_label?: string;
  range_end_label?: string;
  quantity: number;
  status_label: string;
  closed_by_year?: boolean;
  remaining?: number;
};

export type CardMovementsResponse = {
  items: CardMovement[];
  total: number;
  current_year?: number;
  selected_year?: number | null;
  available_years?: number[];
  lot_options?: CardLotOption[];
};

export type CardLotOption = {
  id: number;
  year: number;
  range_start: number;
  range_end: number;
  range_start_label?: string;
  range_end_label?: string;
};

export type CardMovementsParams = {
  limit?: number;
  offset?: number;
  year?: number;
  all_years?: boolean;
  status?: string;
  batch_id?: number;
};

export async function fetchCardMovements(params?: CardMovementsParams, signal?: AbortSignal): Promise<CardMovementsResponse> {
  const sp = new URLSearchParams();
  for (const [key, value] of Object.entries(params ?? {})) {
    if (value != null && String(value) !== "") sp.set(key, String(value));
  }
  const qs = sp.toString();
  const res = await fetch(`/api/org-admin/cards/movements${qs ? `?${qs}` : ""}`, { signal });
  if (res.status === 401) throw new AuthError("Not authenticated");
  if (!res.ok) throw new Error(await parseApiErrorDetail(res, "Impossibile caricare i movimenti tessere"));
  return res.json();
}

// ── Super Admin ─────────────────────────────────────────────────

export type CardReplenishmentAccountingEvent = {
  id: number;
  actor_admin_id: number | null;
  previous_status: string;
  new_status: string;
  changes: Record<string, unknown>;
  created_at: string | null;
};

export type CardReplenishmentRequest = {
  id: number;
  organization_id: number | null;
  organization_name: string;
  requested_cards: number;
  requested_year: number;
  notes: string | null;
  allocation_status: string;
  card_batch_id: number | null;
  batch_range_start: number | null;
  batch_range_end: number | null;
  source: string;
  unit_price_cents: number;
  amount_due_cents: number;
  currency: string;
  billing_status: "not_applicable" | "unpaid" | "paid";
  paid_at: string | null;
  paid_by_admin_id: number | null;
  payment_reference: string | null;
  accounting_note: string | null;
  accounting_updated_at: string | null;
  super_admin_notified_at: string | null;
  created_at: string | null;
  updated_at: string | null;
  accounting_events?: CardReplenishmentAccountingEvent[];
};

export type CardReplenishmentSummary = {
  total: number;
  requested_cards?: number;
  whatsapp_cards?: number;
  unpaid: number;
  paid: number;
  outstanding_cents: number;
  paid_cents: number;
};

export type CardReplenishmentCapability = {
  can_auto_allocate: boolean;
  numbering_mode: string;
  blocked_reason: string | null;
  unit_price_cents: number;
  currency: string;
  min_quantity: number;
  max_quantity: number;
  default_year: number;
  allowed_years: number[];
};

export type OrgAdminCardReplenishmentsResponse = {
  items: CardReplenishmentRequest[];
  total: number;
  summary: CardReplenishmentSummary;
  capability: CardReplenishmentCapability;
  current_year?: number;
  selected_year?: number | null;
  available_years?: number[];
  lot_options?: CardLotOption[];
};

export type CardReplenishmentsParams = {
  limit?: number;
  offset?: number;
  year?: number;
  all_years?: boolean;
  billing_status?: "paid" | "unpaid" | "not_applicable";
  card_batch_id?: number;
};

export async function fetchOrgAdminCardReplenishments(params?: CardReplenishmentsParams, signal?: AbortSignal): Promise<OrgAdminCardReplenishmentsResponse> {
  const query = new URLSearchParams();
  for (const [key, value] of Object.entries(params ?? {})) {
    if (value != null && String(value) !== "") query.set(key, String(value));
  }
  const suffix = query.size ? `?${query.toString()}` : "";
  const res = await fetch(`/api/org-admin/cards/replenishments${suffix}`, { signal });
  if (res.status === 401) throw new AuthError("Not authenticated");
  if (!res.ok) {
    throw new Error(await parseApiErrorDetail(res, "Errore nel caricamento delle richieste tessere"));
  }
  return res.json();
}

export class CardReplenishmentError extends Error {
  constructor(message: string, public readonly status: number) {
    super(message);
    this.name = "CardReplenishmentError";
  }
}

export async function createOrgAdminCardReplenishment(
  payload: { requested_cards: number; requested_year?: number; notes?: string | null },
  idempotencyKey: string,
): Promise<{ ok: boolean; created: boolean; item: CardReplenishmentRequest }> {
  const res = await fetch("/api/org-admin/cards/replenishments", {
    method: "POST",
    headers: {
      "Content-Type": "application/json",
      "Idempotency-Key": idempotencyKey,
    },
    body: JSON.stringify(payload),
  });
  if (res.status === 401) throw new AuthError("Not authenticated");
  if (!res.ok) {
    throw new CardReplenishmentError(await parseApiErrorDetail(res, "Errore nella richiesta di rifornimento"), res.status);
  }
  return res.json();
}
