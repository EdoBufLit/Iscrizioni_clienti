import { useLayoutEffect, useRef, useState, type CSSProperties } from "react";
import type { DocBlock, DocModel, DocSpec } from "../../lib/api";
import { useWorkspace } from "./shared";
import Properties from "./Properties";

const kinds = {
  paragraph: "Paragrafo",
  title: "Titolo",
  list: "Elenco puntato",
  numbered: "Elenco numerato",
  table: "Tabella",
  members: "Elenco soci",
  line: "Separatore",
  break: "Interruzione di pagina",
  logo: "Logo",
  signature: "Firma",
};
type Kind = DocBlock["kind"];
const make = (kind: Kind, text = ""): DocBlock => ({
  kind,
  text:
    kind === "table"
      ? "Voce|Dettaglio\n | "
      : kind === "signature"
        ? "Firma"
        : text,
  align: "left",
  bold: false,
  italic: false,
  underline: false,
  condition: "",
  columns:
    kind === "members"
      ? ["progressivo", "nome_completo", "numero_tessera"]
      : [],
});
const fresh: DocSpec = {
  name: "",
  category: "Personalizzati",
  subject: "org",
  description: "",
  header: "{{associazione.denominazione}}",
  footer: "{{associazione.email}}",
  logo: true,
  numbering: true,
  margin: 20,
  optional: ["associazione.email", "documento.luogo"],
  fields: [],
  blocks: [make("title", "Titolo del documento"), make("paragraph")],
};
const alignments = {
  left: "Sinistra",
  center: "Centro",
  right: "Destra",
  justify: "Giustifica",
};
const textKinds = ["title", "paragraph", "list", "numbered", "signature"];
function styled(text: string) {
  return text
    .split(/(\{\{[^{}]+\}\})/g)
    .map((v, i) => (i % 2 ? <mark key={i}>{v}</mark> : v));
}

export default function Editor({
  model,
  close,
}: {
  model?: DocModel;
  close: () => void;
}) {
  const { api, registry, run, busy, preview, refresh, globalCatalog } =
    useWorkspace();
  const [spec, set] = useState(model?.spec || fresh);
  const [index, choose] = useState(0);
  const [panel, show] = useState<"variables" | "settings" | "">(() =>
    window.innerWidth >= 1180 ? "variables" : "",
  );
  const input = useRef<HTMLTextAreaElement>(null);
  const pos = useRef<[number, number] | null>(null);
  const b = spec.blocks[index];
  const dirty = spec !== (model?.spec || fresh);
  function update(diff: Partial<DocSpec>) {
    set({ ...spec, ...diff });
  }
  function change(diff: Partial<DocBlock>) {
    update({
      blocks: spec.blocks.map((x, i) => (i === index ? { ...x, ...diff } : x)),
    });
  }
  function select(i: number) {
    if (i !== index) pos.current = null;
    choose(i);
  }
  function add(kind: Kind, text = "") {
    const blocks = spec.blocks.slice();
    blocks.splice(index + 1, 0, make(kind, text));
    update({
      blocks,
      ...(kind === "members" ? { subject: "group" as const } : {}),
    });
    select(index + 1);
    if (window.innerWidth < 1180) show("");
    requestAnimationFrame(() => input.current?.focus());
  }
  function move(step: number) {
    const blocks = spec.blocks.slice();
    blocks.splice(index, 1);
    if (step) blocks.splice(index + step, 0, b);
    select(Math.max(0, Math.min(index + step, blocks.length - 1)));
    update({ blocks });
  }
  function insert(key: string) {
    if (key === "associazione.logo") {
      add("logo");
      return;
    }
    const token = "{{" + key + "}}";
    if (!textKinds.includes(b.kind) && b.kind !== "table") {
      add("paragraph", token);
      return;
    }
    const [start, end] = pos.current || [b.text.length, b.text.length];
    change({ text: b.text.slice(0, start) + token + b.text.slice(end) });
    const at = start + token.length;
    pos.current = [at, at];
    if (window.innerWidth < 1180) show("");
    requestAnimationFrame(() => {
      input.current?.focus();
      input.current?.setSelectionRange(at, at);
    });
  }
  useLayoutEffect(() => {
    const el = input.current;
    if (!el) return;
    const resize = () => {
      el.style.height = "auto";
      el.style.height = el.scrollHeight + 2 + "px";
    };
    resize();
    // The active block can reflow on rotation, a panel change or keyboard focus.
    el.addEventListener("focus", resize);
    el.addEventListener("blur", resize);
    window.addEventListener("resize", resize);
    return () => {
      el.removeEventListener("focus", resize);
      el.removeEventListener("blur", resize);
      window.removeEventListener("resize", resize);
    };
  }, [b, panel, spec.margin]);
  function toggle(which: "variables" | "settings") {
    show(panel === which ? "" : which);
  }
  function save() {
    if (!spec.name.trim() || !spec.category.trim()) {
      show("settings");
      return;
    }
    run(
      async () => {
        await api.save(spec, model);
        refresh();
        close();
      },
      globalCatalog && !model
        ? "Modello non pubblicato salvato"
        : "Modello salvato",
    );
  }
  const canText = textKinds.includes(b.kind) || b.kind === "table";
  return (
    <div className="md-editor">
      <header className="md-tools">
        <button
          onClick={() => {
            if (
              !dirty ||
              window.confirm("Chiudere senza salvare le modifiche?")
            )
              close();
          }}
        >
          Chiudi
        </button>
        <input
          className="md-search"
          value={spec.name}
          maxLength={160}
          aria-label="Nome modello"
          placeholder="Nome modello"
          onChange={(e) => update({ name: e.target.value })}
        />
        <button
          onClick={() =>
            run(async () =>
              preview(await api.sample(spec), "Anteprima · dati sintetici"),
            )
          }
        >
          Anteprima
        </button>
        <button
          className="md-primary"
          disabled={busy || !spec.name.trim()}
          onClick={save}
        >
          Salva
        </button>
      </header>
      <div
        className="md-tools md-format"
        role="toolbar"
        aria-label="Formattazione"
      >
        <select
          value=""
          aria-label="Inserisci blocco"
          onChange={(e) => add(e.target.value as Kind)}
        >
          <option value="" disabled>
            + Inserisci
          </option>
          {Object.entries(kinds).map(([k, v]) => (
            <option
              value={k}
              key={k}
              disabled={
                k === "members" && spec.blocks.some((x) => x.kind === "members")
              }
            >
              {v}
            </option>
          ))}
        </select>
        {canText && (
          <>
            {(["bold", "italic", "underline"] as const).map((k, i) => (
              <button
                key={k}
                aria-label={["Grassetto", "Corsivo", "Sottolineato"][i]}
                aria-pressed={b[k]}
                onClick={() => change({ [k]: !b[k] })}
              >
                {[<b>G</b>, <i>C</i>, <u>S</u>][i]}
              </button>
            ))}
            <select
              aria-label="Allineamento"
              value={b.align}
              onChange={(e) =>
                change({ align: e.target.value as DocBlock["align"] })
              }
            >
              {Object.entries(alignments).map(([k, v]) => (
                <option key={k} value={k}>
                  {v}
                </option>
              ))}
            </select>
          </>
        )}
        <button
          aria-pressed={panel === "variables"}
          onClick={() => toggle("variables")}
        >
          Variabili
        </button>
        <button
          aria-pressed={panel === "settings"}
          onClick={() => toggle("settings")}
        >
          Proprietà
        </button>
      </div>
      <div className={"md-workspace" + (panel ? " panel" : "")}>
        <div className="md-canvas">
          <article
            className="md-paper"
            style={{ padding: spec.margin / 2.1 + "%" }}
          >
            <header>
              {spec.logo && <span>Logo</span>} {styled(spec.header)}
            </header>
            {spec.blocks.map((x, i) => {
              const active = index === i;
              const style: CSSProperties = {
                textAlign: x.align,
                fontWeight: x.bold || x.kind === "title" ? 700 : 400,
                fontStyle: x.italic ? "italic" : "normal",
                textDecoration: x.underline ? "underline" : "none",
              };
              return (
                <div
                  className={
                    "md-block md-" + x.kind + (active ? " selected" : "")
                  }
                  key={i}
                  style={style}
                  tabIndex={active ? -1 : 0}
                  onKeyDown={(e) => {
                    if (e.target === e.currentTarget && e.key === "Enter")
                      select(i);
                  }}
                  onClick={() => select(i)}
                >
                  {active && (
                    <div
                      className="md-controls"
                      onClick={(e) => e.stopPropagation()}
                    >
                      <span>{kinds[x.kind]}</span>
                      <button
                        aria-label="Sposta su"
                        disabled={!i}
                        onClick={() => move(-1)}
                      >
                        ↑
                      </button>
                      <button
                        aria-label="Sposta giù"
                        disabled={i === spec.blocks.length - 1}
                        onClick={() => move(1)}
                      >
                        ↓
                      </button>
                      <button
                        aria-label="Rimuovi blocco"
                        disabled={spec.blocks.length === 1}
                        onClick={() => move(0)}
                      >
                        ×
                      </button>
                    </div>
                  )}
                  {x.condition && <small>Se presente · {x.condition}</small>}
                  {x.kind === "line" ? (
                    <hr />
                  ) : x.kind === "break" ? (
                    <small>Interruzione di pagina</small>
                  ) : x.kind === "logo" ? (
                    <mark>Logo associazione</mark>
                  ) : x.kind === "members" ? (
                    <table>
                      <thead>
                        <tr>
                          {x.columns.map((k) => (
                            <th key={k}>{registry.columns[k]}</th>
                          ))}
                        </tr>
                      </thead>
                      <tbody>
                        <tr>
                          {x.columns.map((k) => (
                            <td key={k}>…</td>
                          ))}
                        </tr>
                      </tbody>
                    </table>
                  ) : (
                    <>
                      {x.kind === "table" && (
                        <table>
                          <tbody>
                            {x.text.split("\n").map((r, j) => (
                              <tr key={j}>
                                {r.split("|").map((c, l) => (
                                  <td key={l}>{styled(c)}</td>
                                ))}
                              </tr>
                            ))}
                          </tbody>
                        </table>
                      )}
                      {active ? (
                        <>
                          {x.kind === "table" && (
                            <small>
                              Separa le colonne con | e le righe con Invio.
                            </small>
                          )}
                          <textarea
                            autoFocus={dirty}
                            ref={input}
                            aria-label="Testo del blocco"
                            maxLength={5000}
                            rows={1}
                            onSelect={(e) => {
                              pos.current = [
                                e.currentTarget.selectionStart,
                                e.currentTarget.selectionEnd,
                              ];
                            }}
                            onChange={(e) => {
                              pos.current = [
                                e.target.selectionStart,
                                e.target.selectionEnd,
                              ];
                              change({ text: e.target.value });
                            }}
                            value={x.text}
                            placeholder="Scrivi qui…"
                          />
                        </>
                      ) : x.kind === "table" ? null : x.kind === "list" ||
                        x.kind === "numbered" ? (
                        x.text.split("\n").map((t, j) => (
                          <div key={j}>
                            {x.kind === "list" ? "• " : j + 1 + ". "}
                            {styled(t)}
                          </div>
                        ))
                      ) : (
                        styled(x.text || "Scrivi qui…")
                      )}
                      {x.kind === "signature" && (
                        <div className="md-sign">__________________</div>
                      )}
                    </>
                  )}
                </div>
              );
            })}
            <footer>
              {styled(spec.footer)} {spec.numbering && " · Pag. 1"}
            </footer>
          </article>
        </div>
        {panel && (
          <aside className="md-stack">
            <div className="md-heading">
              <h3>{panel === "settings" ? "Proprietà" : "Variabili"}</h3>
              <button aria-label="Chiudi pannello" onClick={() => show("")}>
                ×
              </button>
            </div>
            <Properties {...{ panel, spec, update, b, change, insert }} />
          </aside>
        )}
      </div>
    </div>
  );
}
