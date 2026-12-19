import { useState } from "react";
import { Link, useSearchParams } from "react-router-dom";
import {
  fetchHelp,
  saveHelp,
  type HelpCategory,
  type HelpArticle,
  type HelpPage,
} from "../lib/api";
import { Loading, useRead } from "./modulistica/shared";
import ModalShell from "../components/ui/ModalShell";
import "./HelpCenter.css";

function Answer({
  article,
  targets,
  preview = false,
}: {
  article: HelpArticle;
  targets: HelpPage["targets"];
  preview?: boolean;
}) {
  const lines = article.body.split(/\r?\n/).filter((line) => line.trim());
  return (
    <div className="hc-answer">
      {lines.length > 1 ? (
        <ol>
          {lines.map((line, i) => (
            <li key={i}>{line}</li>
          ))}
        </ol>
      ) : (
        <p>{article.body}</p>
      )}
      {preview ? (
        <small>Collegamento a {targets[article.target]}</small>
      ) : (
        <Link to={"/org-admin/" + article.target}>
          Apri {targets[article.target]} →
        </Link>
      )}
    </div>
  );
}

type Entry = HelpArticle | HelpCategory;
function Editor({
  initial,
  page,
  close,
  saved,
}: {
  initial: Entry;
  page: HelpPage;
  close: () => void;
  saved: (item: Entry) => void;
}) {
  const [entry, set] = useState(initial);
  const [busy, wait] = useState(false);
  const [error, report] = useState("");
  const article = "body" in entry;
  const update = (changes: Partial<HelpArticle>) =>
    set({ ...entry, ...changes });
  return (
    <ModalShell
      open
      onClose={close}
      closeDisabled={busy}
      sizeClassName="max-w-xl"
      title={article ? "Articolo o FAQ" : "Categoria"}
    >
      <form
        className="hc-editor"
        onSubmit={async (e) => {
          e.preventDefault();
          wait(true);
          report("");
          try {
            saved(await saveHelp(entry));
          } catch (e) {
            report((e as Error).message);
          } finally {
            wait(false);
          }
        }}
      >
        <label>
          Titolo
          <input
            required
            maxLength={article ? 160 : 120}
            value={entry.title}
            onChange={(e) => update({ title: e.target.value })}
          />
        </label>
        {article && (
          <>
            <label>
              Categoria
              <select
                required
                value={entry.category_id}
                onChange={(e) => update({ category_id: e.target.value })}
              >
                {page.categories.map((c) => (
                  <option key={c.id} value={c.id}>
                    {c.title}
                    {!c.published && " · nascosta"}
                  </option>
                ))}
              </select>
            </label>
            <label>
              Risposta · una riga per ogni passaggio
              <textarea
                required
                rows={5}
                maxLength={6000}
                value={entry.body}
                onChange={(e) => update({ body: e.target.value })}
              />
            </label>
            <label>
              Vai alla sezione
              <select
                value={entry.target}
                onChange={(e) => update({ target: e.target.value })}
              >
                {Object.entries(page.targets).map(([key, label]) => (
                  <option key={key} value={key}>
                    {label}
                  </option>
                ))}
              </select>
            </label>
            <details>
              <summary>Anteprima</summary>
              <h3>{entry.title}</h3>
              <Answer article={entry} targets={page.targets} preview />
            </details>
            <label>
              <input
                type="checkbox"
                checked={entry.featured}
                onChange={(e) => update({ featured: e.target.checked })}
              />{" "}
              In evidenza
            </label>
          </>
        )}
        <label>
          Posizione
          <input
            type="number"
            required
            min={0}
            max={9999}
            value={entry.position}
            onChange={(e) => update({ position: Number(e.target.value) })}
          />
        </label>
        <label>
          <input
            type="checkbox"
            checked={entry.published}
            onChange={(e) => update({ published: e.target.checked })}
          />{" "}
          Pubblicato
        </label>
        {error && <p role="alert">{error}</p>}
        <button disabled={busy} className="btn-primary">
          {busy ? "Salvataggio…" : "Salva"}
        </button>
      </form>
    </ModalShell>
  );
}

export default function HelpCenter({ manage = false }: { manage?: boolean }) {
  const [params, navigate] = useSearchParams();
  const [revision, refresh] = useState(0);
  const [editing, edit] = useState<Entry>();
  const [notice, tell] = useState("");
  const q = params.get("q") || "";
  const article = params.get("article") || "";
  const category = params.get("category") || "";
  const offset = Math.max(0, Number(params.get("offset")) || 0);
  const query = new URLSearchParams({
    q,
    category,
    article,
    offset: String(offset),
  }).toString();
  const { value: page, error } = useRead(
    (s) => fetchHelp(manage, query, s),
    query + ":" + revision,
    true,
    q ? 180 : 0,
  );
  const selected = page?.categories.find((c) => c.id === category);
  const blank = { id: "new", title: "", published: false, position: 0 };
  const go = (key: string) => navigate(key ? { category: key } : {});
  const detail = (id: string) => navigate({ article: id });
  return (
    <div className="container-shell hc">
      <header>
        <h1>Centro assistenza</h1>
        <p>
          {manage
            ? "Gestisci le guide per le associazioni."
            : "Trova una risposta o segui una guida passo per passo."}
        </p>
        <label className="hc-search">
          <svg
            width="22"
            height="22"
            viewBox="0 0 24 24"
            fill="none"
            stroke="currentColor"
            strokeWidth="2"
            aria-hidden="true"
          >
            <circle cx="10" cy="10" r="7" />
            <path d="m15 15 6 6" />
          </svg>
          <input
            type="search"
            aria-label="Cerca nelle guide"
            placeholder="Cerca tessere, ricevute, rinnovi…"
            value={q}
            maxLength={120}
            onChange={(e) =>
              navigate({ q: e.target.value, category }, { replace: true })
            }
          />
        </label>
      </header>
      {notice && <p role="status">{notice}</p>}
      {error ? (
        <>
          <p role="alert">La guida non è disponibile.</p>
          <button
            onClick={() => {
              go("");
              refresh((n) => n + 1);
            }}
          >
            Ricarica il centro assistenza
          </button>
        </>
      ) : !page ? (
        <Loading />
      ) : (
        <>
          {manage && (
            <div className="hc-tools">
              <button
                className="btn-primary"
                onClick={() =>
                  edit({
                    ...blank,
                    body: "",
                    category_id: category || page.categories[0]?.id || "",
                    featured: false,
                    target: "",
                  })
                }
              >
                Nuovo articolo
              </button>
              <button className="btn-secondary" onClick={() => edit(blank)}>
                Nuova categoria
              </button>
              {selected && (
                <button
                  className="btn-secondary"
                  onClick={() => edit(selected)}
                >
                  Modifica categoria
                </button>
              )}
            </div>
          )}
          <div className="hc-grid">
            <nav aria-label="Categorie assistenza">
              <select
                aria-label="Categoria assistenza"
                value={category}
                onChange={(e) => go(e.target.value)}
              >
                <option value="">Tutte le categorie</option>
                {page.categories.map((c) => (
                  <option key={c.id} value={c.id}>
                    {c.title}
                    {!c.published && " · nascosta"}
                  </option>
                ))}
              </select>
              {[
                {
                  ...blank,
                  id: "",
                  published: true,
                  title: "Tutte le categorie",
                },
                ...page.categories,
              ].map((c) => (
                <button
                  key={c.id}
                  aria-current={
                    category === c.id && !article ? "true" : undefined
                  }
                  onClick={() => go(c.id)}
                >
                  {c.title}
                  {!c.published && " · nascosta"}
                </button>
              ))}
            </nav>
            <section>
              {article ? (
                <button
                  className="hc-action"
                  onClick={() => go(page.items[0]?.category_id)}
                >
                  ← Altre guide della categoria
                </button>
              ) : (
                <h2>
                  {q
                    ? page.total + " risultati"
                    : selected?.title || "Domande frequenti"}
                </h2>
              )}
              {!page.total && (
                <p>
                  Nessun risultato. Prova una parola diversa o seleziona tutte
                  le categorie.
                </p>
              )}
              {page.items.map((item) => (
                <div className="hc-row" key={item.id}>
                  <small>
                    {item.featured && "In evidenza · "}
                    {
                      page.categories.find((c) => c.id === item.category_id)
                        ?.title
                    }
                    {!item.published && " · Nascosto"}
                  </small>
                  {article ? (
                    <>
                      <h2>{item.title}</h2>
                      <Answer
                        article={item}
                        targets={page.targets}
                        preview={manage}
                      />
                    </>
                  ) : (
                    <details>
                      <summary>{item.title}</summary>
                      <Answer
                        article={item}
                        targets={page.targets}
                        preview={manage}
                      />
                      <button
                        className="hc-action"
                        onClick={() => detail(item.id)}
                      >
                        Guida e articoli correlati
                      </button>
                    </details>
                  )}
                  {manage && (
                    <button className="hc-action" onClick={() => edit(item)}>
                      Modifica articolo
                    </button>
                  )}
                </div>
              ))}
              {!!page.related.length && (
                <>
                  <h3>Articoli correlati</h3>
                  {page.related.map((item) => (
                    <button
                      key={item.id}
                      className="hc-action block"
                      onClick={() => detail(item.id)}
                    >
                      {item.title}
                    </button>
                  ))}
                </>
              )}
              {page.total > 10 && (
                <div className="hc-tools">
                  <button
                    disabled={!offset}
                    onClick={() =>
                      navigate({ category, q, offset: String(offset - 10) })
                    }
                  >
                    ← Indietro
                  </button>
                  {offset + 1}–{Math.min(offset + 10, page.total)} di{" "}
                  {page.total}
                  <button
                    disabled={offset + 10 >= page.total}
                    onClick={() =>
                      navigate({ category, q, offset: String(offset + 10) })
                    }
                  >
                    Avanti →
                  </button>
                </div>
              )}
              {!manage && (
                <footer>
                  Hai ancora bisogno di aiuto?{" "}
                  <a href="mailto:asso.nam@email.it">Scrivi alla sede</a>
                </footer>
              )}
            </section>
          </div>
          {editing && (
            <Editor
              initial={editing}
              page={page}
              close={() => edit(undefined)}
              saved={(item) => {
                edit(undefined);
                tell("Modifiche salvate");
                refresh((n) => n + 1);
                if ("body" in item) detail(item.id);
                else go(item.id);
              }}
            />
          )}
        </>
      )}
    </div>
  );
}
