// API domain module: audit. Generated from the Phase 4 api.ts surface without semantic changes.
import { AuthError, downloadAuthenticatedFile, fetch, parseApiErrorDetail } from "./http";

export type AuditEvent = {
  id: number;
  created_at: string | null;
  category: string;
  action: string;
  outcome: "success" | "failure" | "blocked" | "warning";
  actor: {
    role: string | null;
    admin_id: number | null;
    member_id: number | null;
    is_self?: boolean;
    member_name?: string | null;
  };
  organization: { id: number; name: string | null } | null;
  member?: { id: number; name: string | null } | null;
  entity: { type: string | null; id: number | null; name?: string | null };
  request_id: string | null;
  metadata: Record<string, unknown> | null;
};

export type AuditEventPage = {
  items: AuditEvent[];
  next_cursor: number | null;
  has_more: boolean;
};

export type AuditEventFilters = {
  cursor?: number;
  limit?: number;
  orgId?: number;
  category?: string;
  action?: string;
  outcome?: "success" | "failure" | "blocked" | "warning";
  dateFrom?: string;
  dateTo?: string;
  q?: string;
};

const auditEventSearchParams = (filters?: AuditEventFilters) => {
  const params = new URLSearchParams();
  if (filters?.cursor) params.set("cursor", String(filters.cursor));
  if (filters?.limit) params.set("limit", String(filters.limit));
  if (filters?.orgId) params.set("org_id", String(filters.orgId));
  if (filters?.category) params.set("category", filters.category);
  if (filters?.action) params.set("action", filters.action);
  if (filters?.outcome) params.set("outcome", filters.outcome);
  if (filters?.dateFrom) params.set("date_from", filters.dateFrom);
  if (filters?.dateTo) params.set("date_to", filters.dateTo);
  if (filters?.q) params.set("q", filters.q);
  return params;
};

export async function fetchAuditEvents(
  scope: "super-admin" | "org-admin",
  filters?: AuditEventFilters,
): Promise<AuditEventPage> {
  const params = auditEventSearchParams(filters);
  const res = await fetch(`/api/${scope}/audit-events?${params.toString()}`);
  if (res.status === 401) throw new AuthError("Not authenticated");
  if (!res.ok) throw new Error(await parseApiErrorDetail(res, "Errore nel caricamento del registro attività"));
  return res.json();
}

export async function downloadAuditEventsCsv(
  scope: "super-admin" | "org-admin",
  filters?: AuditEventFilters,
): Promise<void> {
  const params = auditEventSearchParams(filters);
  params.delete("cursor");
  params.delete("limit");
  return downloadAuthenticatedFile(
    `/api/${scope}/audit-events/export.csv?${params.toString()}`,
    scope === "super-admin" ? "registro-audit.csv" : "registro-attivita.csv",
    "Impossibile esportare il registro attività",
  );
}
