import { apiFetch, parseApiErrorDetail } from "./http";

export type HelpCategory = {
  id: string;
  title: string;
  position: number;
  published: boolean;
};
export type HelpArticle = HelpCategory & {
  body: string;
  featured: boolean;
  category_id: string;
  target: string;
};
export type HelpPage = {
  targets: Record<string, string>;
  categories: HelpCategory[];
  items: HelpArticle[];
  related: Pick<HelpArticle, "id" | "title">[];
  total: number;
};

export async function fetchHelp(
  manage: boolean,
  query: string,
  signal: AbortSignal,
): Promise<HelpPage> {
  const res = await apiFetch(
    "/api/" + (manage ? "super-admin" : "org-admin") + "/help?" + query,
    { signal, cache: "no-store" },
  );
  if (!res.ok)
    throw new Error(await parseApiErrorDetail(res, "Guide non disponibili"));
  return res.json();
}

export async function saveHelp(
  entry: HelpArticle | HelpCategory,
): Promise<HelpArticle | HelpCategory> {
  const { id, ...body } = entry;
  const res = await apiFetch(
    "/api/super-admin/help/" +
      ("body" in entry ? "articles" : "categories") +
      "/" +
      encodeURIComponent(id),
    {
      method: "PUT",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify(body),
    },
  );
  if (!res.ok)
    throw new Error(await parseApiErrorDetail(res, "Salvataggio non riuscito"));
  return res.json();
}
