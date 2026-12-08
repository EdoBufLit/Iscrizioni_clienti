import { useEffect, useId, useState } from "react";
import { fetchOrgAdminMemberAttendance } from "../../../lib/api";
import { formatAttendanceMonth } from "../../../lib/attendanceMonths";
import "./MemberAttendanceSummary.css";

type Summary = Awaited<ReturnType<typeof fetchOrgAdminMemberAttendance>>;
type LoadState = { kind: "loading" } | { kind: "failed" } | { kind: "ready"; summary: Summary };
const formatCount = new Intl.NumberFormat("it-IT");

export default function MemberAttendanceSummary({ memberId, heading: Heading = "h2" }: { memberId: number; heading?: "h2" | "h3" }) {
  const headingId = useId();
  const [state, setState] = useState<LoadState>({ kind: "loading" });
  const [attempt, setAttempt] = useState(0);
  const [month, setMonth] = useState("");

  useEffect(() => {
    const request = new AbortController();
    async function load() {
      try {
        const summary = await fetchOrgAdminMemberAttendance(memberId, request.signal);
        if (!request.signal.aborted) setState({ kind: "ready", summary });
      } catch {
        if (!request.signal.aborted) setState({ kind: "failed" });
      }
    }

    void load();
    return () => request.abort();
  }, [memberId, attempt]);

  if (state.kind === "loading") return <p className="sr-only" role="status">Caricamento presenze</p>;
  if (state.kind === "ready" && !state.summary.enabled) return null;

  const months = state.kind === "ready"
    ? [...state.summary.months].sort((a, b) => b.month.localeCompare(a.month))
    : [];
  const selected = months.find((entry) => entry.month === month) ?? months[0];

  return (
    <section className="member-attendance-summary" aria-labelledby={headingId}>
      <div className="member-attendance-summary__header">
        <Heading id={headingId}>Presenze</Heading>
        {state.kind === "ready" && (
          <p><strong>{formatCount.format(state.summary.total)}</strong> totali</p>
        )}
      </div>
      {state.kind === "failed" ? (
        <div className="member-attendance-summary__error">
          <p role="status">Dati non disponibili.</p>
          <button type="button" onClick={() => {
            setState({ kind: "loading" });
            setAttempt((value) => value + 1);
          }}>
            Riprova
          </button>
        </div>
      ) : selected ? (
        <div className="member-attendance-summary__month">
          <select
            className="theme-input"
            aria-label="Mese delle presenze"
            value={selected.month}
            onChange={(event) => setMonth(event.target.value)}
          >
            {months.map(({ month: key }) => <option key={key} value={key}>{formatAttendanceMonth(key)}</option>)}
          </select>
          <p aria-live="polite" aria-atomic="true">
            <strong>{formatCount.format(selected.total)}</strong> {selected.total === 1 ? "presenza" : "presenze"}
          </p>
        </div>
      ) : (
        <p className="member-attendance-summary__empty">Nessuna presenza registrata.</p>
      )}
    </section>
  );
}
