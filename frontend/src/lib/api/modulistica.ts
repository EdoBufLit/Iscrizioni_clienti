import { apiFetch, AuthError, parseApiErrorDetail } from "./http";

export type DocSubject = "org" | "member" | "group" | "other";
export interface DocBlock {
  kind:
    | "title"
    | "paragraph"
    | "list"
    | "numbered"
    | "table"
    | "members"
    | "line"
    | "break"
    | "logo"
    | "signature";
  text: string;
  align: "left" | "center" | "right" | "justify";
  bold: boolean;
  italic: boolean;
  underline: boolean;
  condition: string;
  columns: string[];
}
export type DocField = {
  key: string;
  label: string;
  type: "date" | "text" | "money";
  required: boolean;
};
export interface DocSpec {
  name: string;
  category: string;
  description: string;
  subject: DocSubject;
  blocks: DocBlock[];
  fields: DocField[];
  optional: string[];
  margin: number;
  header: string;
  footer: string;
  logo: boolean;
  numbering: boolean;
}
export interface DocModel {
  id: number;
  revision: number;
  global_model: boolean;
  payment_receipt?: boolean;
  available: boolean;
  favorite: boolean;
  uses: number;
  created_at: string;
  spec: DocSpec;
}
export type DocValues = Record<string, string>;
export interface DocRegistry {
  variables: {
    name: string;
    description: string;
    category: string;
    type: string;
    origin: string;
    authorization: string;
  }[];
  columns: DocValues;
  statuses: DocValues;
  limit: number;
}
export interface DocSelection {
  template_id: number;
  revision: number;
  title?: string | null;
  member_ids: number[];
  values: DocValues;
  receipt_version?: number;
  allocation_id?: number | null;
}
export type DocPerson = { id: number; name: string; card?: number | null };
export interface DocJob {
  id: number;
  state: "queued" | "running" | "done" | "partial" | "failed";
  total: number;
  succeeded: number;
  attempts: number;
  errors: { index: number; ids: number[]; message: string }[];
  documents: number[];
}
export interface Publication {
  id: number;
  required: boolean;
  published_at: string;
  viewed_at: string | null;
  downloaded_at: string | null;
  confirmed_at: string | null;
  revoked_at: string | null;
  notified_at: string | null;
  emailed_at: string | null;
}
type Recipients = Page<{
  name: string;
  member_id: number;
  document_id: number;
  publication: Publication | null;
}> & {
  token: string;
  eligible: number;
  published: number;
  required: number;
  confirmed: number;
  batch: { done: boolean; succeeded: number; skipped: number } | null;
};
export interface ArchiveDoc {
  job_id?: number;
  individual?: boolean;
  id: number;
  template_id: number;
  revision: number;
  name: string;
  title: string;
  category: string;
  number: string | null;
  created_at: string;
  author: string | null;
  status: "draft" | "final";
  archived: boolean;
  size: number | null;
  subjects: DocPerson[];
}
type Key = { id: number };
type Page<T> = { total: number; items: T[] };
type Payment = {
  receipt_id: number;
  version: number;
  method: string;
  description?: string;
  id: number;
  date: string;
  reference: string | null;
  year: number | null;
  amount: number;
  currency: string;
};
export function modulistica(globalCatalog = false) {
  const root = globalCatalog
    ? "/api/super-admin/modulistica"
    : "/api/org-admin/modulistica";
  async function send(
    path: string,
    method: string,
    body?: unknown,
    signal?: AbortSignal,
  ) {
    const res = await apiFetch(root + path, {
      credentials: "same-origin",
      cache: "no-store",
      signal,
      method,
      headers: body ? { "Content-Type": "application/json" } : undefined,
      body: body ? JSON.stringify(body) : undefined,
    });
    if (res.status === 401)
      throw new AuthError("Sessione scaduta. Accedi di nuovo.");
    if (!res.ok)
      throw new Error(
        await parseApiErrorDetail(res, "Controlla i dati inseriti e riprova."),
      );
    return res;
  }
  const read = <T>(path: string, signal?: AbortSignal): Promise<T> =>
    send(path, "GET", undefined, signal).then((r) => r.json());
  const mutate = <T = Key>(
    path: string,
    body?: unknown,
    method = "POST",
  ): Promise<T> => send(path, method, body).then((r) => r.json());
  return {
    publication: (id: number, signal: AbortSignal) =>
      read<Publication | null>("/documents/" + id + "/publication", signal),
    changePublication: (
      id: number,
      action: "publish" | "revoke" | "notify" | "email",
      publication_id?: number,
      required = false,
    ) =>
      mutate<Publication>("/documents/" + id + "/publication", {
        action,
        publication_id,
        required,
      }),
    recipients: (id: number, page: number, signal: AbortSignal) =>
      read<Recipients>(
        "/jobs/" + id + "/recipients?offset=" + page * 12,
        signal,
      ),
    publishBatch: (id: number, token: string, required: boolean) =>
      mutate<{ queued: number }>("/jobs/" + id + "/publish", {
        token,
        required,
      }),
    registry: (signal: AbortSignal) => read<DocRegistry>("/registry", signal),
    templates: (signal: AbortSignal) => read<DocModel[]>("/templates", signal),
    versions: (id: number) =>
      read<DocModel[]>("/templates/" + id + "/versions"),
    save: (spec: DocSpec, model?: DocModel) =>
      model
        ? mutate(
            "/templates/" + model.id,
            { spec, revision: model.revision },
            "PUT",
          )
        : mutate("/templates", spec),
    copy: (id: number) => mutate("/templates/" + id + "/copy"),
    toggle: (
      id: number,
      action: "availability" | "favorite",
      enabled: boolean,
    ) => mutate("/templates/" + id + "/" + action, { enabled }, "PUT"),
    restore: (model: DocModel, revision: number) =>
      mutate(
        "/templates/" +
          model.id +
          "/restore/" +
          revision +
          "?expected=" +
          model.revision,
      ),
    sample: (spec: DocSpec) =>
      send("/sample", "POST", spec).then((r) => r.blob()),
    members: (query: string, signal?: AbortSignal) =>
      read<Page<DocPerson>>("/members?" + query, signal),
    payments: (id: number, signal: AbortSignal, allocation?: number) =>
      read<Payment[]>(
        "/members/" +
          id +
          "/payments" +
          (allocation ? "?allocation_id=" + allocation : ""),
        signal,
      ),
    preview: (body: DocSelection) =>
      send("/preview", "POST", body).then((r) => r.blob()),
    generate: (body: DocSelection, request_key: string, draft_id?: number) =>
      mutate<DocJob>("/jobs", { ...body, request_key, draft_id }),
    job: (id: number, signal?: AbortSignal) =>
      read<DocJob>("/jobs/" + id, signal),
    jobs: (signal: AbortSignal) => read<DocJob[]>("/jobs", signal),
    retry: (id: number) => mutate<DocJob>("/jobs/" + id + "/retry"),
    archive: (query: string, signal: AbortSignal) =>
      read<Page<ArchiveDoc> & { generated: number; categories: string[] }>(
        "/documents?" + query,
        signal,
      ),
    draft: (id: number, signal: AbortSignal) =>
      read<DocSelection>("/drafts/" + id, signal),
    saveDraft: (body: DocSelection, id?: number) =>
      mutate("/drafts" + (id ? "?draft_id=" + id : ""), body),
    duplicate: (id: number) => mutate("/documents/" + id + "/copy"),
    archiveDoc: (id: number, enabled: boolean) =>
      mutate("/documents/" + id + "/archive", { enabled }, "PUT"),
    remove: (id: number) => mutate("/documents/" + id, undefined, "DELETE"),
    pdf: (id: number) =>
      send("/documents/" + id + "/pdf", "GET").then((r) => r.blob()),
    bundle: (ids: number[], format: "zip" | "pdf") =>
      send("/bundle", "POST", { ids, format }).then((r) => r.blob()),
  };
}

export type DeliveredDocument = Publication & {
  title: string;
  category: string;
  year: number | null;
};
export async function memberPublications(
  query: string,
  signal: AbortSignal,
): Promise<
  Page<DeliveredDocument> & { organization: string; categories: string[] }
> {
  const res = await apiFetch("/api/member/publications?" + query, {
    cache: "no-store",
    signal,
  });
  if (!res.ok)
    throw new Error(
      await parseApiErrorDetail(res, "Impossibile caricare i documenti"),
    );
  return res.json();
}
export async function consultDocument(
  id: number,
  action: "preview" | "download" | "confirm",
  signal: AbortSignal,
) {
  const res = await apiFetch("/api/member/publications/" + id + "/" + action, {
    method: "POST",
    cache: "no-store",
    signal,
  });
  if (!res.ok)
    throw new Error(
      await parseApiErrorDetail(res, "Documento non disponibile"),
    );
  return action === "confirm" ? undefined : res.blob();
}
