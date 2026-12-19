import { useRef, useState } from "react";
import type { DocJob, DocModel, DocSelection } from "../../lib/api";
import {
  Empty,
  FileMark,
  Loading,
  Pdf,
  subjects,
  useRead,
  useWorkspace,
} from "./shared";
import People from "./People";
import { JobHistory, JobResult } from "./Archive";

export default function Generate({ params }: { params: URLSearchParams }) {
  const { api, models, go } = useWorkspace();
  const draft = Number(params.get("draft")) || undefined;
  const member = Number(params.get("member_id")) || undefined;
  const loaded = useRead((s) => api.draft(draft!, s), String(draft), !!draft);
  const origin = Number(params.get("allocation_id")) || undefined;
  const receipt =
    origin === undefined ? undefined : models.find(
      (m) =>
        m.global_model && m.available &&
        m.spec.subject === "member" &&
        m.payment_receipt,
    );
  const [choice, setChoice] = useState(Number(params.get("model")));
  if (draft && !loaded.value) return <Loading error={loaded.error} />;
  if (origin && (!receipt || !member)) return <p role="alert">Ricevuta non disponibile. Controlla il modello e l’abbinamento.</p>;
  const key = receipt?.id || choice || loaded.value?.template_id;
  const model = models.find((m) => m.id === key && m.available);
  return (
    <>
      <div className="md-tools">
        <select
          className="md-search"
          disabled={!!receipt}
          aria-label="Modello"
          value={key || ""}
          onChange={(e) => setChoice(Number(e.target.value))}
        >
          <option value="" disabled>
            Scegli un modello…
          </option>
          {models
            .filter((m) => m.available)
            .sort((a, b) => Number(b.favorite) - Number(a.favorite))
            .map((m) => (
              <option key={m.id} value={m.id}>
                {m.spec.name}
              </option>
            ))}
        </select>
        <JobHistory />
      </div>
      {!model ? (
        <Empty>
          <FileMark />
          <h3>Quale documento vuoi preparare?</h3>
          <p>
            {member ? "Il socio #" + member + " è già selezionato. " : ""}Scegli
            un modello o esplora i facsimili.
          </p>
          <button onClick={() => go("modelli")}>Apri catalogo</button>
        </Empty>
      ) : (
        <Prepare
          key={model.id}
          origin={origin}
          version={Number(params.get("version")) || undefined}
          model={model}
          member={member}
          draft={draft}
          loaded={loaded.value}
        />
      )}
    </>
  );
}

function Prepare({
  origin,
  version,
  model,
  member,
  draft,
  loaded,
}: {
  origin?: number;
  version?: number;
  model: DocModel;
  member?: number;
  draft?: number;
  loaded?: DocSelection;
}) {
  const { api, go, run, busy, refresh } = useWorkspace();
  const spec = model.spec;
  const needsPeople = spec.subject === "member" || spec.subject === "group";
  const matching = loaded?.template_id === model.id ? loaded : undefined;
  const [ids, setIds] = useState(
    needsPeople ? loaded?.member_ids || (member ? [member] : []) : [],
  );
  const [values, setValues] = useState(() =>
    Object.fromEntries(
      Object.entries(matching?.values || {}).filter(
        ([key]) =>
          key.startsWith("documento.") ||
          spec.fields.some((f) => "campo." + f.key === key),
      ),
    ),
  );
  const [allocation, setAllocation] = useState(
    origin || matching?.allocation_id,
  );
  const [title, setTitle] = useState(loaded?.title || spec.name);
  const [picker, open] = useState(false);
  const [sample, setSample] = useState<{ file: Blob; revision: number }>();
  const preview = sample?.revision === model.revision ? sample.file : undefined;
  const [view, setView] = useState(false);
  const [job, setJob] = useState<DocJob>();
  const [error, report] = useState("");
  const [draftId, setDraft] = useState(draft);
  const [updated, setUpdated] = useState(false);
  const key = useRef("");
  const first = ids[0];
  const fields = [
    spec.header,
    spec.footer,
    ...spec.blocks.flatMap((b) => [b.text, b.condition]),
  ].join(" ");
  const pay = fields.includes("pagamento.");
  const person = useRead(
    (s) => api.members("member_id=" + first, s),
    String(first),
    !!first,
  );
  const receipts = useRead(
    (s) =>
      api.payments(first, s, origin || matching?.allocation_id || undefined),
    String(first),
    pay && ids.length === 1,
  );
  const selected = receipts.value?.find((r) => r.id === allocation);
  const changed =
    !!allocation && (!selected || (version && selected.version !== version) ||
      (matching?.receipt_version && selected.version !== matching.receipt_version));
  const many = spec.subject === "member" && ids.length > 1;
  const body: DocSelection = {
    template_id: model.id,
    revision: model.revision,
    member_ids: ids,
    values,
    title: title || spec.name,
    allocation_id: allocation,
    receipt_version: selected?.version,
  };
  const stale =
    !updated && !!loaded && (!matching || matching.revision !== model.revision);
  function reset() {
    setSample(undefined);
    report("");
    setView(false);
    key.current = "";
  }
  function field(k: string, label: string, kind = "text", required = false) {
    const props = {
      value: values[k] || "",
      required,
      "aria-invalid": !!error && required && !values[k]?.trim(),
      maxLength: k === "documento.numero" ? 64 : 5000,
      onChange: (e: { target: { value: string } }) => {
        reset();
        setValues({ ...values, [k]: e.target.value });
      },
    };
    return (
      <label key={k}>
        {label}
        {required ? " *" : ""}
        {kind === "text" && k.startsWith("campo.") ? (
          <textarea rows={2} {...props} />
        ) : (
          <input
            type={kind === "date" ? "date" : "text"}
            inputMode={kind === "money" ? "decimal" : undefined}
            {...props}
          />
        )}
      </label>
    );
  }
  function prepare() {
    if (needsPeople && !ids.length) {
      report("Seleziona almeno un socio.");
      return;
    }
    run(async () => {
      report("");
      try {
        const file = await api.preview(body);
        setSample({ file, revision: model.revision });
        setView(true);
      } catch (e) {
        report((e as Error).message);
      }
    });
  }
  function submit() {
    if (!preview || job) return;
    if (!key.current) key.current = crypto.randomUUID();
    run(async () => {
      const created = await api.generate(body, key.current, draftId);
      setJob(created);
      refresh();
      setView(false);
    });
  }
  if (job)
    return (
      <section className="md-result">
        <h2>{title}</h2>
        <JobResult initial={job} />
        {draftId && ids.length > 1 && (
          <p className="md-note">
            Puoi recuperare la bozza in Archivio scegliendo “Archiviati”.
          </p>
        )}
        <div className="md-tools">
          <button onClick={() => go("archivio")}>Apri archivio</button>
          <button
            onClick={() => {
              setJob(undefined);
              setDraft(undefined);
              reset();
            }}
          >
            Prepara un altro documento
          </button>
        </div>
      </section>
    );
  return (
    <div className={"md-generate" + (view && preview ? " show-preview" : "")}>
      <section className="md-form">
        {changed && (
          <p role="status">
            {!receipts.value && !receipts.error
              ? "Verifica incasso…"
              : "Incasso modificato o non disponibile. Riapri Incassi."}
          </p>
        )}
        <fieldset disabled={busy || !!changed} className="md-stack">
          <small>
            {subjects[spec.subject]} · v{model.revision}
          </small>
          {stale && (
            <p className="md-error">
              La bozza usa una versione precedente. Verifica i dati e salva la
              bozza aggiornata.
            </p>
          )}
          <label>
            Titolo in archivio
            <input
              maxLength={160}
              value={title}
              onChange={(e) => {
                reset();
                setTitle(e.target.value);
              }}
            />
          </label>
          {needsPeople && (
            <div className="md-tools">
              <button disabled={!!origin} onClick={() => open(true)}>
                {ids.length ? "Cambia selezione" : "Seleziona soci"}
              </button>
              {ids.length > 0 && (
                <span>
                  {ids.length === 1
                    ? person.value?.items[0]?.name || "Socio #" + first
                    : ids.length + " soci"}
                </span>
              )}
            </div>
          )}
          {pay && (
            <>
              <p className="md-note">
                {allocation && !selected ? "Verifica dell’abbinamento selezionato" : selected ? (
                  <>
                    Incasso #{selected.receipt_id} ·{" "}
                    {selected.year || "Anno non indicato"} · {selected.method} ·{" "}
                    {selected.description || "Causale non indicata"}
                  </>
                ) : (
                  "Per ogni socio viene usato l’ultimo incasso attribuito o, in sua assenza, l’ultimo pagamento completato."
                )}
              </p>
              {receipts.error && <p role="alert">{receipts.error}</p>}
              {!!receipts.value?.length && ids.length === 1 && (
                <label>
                  Incasso
                  <select
                    disabled={!!origin}
                    value={allocation || ""}
                    onChange={(e) => {
                      reset();
                      setAllocation(Number(e.target.value) || null);
                    }}
                  >
                    <option value="">Ultimo incasso</option>
                    {receipts.value.map((r) => (
                      <option key={r.id} value={r.id}>
                        {r.date.split("-").reverse().join("/")} ·{" "}
                        {(r.amount / 100).toFixed(2)} {r.currency} ·{" "}
                        {r.reference || "#" + r.id}
                      </option>
                    ))}
                  </select>
                </label>
              )}
            </>
          )}
          {spec.fields.map((f) =>
            field("campo." + f.key, f.label, f.type, f.required),
          )}
          <div className="md-grid">
            {fields.includes("documento.luogo") &&
              field(
                "documento.luogo",
                "Luogo",
                "text",
                !spec.optional.includes("documento.luogo") &&
                  fields.includes("{{documento.luogo}}"),
              )}
            {!many &&
              field(
                "documento.numero",
                fields.includes("documento.numero")
                  ? "Numero"
                  : "Numero in archivio",
              )}
          </div>
          {fields.includes("documento.oggetto") &&
            field(
              "documento.oggetto",
              "Oggetto",
              "text",
              !spec.optional.includes("documento.oggetto") &&
                fields.includes("{{documento.oggetto}}"),
            )}
          {fields.includes("documento.data") && (
            <details>
              <summary>
                Data documento · {values["documento.data"] || "oggi"}
              </summary>
              {field("documento.data", "Data", "date")}
            </details>
          )}
          <p className="md-note">
            Verifica dati e testo prima della conferma.{" "}
            {many
              ? "L’anteprima mostra il primo socio. Verrà creato un PDF per ogni socio."
              : ""}
          </p>
        </fieldset>
        {error && (
          <p className="md-error" role="alert">
            {error}
          </p>
        )}
        <div className="md-tools md-actions">
          <button
            disabled={busy || !!changed}
            onClick={() =>
              run(async () => {
                const d = await api.saveDraft(body, draftId);
                setDraft(d.id);
                setUpdated(true);
                refresh();
              }, "Bozza salvata")
            }
          >
            Salva bozza
          </button>
          <button className="md-primary" disabled={busy || !!changed} onClick={prepare}>
            Anteprima{many ? " campione" : ""}
          </button>
        </div>
      </section>
      <section className="md-preview">
        {preview ? (
          <>
            <div className="md-tools md-actions">
              <button className="md-back" onClick={() => setView(false)}>
                Modifica
              </button>
              <button
                className="md-primary"
                disabled={busy || stale || !!changed}
                onClick={submit}
              >
                Conferma e genera{many ? " " + ids.length + " PDF" : ""}
              </button>
            </div>
            <Pdf file={preview} />
          </>
        ) : (
          <Empty>
            <FileMark />
            <h3>Anteprima A4</h3>
            <p>Compila i campi e seleziona Anteprima per controllare il PDF.</p>
          </Empty>
        )}
      </section>
      {picker && (
        <People
          ids={ids}
          close={() => open(false)}
          change={(next) => {
            reset();
            setIds(next);
            setAllocation(null);
            if (next.length > 1)
              setValues({ ...values, "documento.numero": "" });
          }}
        />
      )}
    </div>
  );
}
