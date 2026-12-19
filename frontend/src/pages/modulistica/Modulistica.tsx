import { lazy, Suspense, useEffect, useMemo, useRef, useState } from "react";
import { useSearchParams } from "react-router-dom";
import { Link } from "react-router-dom";
import { modulistica, type DocModel } from "../../lib/api";
import { PageHeader } from "../org-admin/components/OrgAdminPrimitives";
import {
  Context,
  Loading,
  Pdf,
  Sheet,
  download,
  useRead,
  type Workspace,
} from "./shared";
import { Catalog, Overview } from "./Catalog";
import Archive from "./Archive";
import Generate from "./Generate";
import "./modulistica.css";

const Editor = lazy(() => import("./Editor"));
const tabs = {
  panoramica: "Panoramica",
  modelli: "Modelli",
  genera: "Generazione documenti",
  archivio: "Archivio",
};

export default function Modulistica({
  globalCatalog = false,
}: {
  globalCatalog?: boolean;
}) {
  const [params, setParams] = useSearchParams();
  const tab = globalCatalog ? "modelli" : params.get("tab") || "panoramica";
  const [revision, setRevision] = useState(0);
  const [editing, edit] = useState<DocModel | "new" | null>(null);
  const [preview, setPreview] = useState<{ file: Blob; name: string }>();
  const [busy, setBusy] = useState(false);
  const lock = useRef(false);
  const [error, setError] = useState("");
  const [notice, notify] = useState("");
  const api = useMemo(() => modulistica(globalCatalog), [globalCatalog]);
  const registry = useRead(api.registry, String(globalCatalog));
  const catalog = useRead(api.templates, globalCatalog + "-" + revision);
  const [models, setModels] = useState<DocModel[]>();
  useEffect(() => {
    if (catalog.value) setModels(catalog.value);
  }, [catalog.value]);
  useEffect(() => {
    if (notice) {
      const timer = setTimeout(() => notify(""), 3500);
      return () => clearTimeout(timer);
    }
  }, [notice]);
  const go: Workspace["go"] = (key, extra) => {
    edit(null);
    setParams({ tab: key, ...extra });
  };
  const run: Workspace["run"] = async (work, success) => {
    if (lock.current) return;
    lock.current = true;
    setBusy(true);
    notify("");
    try {
      await work();
      if (success) notify(success);
    } catch (e) {
      setError(e instanceof Error ? e.message : "Operazione non riuscita");
    } finally {
      lock.current = false;
      setBusy(false);
    }
  };
  const refresh = () => setRevision((v) => v + 1);
  const failure = registry.error || catalog.error;
  return (
    <div className="md-ui md-page">
      {!editing && (
        <>
          <PageHeader
            title={globalCatalog ? "Modulistica globale" : "Modulistica"}
            actions={
              tab === "modelli" ? (
                <button className="md-primary" onClick={() => edit("new")}>
                  + Nuovo modello
                </button>
              ) : tab !== "genera" ? (
                <button className="md-primary" onClick={() => go("genera")}>
                  + Crea documento
                </button>
              ) : null
            }
          />
          {!globalCatalog && (
            <nav className="md-tabs" aria-label="Modulistica">
              {Object.entries(tabs).map(([key, label]) => (
                <button
                  key={key}
                  aria-current={key === tab ? "page" : undefined}
                  onClick={() => go(key)}
                >
                  {key === "genera" ? (
                    <>
                      <span className="md-long">{label}</span>
                      <span className="md-short">Genera</span>
                    </>
                  ) : (
                    label
                  )}
                </button>
              ))}
              <Link
                className="md-link my-auto whitespace-nowrap"
                to="/org-admin/assistenza?article=generare"
              >
                Come funziona?
              </Link>
            </nav>
          )}
        </>
      )}
      {failure || !registry.value || !models ? (
        <Loading error={failure} />
      ) : (
        <Context.Provider
          value={{
            api,
            globalCatalog,
            models,
            registry: registry.value,
            go,
            busy,
            run,
            refresh,
            preview: (file, name) => setPreview({ file, name }),
          }}
        >
          {editing ? (
            <Suspense fallback={<Loading />}>
              <Editor
                model={editing === "new" ? undefined : editing}
                close={() => edit(null)}
              />
            </Suspense>
          ) : tab === "modelli" ? (
            <Catalog edit={edit} />
          ) : tab === "genera" ? (
            <Generate key={params.toString()} params={params} />
          ) : tab === "archivio" ? (
            <Archive
              allocation={Number(params.get("allocation_id")) || undefined}
              member={Number(params.get("member_id")) || undefined}
              revision={revision}
            />
          ) : (
            <Overview />
          )}
        </Context.Provider>
      )}
      {preview && (
        <Sheet
          title={preview.name}
          close={() => setPreview(undefined)}
          wide
          footer={
            <button
              className="md-primary"
              onClick={() => download(preview.file, "documento.pdf")}
            >
              Scarica PDF
            </button>
          }
        >
          <Pdf file={preview.file} name={preview.name} />
        </Sheet>
      )}
      {error && (
        <Sheet
          title="Operazione non completata"
          close={() => setError("")}
          footer={<button onClick={() => setError("")}>Chiudi</button>}
        >
          <p role="alert">{error}</p>
        </Sheet>
      )}
      {(busy || notice) && (
        <div className="md-flash" role="status">
          {busy ? "Elaborazione…" : notice}
        </div>
      )}
    </div>
  );
}
