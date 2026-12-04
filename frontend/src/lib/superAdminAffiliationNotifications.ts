import { apiFetch, AuthError } from "./api";

const endpoint = "/api/super-admin/affiliation-notifications";

export type SuperAdminAffiliationNotice = {
  id: number;
  application_id: number;
  organization_name: string;
  payment_status: string | null;
  created_at: string;
  is_read: boolean;
};

export type SuperAdminAffiliationNoticeFeed = {
  items: SuperAdminAffiliationNotice[];
  unread_count: number;
};

export async function fetchAffiliationNotices(
  signal: AbortSignal,
): Promise<SuperAdminAffiliationNoticeFeed> {
  const response = await apiFetch(endpoint, { signal });
  if ([401, 403].includes(response.status)) throw new AuthError("Sessione scaduta.");
  if (!response.ok) throw new Error("Impossibile caricare le notifiche.");
  return response.json();
}

export async function markAffiliationNoticeRead(id: number): Promise<void> {
  const response = await apiFetch(`${endpoint}/${id}/read`, { method: "POST" });
  if ([401, 403].includes(response.status)) throw new AuthError("Sessione scaduta.");
  if (!response.ok) throw new Error("Impossibile segnare la notifica come letta.");
}
