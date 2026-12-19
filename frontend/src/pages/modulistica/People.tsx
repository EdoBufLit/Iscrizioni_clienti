import { useState } from "react";
import { Empty, Loading, Pager, Sheet, useRead, useWorkspace } from "./shared";

export default function People({
  ids,
  change,
  close,
}: {
  ids: number[];
  change: (ids: number[]) => void;
  close: () => void;
}) {
  const { registry, api, run } = useWorkspace();
  const [picked, set] = useState(ids);
  const [filters, update] = useState<Record<string, string>>({});
  const [page, setPage] = useState(0);
  const query = new URLSearchParams(
    Object.entries(filters).filter(([, v]) => v),
  );
  const size = Math.min(10, registry.limit);
  const path = query + "&offset=" + page * size + "&limit=" + size;
  const response = useRead((s) => api.members(path, s), path, true, 230);
  const data = response.value;
  function bind(key: string) {
    return {
      value: filters[key] || "",
      onChange: (e: { target: { value: string } }) => {
        setPage(0);
        update({ ...filters, [key]: e.target.value });
      },
    };
  }
  return (
    <Sheet
      title="Seleziona soci"
      close={close}
      wide
      footer={
        <>
          <button onClick={() => set([])}>Azzera</button>
          <button
            className="md-primary"
            onClick={() => {
              change(picked);
              close();
            }}
          >
            Conferma ({picked.length})
          </button>
        </>
      }
    >
      <input
        type="search"
        aria-label="Cerca socio"
        placeholder="Cerca per nome o cognome"
        {...bind("q")}
      />
      <details>
        <summary>Filtri · stato, anno, tessera e periodo</summary>
        <div className="md-grid">
          <label>
            Stato
            <select {...bind("status")}>
              <option value="">Tutti</option>
              {Object.entries(registry.statuses).map(([k, v]) => (
                <option key={k} value={k}>
                  {v}
                </option>
              ))}
            </select>
          </label>
          <label>
            Anno associativo
            <input type="number" min="1900" max="2200" {...bind("year")} />
          </label>
          <label>
            Tessera
            <select {...bind("card")}>
              <option value="">Tutte</option>
              <option value="annual">Annuale</option>
              <option value="temporary">Temporanea</option>
            </select>
          </label>
          <label>
            Iscritto dal
            <input type="date" {...bind("start")} />
          </label>
          <label>
            Al
            <input type="date" {...bind("end")} />
          </label>
        </div>
      </details>
      {!data ? (
        <Loading error={response.error} />
      ) : data.total ? (
        <>
          <div className="md-tools">
            <button
              disabled={data.total > registry.limit}
              onClick={() =>
                run(async () => {
                  const all =
                    data.total <= size
                      ? data
                      : await api.members(query + "&limit=" + registry.limit);
                  if (all.total > registry.limit)
                    throw new Error(
                      "Restringi i filtri per selezionare tutti i soci.",
                    );
                  set(all.items.map((i) => i.id));
                })
              }
            >
              Seleziona risultati ({data.total})
            </button>
            <small>Massimo {registry.limit} soci</small>
          </div>
          {data.items.map((p) => (
            <label className="md-row" key={p.id}>
              <input
                type="checkbox"
                checked={picked.includes(p.id)}
                disabled={
                  picked.length >= registry.limit && !picked.includes(p.id)
                }
                onChange={(e) =>
                  set(
                    e.target.checked
                      ? [...picked, p.id]
                      : picked.filter((i) => i !== p.id),
                  )
                }
              />
              <span className="md-identity">{p.name || "Socio #" + p.id}</span>
              <small>{p.card ? "Tessera " + p.card : "#" + p.id}</small>
            </label>
          ))}
          <Pager total={data.total} page={page} setPage={setPage} size={size} />
        </>
      ) : (
        <Empty>Nessun socio trovato.</Empty>
      )}
    </Sheet>
  );
}
