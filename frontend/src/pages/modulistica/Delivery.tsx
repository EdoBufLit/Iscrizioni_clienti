import { useState, useEffect, useCallback } from "react";
import type { ArchiveDoc, Publication } from "../../lib/api";
import { useRead, useWorkspace, Loading, Pager } from "./shared";

const time = (v: string) =>
  new Date(v).toLocaleString("it-IT", {
    dateStyle: "medium",
    timeStyle: "short",
  });
export function deliveryStatus(p: Publication) {
  return [
    p.revoked_at
      ? "Pubblicazione revocata · " + time(p.revoked_at)
      : "Pubblicato · " + time(p.published_at),
    p.viewed_at && "Visualizzato · " + time(p.viewed_at),
    p.downloaded_at && "Scaricato · " + time(p.downloaded_at),
    p.confirmed_at
      ? "Presa visione confermata · " + time(p.confirmed_at)
      : p.required && !p.revoked_at && "Presa visione richiesta",
  ]
    .filter(Boolean)
    .join(" · ");
}

function Requirement({
  value,
  set,
}: {
  value: boolean;
  set: (v: boolean) => void;
}) {
  return (
    <label className="md-tools">
      <input
        type="checkbox"
        checked={value}
        onChange={(e) => set(e.target.checked)}
      />
      Richiedi presa visione
    </label>
  );
}

export function Delivery({ doc }: { doc: ArchiveDoc }) {
  const [revision, update] = useState(0);
  const refresh = useCallback(() => update((n) => n + 1), []);
  return (
    <>
      <Individual key={revision} doc={doc} />
      {doc.job_id && !doc.archived && <Batch id={doc.job_id} onDone={refresh} />}
    </>
  );
}

function Individual({ doc }: { doc: ArchiveDoc }) {
  const { api, busy, run } = useWorkspace();
  const [required, set] = useState(false);
  const [updated, save] = useState<Publication>();
  const state = useRead((s) => api.publication(doc.id, s), String(doc.id));
  const p = updated || state.value;
  if (p === undefined) return <Loading error={state.error} />;
  function change(action: "publish" | "revoke" | "notify" | "email") {
    run(
      async () =>
        save(await api.changePublication(doc.id, action, p?.id, required)),
      {
        publish: "Documento pubblicato",
        revoke: "Pubblicazione revocata",
        notify: "Notifica inviata",
        email: "Email in coda",
      }[action],
    );
  }
  return (
    <fieldset className="md-stack" disabled={busy}>
      <legend>Area socio · {doc.subjects[0]?.name}</legend>
      <small>{p ? deliveryStatus(p) : "Privato"}</small>
      {!doc.archived &&
        (p && !p.revoked_at ? (
          <>
            <small>
              Archiviando il PDF revochi anche la pubblicazione. L’email
              contiene solo il link all’area riservata.
            </small>
            <div className="md-tools">
              <button onClick={() => change("notify")}>
                {p.notified_at ? "Reinvia notifica" : "Notifica al socio"}
              </button>
              <button onClick={() => change("email")}>
                Invia tramite email
              </button>
              <button className="md-danger" onClick={() => change("revoke")}>
                Revoca pubblicazione
              </button>
            </div>
          </>
        ) : (
          doc.subjects.length === 1 && (
            <>
              <Requirement value={required} set={set} />
              <button onClick={() => change("publish")}>
                Pubblica nell’area socio
              </button>
            </>
          )
        ))}
    </fieldset>
  );
}

export function Batch({ id, onDone }: { id: number; onDone?: () => void }) {
  const { api, busy, run } = useWorkspace();
  const [open, show] = useState(false);
  const [required, set] = useState(false);
  const [page, move] = useState(0);
  const [revision, update] = useState(0);
  const reload = () => update((n) => n + 1);
  const result = useRead(
    (s) => api.recipients(id, page, s),
    [id, page, revision].join("-"),
    open,
  );
  const data = result.value;
  const batch = data?.batch;
  useEffect(() => {
    if (!batch) return;
    if (batch.done) {
      onDone?.();
      return;
    }
    const timer = setTimeout(reload, 1800);
    return () => clearTimeout(timer);
  }, [batch, onDone]);
  return (
    <div className="md-stack w-full">
      <button aria-expanded={open} onClick={() => show(!open)}>
        {open ? "Chiudi destinatari" : "Pubblicazione ed esiti"}
      </button>
      {open &&
        (!data ? (
          <Loading error={result.error} />
        ) : (
          <>
            <strong>
              {data.published} pubblicati · {data.confirmed} prese visione su{" "}
              {data.required} richieste
            </strong>
            {batch && (
              <p role="status">
                {batch.done ? "Operazione conclusa" : "In corso"} ·{" "}
                {batch.succeeded} pubblicati · {batch.skipped} esclusi
              </p>
            )}
            <div className="max-h-64 overflow-y-auto" tabIndex={0}>
              {data.items.map(
                ({ name, member_id, document_id, publication: p }) => (
                  <div key={document_id} className="border-b py-2">
                    {name} #{member_id} · PDF #{document_id}
                    <small className="block">
                      {p ? deliveryStatus(p) : "Da pubblicare"}
                    </small>
                    {p?.required && !p.confirmed_at && !p.revoked_at && (
                      <button
                        disabled={busy}
                        onClick={() =>
                          run(async () => {
                            await api.changePublication(
                              document_id,
                              "notify",
                              p.id,
                            );
                            reload();
                          }, "Notifica inviata")
                        }
                      >
                        Invia promemoria
                      </button>
                    )}
                  </div>
                ),
              )}
            </div>
            <Pager page={page} total={data.total} setPage={move} />
            {!!data.eligible && (!batch || batch.done) && (
              <>
                <small>
                  Solo i PDF individuali mai pubblicati di questa generazione. I
                  documenti revocati restano privati.
                </small>
                <Requirement value={required} set={set} />
                <button
                  disabled={busy}
                  className="md-primary"
                  onClick={() =>
                    run(async () => {
                      await api.publishBatch(id, data.token, required);
                      reload();
                    }, "Pubblicazione in coda")
                  }
                >
                  Conferma pubblicazione di {data.eligible} PDF
                </button>
              </>
            )}
            <button onClick={reload}>Aggiorna esiti</button>
          </>
        ))}
    </div>
  );
}
