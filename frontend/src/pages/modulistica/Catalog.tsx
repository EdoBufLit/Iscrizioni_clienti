import { useState } from "react";
import type { DocModel } from "../../lib/api";
import {
  categories,
  dateLabel,
  Empty,
  FileMark,
  Loading,
  Pager,
  Sheet,
  subjects,
  useRead,
  useWorkspace,
} from "./shared";
import { DocRow, JobHistory } from "./Archive";

export function Overview() {
  const { models, api, go } = useWorkspace();
  const recent = useRead(
    (s) => api.archive("status=final&limit=5", s),
    "latest",
  );
  const active = models.filter((m) => m.available);
  const popular = active
    .slice()
    .sort((a, b) => b.uses - a.uses || Number(b.favorite) - Number(a.favorite))
    .slice(0, 5);
  return (
    <>
      <div className="md-metrics">
        <button onClick={() => go("modelli")}>
          <b>{active.length}</b> modelli disponibili
        </button>
        <button onClick={() => go("archivio")}>
          <b>{recent.value?.generated ?? "…"}</b> documenti generati
        </button>
      </div>
      <div className="md-overview">
        <section>
          <div className="md-heading">
            <h2>
              {popular.filter((m) => m.uses).length >= 3
                ? "Modelli più usati"
                : "Crea da un modello"}
            </h2>
            <button className="md-link" onClick={() => go("modelli")}>
              Tutti →
            </button>
          </div>
          {popular.map((m) => (
            <button
              key={m.id}
              className="md-row md-quick"
              onClick={() => go("genera", { model: String(m.id) })}
            >
              <FileMark />
              <span>
                {m.spec.name}
                <small>{m.uses ? m.uses + " generati" : m.spec.category}</small>
              </span>
              <span aria-hidden="true">→</span>
            </button>
          ))}
          {!popular.length && (
            <Empty>Apri Modelli per creare il primo facsimile.</Empty>
          )}
        </section>
        <section>
          <div className="md-heading">
            <h2>Ultimi documenti</h2>
            <button className="md-link" onClick={() => go("archivio")}>
              Archivio →
            </button>
          </div>
          {!recent.value ? (
            <Loading error={recent.error} />
          ) : recent.value.items.length ? (
            recent.value.items.map((d) => (
              <div key={d.id} className="md-row">
                <DocRow doc={d} />
              </div>
            ))
          ) : (
            <Empty>
              <FileMark />
              <h3>Ancora nessun documento</h3>
              <p>Scegli un facsimile per preparare il primo PDF.</p>
              <button onClick={() => go("genera")}>Scegli modello</button>
            </Empty>
          )}
        </section>
      </div>
      <JobHistory />
      <p className="md-note">
        Verifica i facsimili prima dell’uso. I PDF non includono firma o
        conservazione digitale a norma.
      </p>
    </>
  );
}

export function Catalog({ edit }: { edit: (m: DocModel) => void }) {
  const { models, globalCatalog, go, api, run, refresh, preview } =
    useWorkspace();
  const [q, search] = useState("");
  const [category, filter] = useState("");
  const [mode, show] = useState(globalCatalog ? "all" : "available");
  const [page, setPage] = useState(0);
  const [key, setKey] = useState(0);
  const [history, setHistory] = useState<DocModel[]>();
  const model = models.find((m) => m.id === key);
  const filtered = models
    .filter(
      (m) =>
        (!category || category === m.spec.category) &&
        (m.spec.name + " " + m.spec.description)
          .toLowerCase()
          .includes(q.toLowerCase()) &&
        (mode === "all" ||
          (mode === "archived"
            ? !m.available
            : m.available &&
              (mode === "favorite"
                ? m.favorite
                : mode === "own"
                  ? !m.global_model
                  : true))),
    )
    .sort(
      (a, b) =>
        Number(a.global_model) - Number(b.global_model) ||
        Number(b.favorite) - Number(a.favorite) ||
        b.created_at.localeCompare(a.created_at),
    );
  const close = () => {
    setKey(0);
    setHistory(undefined);
  };
  return (
    <>
      <div className="md-tools" onChange={() => setPage(0)}>
        <input
          className="md-search"
          type="search"
          aria-label="Cerca modelli"
          placeholder="Cerca un modello"
          value={q}
          onChange={(e) => search(e.target.value)}
        />
        <select
          aria-label="Categoria"
          value={category}
          onChange={(e) => filter(e.target.value)}
        >
          <option value="">Tutte le categorie</option>
          {categories(models).map((c) => (
            <option key={c}>{c}</option>
          ))}
        </select>
        <select
          aria-label="Disponibilità"
          value={mode}
          onChange={(e) => show(e.target.value)}
        >
          <option value="all">Tutti</option>
          <option value="available">
            {globalCatalog ? "Pubblicati" : "Disponibili"}
          </option>
          {!globalCatalog && (
            <>
              <option value="own">Personalizzati</option>
              <option value="favorite">Preferiti</option>
            </>
          )}
          <option value="archived">
            {globalCatalog ? "Non pubblicati" : "Archiviati"}
          </option>
        </select>
      </div>
      <div className="md-list">
        {filtered.slice(page * 10, page * 10 + 10).map((m) => (
          <div className="md-row" key={m.id}>
            {!globalCatalog ? (
              <button
                className="md-star"
                aria-label={"Preferito " + m.spec.name}
                aria-pressed={m.favorite}
                onClick={() =>
                  run(async () => {
                    await api.toggle(m.id, "favorite", !m.favorite);
                    refresh();
                  })
                }
              >
                {m.favorite ? "★" : "☆"}
              </button>
            ) : (
              <FileMark />
            )}
            <button className="md-identity" onClick={() => setKey(m.id)}>
              {m.spec.name}
              <small>
                {m.spec.category} · v{m.revision} ·{" "}
                {globalCatalog
                  ? m.available
                    ? "Pubblicato"
                    : "Non pubblicato"
                  : !m.available
                    ? "Archiviato"
                    : m.global_model
                      ? "Facsimile"
                      : "Personalizzato"}
              </small>
            </button>
            {globalCatalog ? (
              <button onClick={() => edit(m)}>Modifica</button>
            ) : (
              m.available && (
                <button onClick={() => go("genera", { model: String(m.id) })}>
                  Usa
                </button>
              )
            )}
            <button
              aria-label={"Opzioni " + m.spec.name}
              onClick={() => setKey(m.id)}
            >
              •••
            </button>
          </div>
        ))}
        {!filtered.length && (
          <Empty>
            Nessun modello corrispondente. Prova a cambiare i filtri.
          </Empty>
        )}
      </div>
      <Pager total={filtered.length} page={page} setPage={setPage} size={10} />
      {model && (
        <Sheet title={model.spec.name} close={close}>
          <p>{model.spec.description}</p>
          <small>
            {subjects[model.spec.subject]} · v{model.revision}
          </small>
          <div className="md-tools">
            <button
              onClick={() =>
                run(async () =>
                  preview(
                    await api.sample(model.spec),
                    "Facsimile · dati sintetici",
                  ),
                )
              }
            >
              Anteprima
            </button>
            <button
              onClick={() =>
                run(async () => {
                  await api.copy(key);
                  refresh();
                  close();
                  show(globalCatalog ? "all" : "own");
                  filter("");
                  search("");
                  setPage(0);
                }, "Copia creata")
              }
            >
              Duplica
            </button>
            {(globalCatalog || !model.global_model) && (
              <>
                <button
                  onClick={() => {
                    close();
                    edit(model);
                  }}
                >
                  Modifica
                </button>
                <button
                  onClick={() =>
                    run(async () => {
                      await api.toggle(key, "availability", !model.available);
                      setPage(0);
                      refresh();
                      close();
                    })
                  }
                >
                  {globalCatalog
                    ? model.available
                      ? "Ritira"
                      : "Pubblica"
                    : model.available
                      ? "Archivia"
                      : "Riattiva"}
                </button>
              </>
            )}
            <button
              onClick={() =>
                run(async () => setHistory(await api.versions(key)))
              }
            >
              Versioni
            </button>
          </div>
          {history?.map((v) => (
            <div key={v.revision} className="md-row">
              <span className="md-identity">
                v{v.revision} · {v.spec.name}
                <small>{dateLabel(v.created_at)}</small>
              </span>
              <button
                onClick={() =>
                  run(async () =>
                    preview(await api.sample(v.spec), "Versione " + v.revision),
                  )
                }
              >
                Vedi
              </button>
              {v.revision !== model.revision &&
                (globalCatalog || !model.global_model) && (
                  <button
                    onClick={() =>
                      run(async () => {
                        await api.restore(model, v.revision);
                        refresh();
                        close();
                      }, "Nuova revisione salvata")
                    }
                  >
                    Ripristina
                  </button>
                )}
            </div>
          ))}
        </Sheet>
      )}
    </>
  );
}
