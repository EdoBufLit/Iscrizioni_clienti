import { type FormEvent, useCallback, useEffect, useRef, useState } from "react";

import {
  AuthError,
  downloadAuditEventsCsv,
  fetchAuditEvents,
  type AuditEvent,
  type AuditEventFilters,
} from "../../lib/api";
import { auditActionSuggestions, auditCategories, auditOutcomeLabels, auditSearch, presentAuditEvent } from "./auditEventPresentation";
import "./AuditRegistry.css";

const DEFAULT_FILTERS: AuditEventFilters = { limit: 25 };

type Props = {
  scope: "super-admin" | "org-admin";
  showOrganization?: boolean;
};

function AuditRegistryEntry({ event, showOrganization }: { event: AuditEvent; showOrganization: boolean }) {
  const view = presentAuditEvent(event);
  const organization = showOrganization ? view.organization : undefined;
  const memberId = event.member?.id ?? (event.entity.type === "member" ? event.entity.id : null);
  const actorId = event.actor.admin_id ?? event.actor.member_id;
  const hasContext = organization || view.member || view.actor || view.namedEntity || view.facts.length > 0;
  return (
    <article className="audit-event">
      <header className="audit-event__header">
        <div>
          <p className="audit-event__category">{view.category}</p>
          <h3>{view.title}</h3>
        </div>
        <div className="audit-event__time">
          {view.showOutcome && <span className="audit-event__outcome" data-outcome={event.outcome}>{auditOutcomeLabels[event.outcome] ?? "Esito non indicato"}</span>}
          <time dateTime={view.dateTime}>{view.dateLabel}</time>
        </div>
      </header>
      {hasContext && <dl className="audit-event__context">
        {organization && <div><dt>Associazione</dt><dd>{organization}</dd></div>}
        {view.member && <div><dt>Socio</dt><dd>{view.member}</dd></div>}
        {view.namedEntity && <div><dt>{view.namedEntity.label}</dt><dd>{view.namedEntity.value}</dd></div>}
        {view.actor && <div><dt>Autore</dt><dd>{view.actor}</dd></div>}
        {view.facts.map(({ key, label, value }) => <div key={key}><dt>{label}</dt><dd>{value.toLocaleString("it-IT")}</dd></div>)}
      </dl>}
      <details className="audit-event__technical">
        <summary>Riferimenti tecnici</summary>
        <dl className="audit-event__context">
          <div><dt>Evento</dt><dd>#{event.id}</dd></div>
          <div><dt>Codice operazione</dt><dd><code>{event.action}</code></dd></div>
          {actorId != null && <div><dt>ID autore</dt><dd>{actorId}</dd></div>}
          {memberId != null && <div><dt>ID socio</dt><dd>{memberId}</dd></div>}
          {event.organization && <div><dt>ID associazione</dt><dd>{event.organization.id}</dd></div>}
          {event.entity.type !== "member" && event.entity.id != null &&
            <div><dt>{view.entityType ?? "Oggetto"}</dt><dd>#{event.entity.id}</dd></div>}
          {event.request_id && <div><dt>Riferimento richiesta</dt><dd><code>{event.request_id}</code></dd></div>}
        </dl>
      </details>
    </article>
  );
}

const AuditRegistry = ({ scope, showOrganization = false }: Props) => {
  const [items, setItems] = useState<AuditEvent[]>([]);
  const [nextCursor, setNextCursor] = useState<number | null>(null);
  const [filters, setFilters] = useState<AuditEventFilters>(DEFAULT_FILTERS);
  const [draftSearch, setDraftSearch] = useState("");
  const [loading, setLoading] = useState(true);
  const [loadingMore, setLoadingMore] = useState(false);
  const [exporting, setExporting] = useState(false);
  const [error, setError] = useState("");
  const [exportError, setExportError] = useState("");
  const request = useRef(0);

  const load = useCallback(async (cursor?: number) => {
    const requestId = ++request.current;
    setLoading(cursor == null);
    setLoadingMore(cursor != null);
    setError("");
    try {
      const page = await fetchAuditEvents(scope, { ...filters, cursor });
      if (request.current !== requestId) return;
      setItems((current) => cursor == null ? page.items : [...current, ...page.items]);
      setNextCursor(page.next_cursor);
    } catch (caught) {
      if (request.current !== requestId) return;
      setError(caught instanceof AuthError ? "Sessione scaduta. Accedi di nuovo per consultare il registro."
        : "Impossibile caricare le attività. Riprova.");
    } finally {
      if (request.current === requestId) {
        setLoading(false);
        setLoadingMore(false);
      }
    }
  }, [scope, filters]);

  useEffect(() => {
    setItems([]);
    setNextCursor(null);
    void load();
    return () => { request.current += 1; };
  }, [load]);

  const submitSearch = (event: FormEvent) => {
    event.preventDefault();
    setFilters((current) => ({ ...current, q: undefined, action: undefined, ...auditSearch(draftSearch) }));
  };

  const exportCsv = async () => {
    setExportError("");
    setExporting(true);
    try {
      await downloadAuditEventsCsv(scope, filters);
    } catch (caught) {
      setExportError(caught instanceof AuthError ? "Sessione scaduta. Accedi di nuovo per esportare il registro."
        : "Impossibile esportare il registro. Riprova.");
    } finally {
      setExporting(false);
    }
  };

  const clearFilters = () => {
    setDraftSearch("");
    setFilters(DEFAULT_FILTERS);
  };
  const hasFilters = Boolean(filters.action || filters.q || filters.category || filters.outcome || filters.dateFrom || filters.dateTo);

  return (
    <div className="space-y-5 audit-registry">
      <header className="audit-registry__header">
        <h1>Registro attività</h1>
        <button className="btn-secondary px-4 py-2" type="button" disabled={exporting} onClick={exportCsv}>
          {exporting ? "Esportazione…" : "Esporta CSV"}
        </button>
      </header>

      <section className="surface p-4" aria-label="Filtri registro attività">
        <form className="audit-registry__filters" onSubmit={submitSearch}>
          <div className="audit-registry__search">
            <label htmlFor={`${scope}-audit-search`}>Cerca un’operazione</label>
            <div className="audit-registry__search-row">
              <input id={`${scope}-audit-search`} list={`${scope}-audit-suggestions`} value={draftSearch}
                placeholder="Es. Socio eliminato" onChange={(event) => setDraftSearch(event.target.value)} />
              <datalist id={`${scope}-audit-suggestions`}>
                {auditActionSuggestions.map((action) => <option key={action} value={action} />)}
              </datalist>
              <button className="btn-primary px-4" type="submit">Cerca</button>
            </div>
          </div>
          <div>
            <label htmlFor={`${scope}-audit-category`}>Categoria</label>
            <select id={`${scope}-audit-category`} value={filters.category || ""}
              onChange={(event) => setFilters((current) => ({ ...current, category: event.target.value || undefined }))}>
              <option value="">Tutte</option>
              {Object.entries(auditCategories).map(([category, label]) => <option key={category} value={category}>{label}</option>)}
            </select>
          </div>
          <div>
            <label htmlFor={`${scope}-audit-outcome`}>Esito</label>
            <select id={`${scope}-audit-outcome`} value={filters.outcome || ""}
              onChange={(event) => setFilters((current) => ({ ...current, outcome: (event.target.value || undefined) as AuditEventFilters["outcome"] }))}>
              <option value="">Tutti</option>
              {Object.entries(auditOutcomeLabels).map(([outcome, label]) => <option key={outcome} value={outcome}>{label}</option>)}
            </select>
          </div>
          <div>
            <label htmlFor={`${scope}-audit-from`}>Dal</label>
            <input id={`${scope}-audit-from`} type="date" value={filters.dateFrom || ""} max={filters.dateTo}
              onChange={(event) => setFilters((current) => ({ ...current, dateFrom: event.target.value || undefined }))} />
          </div>
          <div>
            <label htmlFor={`${scope}-audit-to`}>Al</label>
            <input id={`${scope}-audit-to`} type="date" value={filters.dateTo || ""} min={filters.dateFrom}
              onChange={(event) => setFilters((current) => ({ ...current, dateTo: event.target.value || undefined }))} />
          </div>
          {hasFilters && <button className="btn-secondary px-3 py-2 audit-registry__reset" type="button" onClick={clearFilters}>Azzera filtri</button>}
        </form>
      </section>

      {exportError && <p className="audit-registry__error" role="alert">{exportError}</p>}
      <section className="surface audit-registry__results" aria-label="Attività registrate" aria-busy={loading || loadingMore}>
        <header className="audit-registry__results-header">
          <h2>Ultime attività</h2>
          {items.length > 0 && <p>{items.length.toLocaleString("it-IT")} {items.length === 1 ? "attività mostrata" : "attività mostrate"}</p>}
        </header>
        {loading && <p className="audit-registry__message" role="status">Caricamento attività…</p>}
        {!loading && !error && items.length === 0 && <p className="audit-registry__message">Nessuna attività per i filtri selezionati.</p>}
        {items.length > 0 && <ol className="audit-registry__events" role="list">{items.map((item) => (
          <li key={item.id}><AuditRegistryEntry event={item} showOrganization={showOrganization} /></li>
        ))}</ol>}
        {error && <div className="audit-registry__error" role="alert">
          <p>{error}</p>
          <button className="btn-secondary px-3 py-2" type="button" onClick={() => void load(nextCursor ?? undefined)}>Riprova</button>
        </div>}
        {nextCursor !== null && !error && <div className="audit-registry__more">
          <button className="btn-secondary px-4 py-2" type="button" disabled={loadingMore} onClick={() => void load(nextCursor)}>
            {loadingMore ? "Caricamento…" : "Carica altre attività"}
          </button>
        </div>}
      </section>
    </div>
  );
};

export default AuditRegistry;
