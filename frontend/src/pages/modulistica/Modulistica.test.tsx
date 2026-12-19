import {
  cleanup,
  fireEvent,
  render,
  screen,
  waitFor,
} from "@testing-library/react";
import { MemoryRouter } from "react-router-dom";
import { afterEach, describe, expect, it, vi } from "vitest";
import Modulistica from "./Modulistica";
import { modulistica } from "../../lib/api";

const base = "/api/org-admin/modulistica";
const sample = {
  id: 7,
  revision: 3,
  available: true,
  global_model: false,
  favorite: false,
  uses: 3,
  created_at: "2026-12-19T10:00:00Z",
  spec: {
    name: "Verbale",
    category: "Assemblee",
    subject: "org",
    description: "Facsimile",
    fields: [],
    optional: [],
    margin: 20,
    header: "",
    footer: "",
    blocks: [
      {
        kind: "title",
        text: "Verbale",
        condition: "",
        columns: [],
        align: "left",
      },
    ],
  },
};
const registry = {
  variables: [],
  columns: {},
  statuses: { active: "Attivo" },
  limit: 500,
};
function mount(path: string, globalCatalog = false) {
  const request = vi.fn(async (url: string, options?: RequestInit) => {
    if (url.endsWith("/registry")) return Response.json(registry);
    if (url.endsWith("/templates")) return Response.json([sample]);
    if (url.endsWith("/versions"))
      return Response.json([sample, { ...sample, revision: 2 }]);
    if (url.includes("/documents?"))
      return Response.json({
        items: [],
        total: 0,
        generated: 0,
        categories: ["Storico"],
      });
    if (url.includes("/members?"))
      return Response.json({
        items: [{ id: 8, name: "Socio sintetico" }],
        total: 1,
      });
    if (url.endsWith("/preview"))
      return Response.json({ detail: "Dati mancanti: Luogo" }, { status: 422 });
    if (options?.method === "POST" || options?.method === "PUT")
      return Response.json({ id: 7 });
    throw Error("Percorso imprevisto " + url);
  });
  vi.stubGlobal("fetch", request);
  render(
    <MemoryRouter initialEntries={[path]}>
      <Modulistica globalCatalog={globalCatalog} />
    </MemoryRouter>,
  );
  return request;
}
afterEach(() => {
  cleanup();
  vi.unstubAllGlobals();
});
describe("Modulistica", () => {
  it("carica i modelli una volta, salva la bozza senza socio e mostra i dati mancanti", async () => {
    const request = mount("/?tab=genera&model=7");
    fireEvent.click(await screen.findByText("Anteprima"));
    expect(await screen.findByRole("alert")).toHaveTextContent(
      "Dati mancanti: Luogo",
    );
    expect(screen.queryByText("Conferma e genera")).not.toBeInTheDocument();
    expect(
      request.mock.calls.filter(([url]) => url.endsWith("/templates")),
    ).toHaveLength(1);
    fireEvent.click(screen.getByText("Salva bozza"));
    await waitFor(() =>
      expect(request).toHaveBeenCalledWith(
        base + "/drafts",
        expect.objectContaining({ method: "POST" }),
      ),
    );
    expect(
      JSON.parse(
        request.mock.calls.find(([p]) => p.endsWith("/drafts"))![1]!
          .body as string,
      ),
    ).toMatchObject({ member_ids: [], revision: 3 });
  });
  it("consulta e ripristina una versione esplicita", async () => {
    const request = mount("/?tab=modelli");
    fireEvent.click(await screen.findByLabelText("Opzioni Verbale"));
    fireEvent.click(screen.getByText("Versioni"));
    fireEvent.click(await screen.findByText("Ripristina"));
    await waitFor(() =>
      expect(request).toHaveBeenCalledWith(
        base + "/templates/7/restore/2?expected=3",
        expect.objectContaining({ method: "POST" }),
      ),
    );
  });
  it("il catalogo globale non richiede documenti privati", async () => {
    const request = mount("/?tab=archivio", true);
    await screen.findByText("Modifica");
    expect(screen.queryByText("Archivio")).not.toBeInTheDocument();
    expect(
      request.mock.calls.every(([url]) =>
        url.startsWith("/api/super-admin/modulistica/"),
      ),
    ).toBe(true);
  });
  it("applica il filtro socio e offre uno stato vuoto utilizzabile", async () => {
    const request = mount("/?tab=archivio&member_id=8");
    await screen.findByText("Nessun documento");
    expect(
      request.mock.calls.some(([url]) => url.includes("member_id=8")),
    ).toBe(true);
    fireEvent.click(screen.getByText("Socio #8 ×"));
    await waitFor(() =>
      expect(
        request.mock.calls.filter(([url]) => url.includes("/documents?")),
      ).toHaveLength(2),
    );
  });
  it("mantiene le categorie storiche nei filtri anche dopo una revisione", async () => {
    const request = mount("/?tab=archivio");
    await screen.findByRole("option", { name: "Storico" });
    const category = screen.getByLabelText("Categoria");
    fireEvent.change(category, { target: { value: "Storico" } });
    expect(category).toHaveValue("Storico");
    await waitFor(() =>
      expect(
        request.mock.calls.some(([url]) => url.includes("category=Storico")),
      ).toBe(true),
    );
  });
  it("invia una sola richiesta per il lotto e riprova tramite job", async () => {
    const request = vi.fn(async () => Response.json({ id: 42 }));
    vi.stubGlobal("fetch", request);
    const api = modulistica();
    const selection = {
      template_id: 7,
      revision: 1,
      member_ids: [9, 10, 11],
      values: {},
    };
    await api.generate(selection, "unique-test-key");
    expect(request).toHaveBeenCalledTimes(1);
    expect(request).toHaveBeenCalledWith(
      base + "/jobs",
      expect.objectContaining({
        body: JSON.stringify({ ...selection, request_key: "unique-test-key" }),
      }),
    );
    await api.retry(42);
    expect(request).toHaveBeenLastCalledWith(
      base + "/jobs/42/retry",
      expect.objectContaining({ method: "POST" }),
    );
  });
});
