// API domain module: sharedDocuments. Generated from the Phase 4 api.ts surface without semantic changes.
import { AuthError, downloadAuthenticatedFile, fetch, parseApiErrorDetail } from "./http";
import type { AccountingShareLink } from "./superAdminAccounting";
import { withSwrCache } from "../swrCache";

export type OrgSharedDocumentKind = "general" | "accounting";

export type OrgAdminNotification = {
  id: number;
  type: "document_general" | "document_accounting" | "low_cards" | "form_submission" | "booking_request" | string;
  title: string;
  body: string;
  href: string;
  is_read: boolean;
  created_at: string | null;
  read_at: string | null;
};

export type OrgSharedDocumentItem = {
  id: number;
  title: string;
  description: string | null;
  kind: OrgSharedDocumentKind;
  created_at: string | null;
  original_filename: string;
  mime_type: string | null;
  size_bytes: number | null;
  download_url: string;
};

export async function fetchOrgAdminSharedDocuments(
  kind: OrgSharedDocumentKind,
): Promise<{ items: OrgSharedDocumentItem[]; total: number }> {
  const sp = new URLSearchParams();
  sp.set("kind", kind);
  const res = await fetch(`/api/org-admin/shared-documents?${sp.toString()}`);
  if (res.status === 401) throw new AuthError("Not authenticated");
  if (res.status === 403) throw new Error(await parseApiErrorDetail(res, "Accesso negato"));
  if (!res.ok) throw new Error(await parseApiErrorDetail(res, "Errore nel caricamento documenti"));
  return res.json();
}

export async function downloadOrgAdminSharedDocument(
  document: Pick<OrgSharedDocumentItem, "download_url" | "original_filename">,
): Promise<void> {
  await downloadAuthenticatedFile(
    document.download_url,
    document.original_filename || "documento",
    "Impossibile scaricare il documento",
  );
}

export type OrgAdminAccountingDocument = {
  id: number;
  title: string;
  description: string | null;
  created_at: string | null;
  updated_at: string | null;
  original_filename: string;
  mime_type: string | null;
  file_size: number | null;
  preview_enabled: boolean;
  preview_available: boolean;
  is_share_enabled: boolean;
  folder: {
    id: number;
    name: string;
    slug: string;
    year: number | null;
    sort_order: number;
  } | null;
  category: {
    id: number;
    code: string;
    name: string;
    is_system: boolean;
    sort_order: number;
  } | null;
  download_url: string;
  preview_url: string | null;
  open_url: string;
  share_links: AccountingShareLink[];
};

export type OrgAdminAccountingArchiveCategory = {
  id: number;
  code: string;
  name: string;
  is_system: boolean;
  sort_order: number;
  documents: OrgAdminAccountingDocument[];
};

export type OrgAdminAccountingArchiveFolder = {
  id: number;
  name: string;
  slug: string;
  year: number | null;
  sort_order: number;
  document_count: number;
  categories: OrgAdminAccountingArchiveCategory[];
};

export type OrgAdminAccountingArchiveResponse = {
  items: OrgAdminAccountingArchiveFolder[];
  filters: {
    folders: Array<{ id: number; name: string; year: number | null; slug: string }>;
    categories: Array<{ id: number; name: string; code: string; is_system: boolean }>;
    selected_folder_id: number | null;
    selected_category_id: number | null;
    query: string | null;
  };
  total_documents: number;
};

export async function fetchOrgAdminAccountingArchive(params?: {
  q?: string;
  folderId?: number;
  categoryId?: number;
}): Promise<OrgAdminAccountingArchiveResponse> {
  const sp = new URLSearchParams();
  if (params?.q) sp.set("q", params.q);
  if (params?.folderId != null) sp.set("folder_id", String(params.folderId));
  if (params?.categoryId != null) sp.set("category_id", String(params.categoryId));
  const res = await fetch(`/api/org-admin/accounting/archive${sp.toString() ? `?${sp.toString()}` : ""}`);
  if (res.status === 401) throw new AuthError("Not authenticated");
  if (res.status === 403) throw new Error(await parseApiErrorDetail(res, "Accesso negato"));
  if (!res.ok) throw new Error(await parseApiErrorDetail(res, "Errore caricamento archivio accounting"));
  return res.json();
}

export async function downloadOrgAdminAccountingDocument(
  document: Pick<OrgAdminAccountingDocument, "download_url" | "original_filename">,
): Promise<void> {
  await downloadAuthenticatedFile(
    document.download_url,
    document.original_filename || "documento",
    "Impossibile scaricare il documento contabile",
  );
}

export async function createOrgAdminAccountingShareLink(
  documentId: number,
  input?: { expiresInDays?: number | null },
): Promise<{ share_link: AccountingShareLink }> {
  const res = await fetch(`/api/org-admin/accounting/documents/${documentId}/share-links`, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({
      expires_in_days: input?.expiresInDays ?? null,
    }),
  });
  if (res.status === 401) throw new AuthError("Not authenticated");
  if (res.status === 404) throw new Error("Documento accounting non trovato");
  if (!res.ok) throw new Error(await parseApiErrorDetail(res, "Errore creazione link accounting"));
  return res.json();
}

export async function fetchOrgAdminAccountingShareLinks(
  documentId: number,
): Promise<{ items: AccountingShareLink[]; total: number }> {
  const res = await fetch(`/api/org-admin/accounting/documents/${documentId}/share-links`);
  if (res.status === 401) throw new AuthError("Not authenticated");
  if (res.status === 404) throw new Error("Documento accounting non trovato");
  if (!res.ok) throw new Error(await parseApiErrorDetail(res, "Errore caricamento link accounting"));
  return res.json();
}

export async function revokeOrgAdminAccountingShareLink(
  shareLinkId: number,
): Promise<{ ok: boolean; share_link_id: number }> {
  const res = await fetch(`/api/org-admin/accounting/share-links/${shareLinkId}/revoke`, {
    method: "POST",
  });
  if (res.status === 401) throw new AuthError("Not authenticated");
  if (res.status === 404) throw new Error("Link di condivisione non trovato");
  if (!res.ok) throw new Error(await parseApiErrorDetail(res, "Errore revoca link accounting"));
  return res.json();
}

export async function fetchOrgAdminNotifications(
  limit = 20,
): Promise<{ items: OrgAdminNotification[]; unread_count: number }> {
  const sp = new URLSearchParams();
  sp.set("limit", String(limit));
  return withSwrCache(`org-admin:notifications:${limit}`, 30_000, async () => {
    const res = await fetch(`/api/org-admin/notifications?${sp.toString()}`);
    if (res.status === 401) throw new AuthError("Not authenticated");
    if (!res.ok) throw new Error(await parseApiErrorDetail(res, "Errore nel caricamento notifiche"));
    return res.json();
  });
}

export async function fetchOrgAdminUnreadNotificationCount(): Promise<{ unread_count: number }> {
  return withSwrCache("org-admin:unread-count", 30_000, async () => {
    const res = await fetch("/api/org-admin/notifications/unread-count");
    if (res.status === 401) throw new AuthError("Not authenticated");
    if (!res.ok) throw new Error(await parseApiErrorDetail(res, "Errore nel caricamento badge notifiche"));
    return res.json();
  });
}

export async function markOrgAdminNotificationRead(
  notificationId: number,
): Promise<{ ok: boolean; notification: OrgAdminNotification }> {
  const res = await fetch(`/api/org-admin/notifications/${notificationId}/read`, {
    method: "POST",
  });
  if (res.status === 401) throw new AuthError("Not authenticated");
  if (res.status === 404) throw new Error("Notifica non trovata");
  if (!res.ok) throw new Error(await parseApiErrorDetail(res, "Errore aggiornamento notifica"));
  return res.json();
}

export async function markAllOrgAdminNotificationsRead(): Promise<{ ok: boolean; updated: number }> {
  const res = await fetch("/api/org-admin/notifications/read-all", {
    method: "POST",
  });
  if (res.status === 401) throw new AuthError("Not authenticated");
  if (!res.ok) throw new Error(await parseApiErrorDetail(res, "Errore aggiornamento notifiche"));
  return res.json();
}

export async function deleteOrgAdminNotification(
  notificationId: number,
): Promise<{ ok: boolean; deleted_notification_id: number; was_unread: boolean }> {
  const res = await fetch(`/api/org-admin/notifications/${notificationId}`, {
    method: "DELETE",
  });
  if (res.status === 401) throw new AuthError("Not authenticated");
  if (res.status === 404) throw new Error("Notifica non trovata");
  if (!res.ok) throw new Error(await parseApiErrorDetail(res, "Errore eliminazione notifica"));
  return res.json();
}
