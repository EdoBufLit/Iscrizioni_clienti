import { useCallback, useEffect, useId, useState } from "react";
import { Link, useNavigate } from "react-router-dom";
import { useApiCache } from "../../../hooks/useApiCache";
import {
  AuthError,
  fetchOrgAdminAttendanceLeaderboard,
  fetchOrgAdminMembershipTrend,
  fetchOrgAdminMetrics,
  type OrgAdminMetrics,
  type MembershipTrendPeriod,
  type MembershipTrendPeriodKey,
} from "../../../lib/api";
import { formatAttendanceMonth } from "../../../lib/attendanceMonths";
import { KpiCard } from "./OrgAdminPrimitives";
import "./OrgAdminAnalytics.css";

const periods: { key: MembershipTrendPeriodKey; label: string }[] = [
  { key: "month", label: "Mese scorso" },
  { key: "week", label: "Settimana scorsa" },
  { key: "day", label: "Ieri" },
];
const formatNumber = new Intl.NumberFormat("it-IT").format;
const shortDate = new Intl.DateTimeFormat("it-IT", { day: "numeric", month: "short", timeZone: "UTC" });
const fullDate = new Intl.DateTimeFormat("it-IT", { day: "numeric", month: "long", year: "numeric", timeZone: "UTC" });
const medals = ["🥇", "🥈", "🥉"];

function useReport<T>(load: (signal: AbortSignal) => Promise<T>) {
  const navigate = useNavigate();
  const [state, setState] = useState<{ data?: T; loading: boolean; failed: boolean }>({ loading: true, failed: false });
  const [revision, setRevision] = useState(0);

  useEffect(() => {
    const request = new AbortController();
    setState(current => ({ ...current, loading: true, failed: false }));
    load(request.signal)
      .then(data => {
        if (!request.signal.aborted) setState({ data, loading: false, failed: false });
      })
      .catch(error => {
        if (request.signal.aborted) return;
        if (error instanceof AuthError) navigate("/org-admin/login", { replace: true });
        else setState(current => ({ ...current, loading: false, failed: true }));
      });
    return () => request.abort();
  }, [load, navigate, revision]);

  return { ...state, retry: () => setRevision(value => value + 1) };
}

function ReportError({ message, retry }: { message: string; retry: () => void }) {
  return (
    <div className="org-analytics-status" role="alert">
      <p>{message}</p>
      <button type="button" className="btn-ghost" onClick={retry}>Riprova</button>
    </div>
  );
}

const refreshMembershipMetrics = () => fetchOrgAdminMetrics(true);

export function MembershipSnapshot() {
  const data = useApiCache<OrgAdminMetrics>("org-admin:metrics");
  const { loading, failed, retry } = useReport(refreshMembershipMetrics);
  const active = data?.active_members_count;
  const remaining = data?.cards_remaining;
  const displayCount = (value: number | null | undefined) => value == null ? "N/D" : formatNumber(value);

  return (
    <section aria-label="Situazione attuale del tesseramento" aria-busy={loading}>
      <div className="org-overview-kpis">
        <KpiCard label="Soci attivi" value={displayCount(active)} />
        <KpiCard label="Tessere rimanenti" value={displayCount(remaining)} tone={remaining === 0 ? "danger" : "default"} />
      </div>
      {failed && <ReportError message="Conteggi non disponibili." retry={retry} />}
    </section>
  );
}

function MembershipPlot({ period }: { period: MembershipTrendPeriod }) {
  const { start, end, points } = period;
  const total = points.reduce((sum, point) => sum + point.count, 0);
  const scale = Math.max(2, Math.ceil(Math.max(0, ...points.map(point => point.count)) / 2) * 2);
  const startDate = new Date(`${start}T00:00:00Z`);
  const endDate = new Date(`${end}T00:00:00Z`);
  const firstDay = start.slice(0, 7) === end.slice(0, 7) ? startDate.getUTCDate() : shortDate.format(startDate);
  const dateRange = start === end ? fullDate.format(endDate) : `${firstDay} – ${fullDate.format(endDate)}`;
  const stride = points.length > 10 ? Math.ceil(points.length / 6) : 1;
  const plottedLabel = (label: string) => points.length > 10 ? label.split(/[ /]/)[0] : label.split(/[–—]/)[0];

  return (
    <>
      <div className="org-trend__headline" aria-live="polite">
        <p><strong>{formatNumber(total)}</strong> {total === 1 ? "tessera emessa" : "tessere emesse"}</p>
        <p className="org-trend__dates">{dateRange}</p>
      </div>
      {total === 0 ? <p className="org-analytics-empty">Nessuna emissione nel periodo.</p> : (
        <div className="org-trend__chart" aria-hidden="true">
          <div className="org-trend__scale">
            {[scale, scale / 2, 0].map(value => <span key={value}>{formatNumber(value)}</span>)}
          </div>
          <div className="org-trend__bars">
            {points.map(({ label, count }, index) => (
              <div className="org-trend__column" key={label} title={`${label} · ${formatNumber(count)}`}>
                <div className="org-trend__track">
                  {count > 0 && <span className="org-trend__bar" style={{ height: `${(count / scale) * 100}%` }} />}
                </div>
                <span className="org-trend__tick">{(index % stride === 0 || index === points.length - 1) && plottedLabel(label)}</span>
              </div>
            ))}
          </div>
        </div>
      )}
      <details className="org-analytics-disclosure">
        <summary>Dati del grafico</summary>
        <table className="org-trend__table">
          <caption className="sr-only">Tessere emesse · {dateRange}</caption>
          <thead><tr><th scope="col">{start === end ? "Fascia oraria" : "Giorno"}</th><th scope="col">Tessere</th></tr></thead>
          <tbody>{points.map(({ label, count }) => <tr key={label}><th scope="row">{label}</th><td>{formatNumber(count)}</td></tr>)}</tbody>
        </table>
      </details>
    </>
  );
}

export function MembershipTrend() {
  const titleId = useId();
  const [selected, setSelected] = useState<MembershipTrendPeriodKey>("month");
  const { data, loading, failed, retry } = useReport(fetchOrgAdminMembershipTrend);

  return (
    <section className="org-section-panel org-analytics org-analytics--trend" aria-labelledby={titleId}>
      <div className="org-analytics-header">
        <h2 className="org-analytics-title" id={titleId}>Andamento tesseramento</h2>
        <div className="org-trend-periods" role="group" aria-label="Periodo delle emissioni">
          {periods.map(({ key, label }) => (
            <button type="button" key={key} aria-pressed={selected === key} onClick={() => setSelected(key)}>{label}</button>
          ))}
        </div>
      </div>
      {loading && <p className="org-analytics-empty" role="status">Caricamento andamento…</p>}
      {failed && <ReportError message="Andamento non disponibile." retry={retry} />}
      {data && !loading && !failed && <MembershipPlot period={data.periods[selected]} />}
    </section>
  );
}

export function AttendanceLeaderboard() {
  const titleId = useId();
  const [month, setMonth] = useState("");
  const load = useCallback((signal: AbortSignal) => fetchOrgAdminAttendanceLeaderboard(month, signal), [month]);
  const { data, loading, failed, retry } = useReport(load);
  if ((!data && !failed) || data?.enabled === false) return null;

  return (
    <section className="org-section-panel org-analytics org-analytics--leaderboard" aria-labelledby={titleId}>
      <div className="org-analytics-header">
        <h2 className="org-analytics-title" id={titleId}>I tesserati più attivi</h2>
        {!!data?.available_months.length && (
          <select className="org-analytics-select" value={month} onChange={event => setMonth(event.target.value)} aria-label="Periodo della classifica">
            <option value="">Totale</option>
            {data.available_months.map(value => <option key={value} value={value}>{formatAttendanceMonth(value)}</option>)}
          </select>
        )}
      </div>
      {loading ? <p className="org-analytics-empty" role="status">Caricamento classifica…</p> : failed ? (
        <ReportError message="Classifica non disponibile." retry={retry} />
      ) : data?.entries.length ? (
        <ol className="org-leaderboard" role="list" aria-label="Classifica per presenze">
          {data.entries.map(({ member_id, name, total }, index) => (
            <li className="org-leaderboard-row" key={member_id} data-place={index + 1}>
              <span className="org-leaderboard-place" aria-hidden="true">{medals[index] ?? index + 1}</span>
              <Link to={`/org-admin/soci/${member_id}`} className="org-leaderboard-member">{name}</Link>
              <span className="org-leaderboard-count"><strong>{formatNumber(total)}</strong> {total === 1 ? "presenza" : "presenze"}</span>
            </li>
          ))}
        </ol>
      ) : <p className="org-analytics-empty">Nessuna presenza registrata.</p>}
    </section>
  );
}
