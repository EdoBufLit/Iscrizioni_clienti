import { useState } from "react";
import type { DocBlock, DocSpec, DocField } from "../../lib/api";
import { subjects, useWorkspace } from "./shared";
type Props = {
  panel: string;
  spec: DocSpec;
  update: (diff: Partial<DocSpec>) => void;
  b: DocBlock;
  change: (diff: Partial<DocBlock>) => void;
  insert: (key: string) => void;
};
export default function Properties({
  panel,
  spec,
  update,
  b,
  change,
  insert,
}: Props) {
  const { registry } = useWorkspace();
  const [search, setSearch] = useState("");
  const variables = [
    ...registry.variables.filter(
      (v) =>
        spec.subject === "member" ||
        ["associazione", "documento"].includes(v.category),
    ),
    ...spec.fields.map((f) => ({
      name: "campo." + f.key,
      description: f.label,
      category: "campo",
      type: f.type,
    })),
  ];
  const visible = variables.filter((v) =>
    (v.name + " " + v.description).toLowerCase().includes(search.toLowerCase()),
  );
  function field(i: number, diff: Partial<DocField>) {
    update({
      fields: spec.fields.map((f, k) => (k === i ? { ...f, ...diff } : f)),
    });
  }
  if (panel === "variables")
    return (
      <>
        <input
          aria-label="Cerca variabile"
          type="search"
          placeholder="Cerca variabile"
          value={search}
          onChange={(e) => setSearch(e.target.value)}
        />
        {Array.from(new Set(visible.map((v) => v.category))).map((category) => (
          <section key={category}>
            <h4>{category}</h4>
            {visible
              .filter((v) => v.category === category)
              .map((v) => (
                <div className="md-variable" key={v.name}>
                  <button onClick={() => insert(v.name)}>
                    {v.description}
                    <small>{v.name}</small>
                  </button>
                  {v.type !== "image" && category !== "campo" && (
                    <label title="Opzionale">
                      <input
                        type="checkbox"
                        aria-label={v.name + " opzionale"}
                        checked={spec.optional.includes(v.name)}
                        onChange={(e) =>
                          update({
                            optional: e.target.checked
                              ? [...spec.optional, v.name]
                              : spec.optional.filter((k) => k !== v.name),
                          })
                        }
                      />
                      Fac.
                    </label>
                  )}
                </div>
              ))}
          </section>
        ))}
        {!visible.length && <p>Nessuna variabile trovata.</p>}
      </>
    );
  return (
    <>
      <label>
        Categoria
        <input
          required
          maxLength={80}
          value={spec.category}
          onChange={(e) => update({ category: e.target.value })}
        />
      </label>
      <label>
        Descrizione
        <textarea
          maxLength={500}
          value={spec.description}
          onChange={(e) => update({ description: e.target.value })}
        />
      </label>
      <label>
        Soggetto
        <select
          value={spec.subject}
          onChange={(e) =>
            update({ subject: e.target.value as DocSpec["subject"] })
          }
        >
          {Object.entries(subjects).map(([k, v]) => (
            <option key={k} value={k}>
              {v}
            </option>
          ))}
        </select>
      </label>
      {spec.subject === "group" && (
        <small>
          Inserisci un blocco Elenco soci e seleziona solo le colonne
          necessarie.
        </small>
      )}
      {b.kind === "members" && (
        <fieldset className="md-stack">
          <legend>Colonne · massimo 6</legend>
          {Object.entries(registry.columns).map(([k, label]) => (
            <label key={k} className="md-check">
              <input
                type="checkbox"
                checked={b.columns.includes(k)}
                disabled={!b.columns.includes(k) && b.columns.length >= 6}
                onChange={(e) =>
                  change({
                    columns: e.target.checked
                      ? [...b.columns, k]
                      : b.columns.filter((v) => v !== k),
                  })
                }
              />
              {label}
            </label>
          ))}
        </fieldset>
      )}
      <label>
        Mostra blocco se presente
        <select
          value={b.condition}
          onChange={(e) => change({ condition: e.target.value })}
        >
          <option value="">Mostra sempre</option>
          {variables
            .filter((v) => v.type !== "image")
            .map((v) => (
              <option key={v.name} value={v.name}>
                {v.description}
              </option>
            ))}
        </select>
      </label>
      <details>
        <summary>Pagina A4</summary>
        <div className="md-stack">
          <label>
            Intestazione
            <textarea
              maxLength={160}
              value={spec.header}
              onChange={(e) => update({ header: e.target.value })}
            />
          </label>
          <label>
            Piè di pagina
            <textarea
              maxLength={160}
              value={spec.footer}
              onChange={(e) => update({ footer: e.target.value })}
            />
          </label>
          <label>
            Margini · {spec.margin} mm
            <input
              type="range"
              min={12}
              max={35}
              value={spec.margin}
              onChange={(e) => update({ margin: Number(e.target.value) })}
            />
          </label>
          <label className="md-check">
            <input
              type="checkbox"
              checked={spec.logo}
              onChange={() => update({ logo: !spec.logo })}
            />
            Logo
          </label>
          <label className="md-check">
            <input
              type="checkbox"
              checked={spec.numbering}
              onChange={() => update({ numbering: !spec.numbering })}
            />
            Numerazione pagine
          </label>
        </div>
      </details>
      <h4>Campi personalizzati</h4>
      {spec.fields.map((f, i) => (
        <div key={i} className="md-stack">
          <label>
            Etichetta
            <input
              value={f.label}
              onChange={(e) => field(i, { label: e.target.value })}
            />
          </label>
          <label>
            Chiave
            <input
              value={f.key}
              onChange={(e) =>
                field(i, {
                  key: e.target.value.toLowerCase().replace(/[^a-z0-9_]/g, ""),
                })
              }
            />
          </label>
          <select
            aria-label="Tipo campo"
            value={f.type}
            onChange={(e) =>
              field(i, { type: e.target.value as DocField["type"] })
            }
          >
            <option value="text">Testo</option>
            <option value="money">Euro</option>
            <option value="date">Data</option>
          </select>
          <label className="md-check">
            <input
              type="checkbox"
              checked={f.required}
              onChange={() => field(i, { required: !f.required })}
            />
            Obbligatorio
          </label>
          <div className="md-tools">
            <button onClick={() => insert("campo." + f.key)}>Inserisci</button>
            <button
              onClick={() =>
                update({ fields: spec.fields.filter((_, k) => k !== i) })
              }
            >
              Elimina
            </button>
          </div>
        </div>
      ))}
      <button
        disabled={spec.fields.length >= 24}
        onClick={() =>
          update({
            fields: [
              ...spec.fields,
              {
                key: "campo_" + (spec.fields.length + 1),
                label: "Nuovo campo",
                type: "text",
                required: true,
              },
            ],
          })
        }
      >
        + Aggiungi campo
      </button>
    </>
  );
}
