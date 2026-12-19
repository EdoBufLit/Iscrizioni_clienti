import { useEffect, useRef, useState } from "react";
import { useSearchParams } from "react-router-dom";
import {
  memberPublications,
  consultDocument,
  type DeliveredDocument,
} from "../../lib/api";
import { download, Loading, Pdf, Sheet, useRead } from "../modulistica/shared";
import { deliveryStatus } from "../modulistica/Delivery";
import "../modulistica/modulistica.css";

export default function MyDocuments() {
  const [params, setParams] = useSearchParams();
  const target = params.get("publication");
  const [search, find] = useState("");
  const [category, filter] = useState("");
  const [pending, toggle] = useState(false);
  const [page, move] = useState(0);
  const [revision, reload] = useState(0);
  const [busy, setBusy] = useState(false);
  const [error, report] = useState("");
  const [preview, show] = useState<{ file: Blob; title: string }>();
  const task = useRef<AbortController | undefined>(undefined);
  useEffect(() => () => task.current?.abort(), []);
  const query = new URLSearchParams({
    q: search,
    category,
    pending: String(pending),
    offset: String(page * 10),
  });
  if (target) query.set("publication", target);
  const result = useRead(
    (s) => memberPublications(query.toString(), s),
    query.toString() + ":" + revision,
    true,
    search ? 250 : 0,
  );
  const data = result.value;
  async function open(
    doc: DeliveredDocument,
    action: "preview" | "download" | "confirm",
  ) {
    if (busy) return;
    report("");
    setBusy(true);
    const ctrl = new AbortController();
    task.current = ctrl;
    try {
      const file = await consultDocument(doc.id, action, ctrl.signal);
      if (ctrl.signal.aborted) return;
      if (file && action === "preview") show({ file, title: doc.title });
      if (file && action === "download")
        download(file, "documento-" + doc.id + ".pdf");
      if (action === "confirm") {
        toggle(false);
        move(0);
      }
      reload((n) => n + 1);
    } catch (e) {
      if (!ctrl.signal.aborted) report((e as Error).message);
    } finally {
      if (!ctrl.signal.aborted) setBusy(false);
    }
  }
  return (
    <section className="surface p-4 md-ui md-stack" aria-labelledby="mine">
      <h2 id="mine">I miei documenti</h2>
      {target ? (
        <button
          onClick={() => {
            params.delete("publication");
            setParams(params);
          }}
        >
          Mostra tutti i documenti
        </button>
      ) : (
        <div className="md-tools">
          <input
            className="md-search"
            type="search"
            aria-label="Cerca nei miei documenti"
            placeholder="Cerca per titolo"
            value={search}
            onChange={(e) => {
              find(e.target.value);
              move(0);
            }}
          />
          <select
            aria-label="Categoria documento"
            value={category}
            onChange={(e) => {
              filter(e.target.value);
              move(0);
            }}
          >
            <option value="">Tutte le categorie</option>
            {Array.from(new Set([...(data?.categories || []), category]))
              .filter(Boolean)
              .map((c) => (
                <option key={c}>{c}</option>
              ))}
          </select>
          <button
            aria-pressed={pending}
            className={pending ? "md-primary" : ""}
            onClick={() => {
              toggle(!pending);
              move(0);
            }}
          >
            Da confermare
          </button>
        </div>
      )}
      {error && <p role="alert">{error}</p>}
      {!data ? (
        <Loading error={result.error} />
      ) : !data.total ? (
        <p>
          {target
            ? "Documento non disponibile. Verifica di aver selezionato la tessera corretta."
            : "Nessun documento disponibile per questa selezione."}
        </p>
      ) : (
        <>
          {data.items.map((doc) => (
            <article
              className="border-t pt-3 space-y-2 break-words"
              key={doc.id}
            >
              <h3 className="font-semibold">{doc.title}</h3>
              <p>
                {data.organization} · {doc.category}{" "}
                {doc.year && " · " + doc.year}
              </p>
              <p className="text-sm" aria-live="polite">
                {!doc.viewed_at && !doc.downloaded_at && "Da leggere · "}{deliveryStatus(doc)}
              </p>
              <div className="md-tools">
                <button disabled={busy} onClick={() => open(doc, "preview")}>
                  Anteprima
                </button>
                <button disabled={busy} onClick={() => open(doc, "download")}>
                  Scarica PDF
                </button>
                {doc.required && !doc.confirmed_at && (
                  <button
                    className="md-primary"
                    disabled={busy || !(doc.viewed_at || doc.downloaded_at)}
                    onClick={() => open(doc, "confirm")}
                  >
                    Conferma presa visione
                  </button>
                )}
              </div>
              {doc.required && !doc.confirmed_at && (
                <small>
                  Apri o scarica il PDF prima di confermare. La presa visione
                  registra solo la consultazione.
                </small>
              )}
            </article>
          ))}
          {data.total > 10 && (
            <div className="md-tools">
              <button disabled={!page} onClick={() => move(page - 1)}>
                Indietro
              </button>
              {page + 1} / {Math.ceil(data.total / 10)}
              <button
                disabled={(page + 1) * 10 >= data.total}
                onClick={() => move(page + 1)}
              >
                Avanti
              </button>
            </div>
          )}
        </>
      )}
      {preview && (
        <Sheet wide title={preview.title} close={() => show(undefined)}>
          <Pdf file={preview.file} name={preview.title} />
        </Sheet>
      )}
    </section>
  );
}
