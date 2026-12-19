import { useEffect, useState } from "react";
import { Delivery, Batch } from "./Delivery";
import type { ArchiveDoc, DocJob } from "../../lib/api";
import {
  dateLabel,
  download,
  Downloads,
  Empty,
  FileMark,
  Loading,
  Pager,
  Sheet,
  useRead,
  useWorkspace,
} from "./shared";

export function DocRow({ doc, open }: { doc: ArchiveDoc; open?: () => void }) {
  const { api, run, preview } = useWorkspace();
  return (
    <>
      <button
        className="md-identity"
        onClick={
          open ||
          (() => run(async () => preview(await api.pdf(doc.id), doc.title)))
        }
      >
        {doc.title}
        <small>
          {doc.subjects.length > 1
            ? doc.subjects.length + " soci"
            : doc.subjects[0]?.name || doc.category}{" "}
          · {dateLabel(doc.created_at)} ·{" "}
          {doc.status === "draft" ? "Bozza" : "PDF"}
        </small>
      </button>
      {open && (
        <div className="md-metadata">
          <span>
            {doc.category} · v{doc.revision}
            <small>{doc.author || "Utente rimosso"}</small>
          </span>
          <span>
            {doc.size ? Math.ceil(doc.size / 1024) + " KiB" : "Bozza"}
            <small>{doc.number || "#" + doc.id}</small>
          </span>
        </div>
      )}
      {doc.size && (
        <button
          aria-label={"Scarica " + doc.title}
          onClick={() =>
            run(async () =>
              download(await api.pdf(doc.id), "documento-" + doc.id + ".pdf"),
            )
          }
        >
          ↓ PDF
        </button>
      )}
      {open && (
        <button aria-label={"Dettagli " + doc.title} onClick={open}>
          •••
        </button>
      )}
    </>
  );
}

const states = {
  queued: "In coda",
  running: "In corso",
  partial: "Parziale",
  failed: "Non completato",
  done: "Completato",
};
export function JobResult({ initial }: { initial: DocJob }) {
  const { api, run, refresh } = useWorkspace();
  const [job, setJob] = useState(initial);
  const [error, setError] = useState("");
  const active = job.state === "queued" || job.state === "running";
  useEffect(() => {
    if (!active) return;
    const ctrl = new AbortController();
    const timer = setTimeout(
      () =>
        api
          .job(job.id, ctrl.signal)
          .then((next) => {
            if (!ctrl.signal.aborted) {
              setJob(next);
              if (!["queued", "running"].includes(next.state)) refresh();
            }
          })
          .catch((e) => {
            if (!ctrl.signal.aborted) setError(e.message);
          }),
      1600,
    );
    return () => {
      clearTimeout(timer);
      ctrl.abort();
    };
  }, [job, active, api]);
  return (
    <div className="md-job">
      <div className="md-tools">
        <strong>Generazione #{job.id}</strong>
        <span role="status">
          {states[job.state]} · {job.succeeded}/{job.total}
        </span>
        {active && (
          <progress value={job.succeeded + job.errors.length} max={job.total} />
        )}
      </div>
      {error && (
        <p role="alert">
          {error}{" "}
          <button
            onClick={() => {
              setJob({ ...job });
              setError("");
            }}
          >
            Aggiorna
          </button>
        </p>
      )}
      {!!job.errors.length && (
        <details>
          <summary>{job.errors.length} errori</summary>
          {job.errors.map((e) => (
            <p key={e.index}>
              N. {e.index + 1} ·{" "}
              {e.ids.length === 1 ? "Socio #" + e.ids[0] + " · " : ""}
              {e.message}
            </p>
          ))}
        </details>
      )}
      <div className="md-tools">
        {job.documents.length === 1 ? (
          <button
            className="md-primary"
            onClick={() =>
              run(async () =>
                download(
                  await api.pdf(job.documents[0]),
                  "documento-" + job.documents[0] + ".pdf",
                ),
              )
            }
          >
            Scarica PDF
          </button>
        ) : (
          <Downloads ids={job.documents} />
        )}
        {!active && job.documents.length > 1 && <Batch id={job.id} />}
        {!active && !!job.errors.length && job.attempts < 3 && (
          <button
            onClick={() => run(async () => setJob(await api.retry(job.id)))}
          >
            Riprova errori
          </button>
        )}
      </div>
    </div>
  );
}
export function JobHistory() {
  const { api } = useWorkspace();
  const [show, setShow] = useState(false);
  const history = useRead(api.jobs, "jobs", show);
  return (
    <>
      <button className="md-link" onClick={() => setShow(true)}>
        Generazioni recenti →
      </button>
      {show && (
        <Sheet title="Generazioni recenti" close={() => setShow(false)}>
          {!history.value ? (
            <Loading error={history.error} />
          ) : history.value.length ? (
            history.value.map((job) => <JobResult key={job.id} initial={job} />)
          ) : (
            <Empty>Nessuna generazione avviata.</Empty>
          )}
        </Sheet>
      )}
    </>
  );
}

export default function Archive({
  allocation,
  member,
  revision,
}: {
  allocation?: number;
  member?: number;
  revision: number;
}) {
  const { api, go, run, refresh, preview } = useWorkspace();
  const [q, search] = useState("");
  const [status, show] = useState("active");
  const [category, filter] = useState("");
  const [order, sort] = useState("recent");
  const [page, setPage] = useState(0);
  const [doc, select] = useState<ArchiveDoc>();
  const [ids, check] = useState<number[]>([]);
  const [confirm, setConfirm] = useState(false);
  const query = new URLSearchParams({
    q,
    status,
    category,
    order,
    limit: "12",
    offset: String(page * 12),
  });
  if (allocation) query.set("allocation_id", String(allocation));
  if (member) query.set("member_id", String(member));
  const response = useRead(
    (s) => api.archive(query.toString(), s),
    query.toString() + ":" + revision,
    true,
    220,
  );
  const data = response.value;
  const [categories, setCategories] = useState<string[]>([]);
  useEffect(() => {
    if (data) setCategories(data.categories || []);
  }, [data]);
  function close() {
    select(undefined);
    setConfirm(false);
  }
  const reload = () => {
    close();
    refresh();
    check([]);
    setPage(0);
  };
  return (
    <>
      <div
        className="md-tools"
        onChange={() => {
          setPage(0);
          check([]);
        }}
      >
        <input
          className="md-search"
          type="search"
          aria-label="Cerca documenti"
          placeholder="Titolo, numero o socio"
          value={q}
          onChange={(e) => search(e.target.value)}
        />
        {allocation ? (
          <button onClick={() => go("archivio")}>
            Abbinamento #{allocation} · Mostra tutti
          </button>
        ) : (
          <select
            aria-label="Stato"
            value={status}
            onChange={(e) => show(e.target.value)}
          >
            <option value="active">In uso</option>
            <option value="draft">Bozze</option>
            <option value="final">Definitivi</option>
            <option value="archived">Archiviati</option>
          </select>
        )}
        <select
          aria-label="Categoria"
          value={category}
          onChange={(e) => filter(e.target.value)}
        >
          <option value="">Categorie</option>
          {Array.from(new Set([...categories, category]))
            .filter(Boolean)
            .map((c) => (
              <option key={c}>{c}</option>
            ))}
        </select>
        <select
          aria-label="Ordina"
          value={order}
          onChange={(e) => sort(e.target.value)}
        >
          <option value="recent">Più recenti</option>
          <option value="old">Meno recenti</option>
          <option value="title">Titolo</option>
          <option value="size">Dimensione</option>
        </select>
      </div>
      <div className="md-tools">
        {member && (
          <button onClick={() => go("archivio")}>Socio #{member} ×</button>
        )}
        <JobHistory />
        {ids.length > 0 && (
          <>
            <button onClick={() => check([])}>
              {ids.length} selezionati ×
            </button>
            <Downloads ids={ids} />
          </>
        )}
      </div>
      {!data ? (
        <Loading error={response.error} />
      ) : !data.items.length ? (
        <Empty>
          <FileMark />
          <h3>Nessun documento</h3>
          <p>Controlla i filtri o crea un documento dal catalogo.</p>
          <button
            onClick={() =>
              go("genera", member ? { member_id: String(member) } : {})
            }
          >
            Crea documento
          </button>
        </Empty>
      ) : (
        <>
          <div className="md-list">
            {data.items.map((d) => (
              <div className="md-row" key={d.id}>
                {d.size ? (
                  <input
                    type="checkbox"
                    aria-label={"Seleziona " + d.title}
                    checked={ids.includes(d.id)}
                    onChange={() =>
                      check(
                        ids.includes(d.id)
                          ? ids.filter((i) => i !== d.id)
                          : [...ids, d.id],
                      )
                    }
                  />
                ) : (
                  <FileMark />
                )}
                <DocRow doc={d} open={() => select(d)} />
              </div>
            ))}
          </div>
          <Pager page={page} total={data.total} setPage={setPage} />
        </>
      )}
      {doc && (
        <Sheet title={doc.title} close={close}>
          <p>
            {doc.category} · {doc.name} · v{doc.revision}
          </p>
          <p>
            {doc.archived ? "Archiviato · " : ""}
            {doc.size
              ? "Definitivo · " + Math.ceil(doc.size / 1024) + " KiB"
              : "Bozza"}{" "}
            · {dateLabel(doc.created_at)} · {doc.author || "Utente rimosso"}
          </p>
          {doc.number && <p>N. {doc.number}</p>}
          {!!doc.subjects.length && (
            <details>
              <summary>Soci associati ({doc.subjects.length})</summary>
              {doc.subjects.map((p) => (
                <p key={p.id}>
                  {p.name} · #{p.id}
                </p>
              ))}
            </details>
          )}
          {doc.size && doc.individual && <Delivery doc={doc} />}
          {confirm ? (
            <>
              <p>Eliminare definitivamente questo documento dall’archivio?</p>
              <div className="md-tools">
                <button onClick={() => setConfirm(false)}>Annulla</button>
                <button
                  className="md-danger"
                  onClick={() =>
                    run(async () => {
                      await api.remove(doc.id);
                      reload();
                    }, "Documento eliminato")
                  }
                >
                  Conferma eliminazione
                </button>
              </div>
            </>
          ) : (
            <div className="md-tools">
              {doc.size ? (
                <button
                  className="md-primary"
                  onClick={() =>
                    run(async () => preview(await api.pdf(doc.id), doc.title))
                  }
                >
                  Anteprima PDF
                </button>
              ) : (
                !doc.archived && (
                  <button
                    onClick={() => go("genera", { draft: String(doc.id) })}
                  >
                    Apri bozza
                  </button>
                )
              )}
              <button
                onClick={() =>
                  run(async () => {
                    const copy = await api.duplicate(doc.id);
                    go("genera", { draft: String(copy.id) });
                  }, "Bozza creata")
                }
              >
                Duplica come bozza
              </button>
              <button
                onClick={() =>
                  run(async () => {
                    await api.archiveDoc(doc.id, !doc.archived);
                    reload();
                  })
                }
              >
                {doc.archived ? "Ripristina" : "Archivia"}
              </button>
              {(doc.archived || !doc.size) && (
                <button className="md-danger" onClick={() => setConfirm(true)}>
                  Elimina
                </button>
              )}
            </div>
          )}
        </Sheet>
      )}
    </>
  );
}
