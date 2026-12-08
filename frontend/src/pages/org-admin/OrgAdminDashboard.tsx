import { useCallback, useEffect, useState } from "react";
import { Link } from "react-router-dom";
import { useOrgAdmin } from "./OrgAdminLayout";
import { AnnualEditionBanner } from "../../components/theme/AnnualEditionBanner";
import { AttendanceLeaderboard, MembershipSnapshot, MembershipTrend } from "./components/OrgAdminAnalytics";
import "./OrgAdminDashboard.css";

const OrgAdminDashboard = () => {
  const { admin } = useOrgAdmin();
  const [videoGuideOpen, setVideoGuideOpen] = useState(false);
  const [videoGuideFailed, setVideoGuideFailed] = useState(false);

  useEffect(() => {
    if (!videoGuideOpen) return;
    const onKeyDown = (event: KeyboardEvent) => {
      if (event.key === "Escape") {
        setVideoGuideOpen(false);
      }
    };
    window.addEventListener("keydown", onKeyDown);
    return () => window.removeEventListener("keydown", onKeyDown);
  }, [videoGuideOpen]);

  return (
    <div className="container-shell org-overview" data-tour="admin-dashboard-home">
      <header className="flex flex-wrap items-center justify-between gap-2">
        <h2 className="text-2xl font-bold tracking-tight text-neutral-900">Panoramica</h2>
        <div className="flex flex-wrap gap-2">
          <Link to="/org-admin/inviti" className="btn-ghost min-h-11 px-3 text-sm font-semibold">Inviti</Link>
          <button type="button" className="btn-ghost min-h-11 px-3 text-sm font-semibold" onClick={() => {
            setVideoGuideFailed(false);
            setVideoGuideOpen(true);
          }}>
            Guida rapida
          </button>
        </div>
      </header>

      {admin && (
        <div className="org-analytics-grid" data-tour="admin-stats" key={admin.org_id}>
          <MembershipTrend />
          <AttendanceLeaderboard />
        </div>
      )}

      {admin && <MembershipSnapshot key={`kpis-${admin.org_id}`} />}
      <AnnualEditionBanner />
      {admin && <OnboardingChecklist key={admin.org_id} orgId={admin.org_id} />}

      {videoGuideOpen && (
        <div
          className="fixed inset-0 z-[90] flex items-center justify-center bg-neutral-900/95 p-4 backdrop-blur-sm transition-all animate-in fade-in duration-300"
          role="dialog"
          aria-modal="true"
          onClick={(event) => {
            if (event.target === event.currentTarget) {
              setVideoGuideOpen(false);
            }
          }}
        >
          <div className="relative w-full max-w-5xl shadow-2xl scale-in-center animate-in zoom-in-95 duration-300">
            <button
              type="button"
              className="absolute -top-12 right-0 p-2 text-white/70 hover:text-white flex items-center gap-2 text-sm font-bold uppercase tracking-widest transition-colors"
              onClick={() => setVideoGuideOpen(false)}
            >
              Chiudi <span className="text-xl">×</span>
            </button>
            <div className="aspect-video w-full overflow-hidden rounded-2xl border border-white/10 bg-black shadow-2xl">
              <video
                src="/videos/welcome_base.mp4"
                controls
                autoPlay
                playsInline
                className="h-full w-full object-contain"
                onError={() => setVideoGuideFailed(true)}
              />
            </div>
            {videoGuideFailed && (
              <p className="mt-4 text-center text-sm font-medium text-red-400">
                Il contenuto video non è al momento disponibile. Riprova più tardi.
              </p>
            )}
          </div>
        </div>
      )}
    </div>
  );
};

// Onboarding checklist

type CheckKey = "verify_data" | "first_member" | "verify_stock" | "contacts";
type CheckState = Record<CheckKey, boolean>;

const CHECKLIST_ITEMS: {
  key: CheckKey;
  label: string;
  hint: string;
  link?: { to: string; label: string };
}[] = [
  {
    key: "verify_data",
    label: "Configurazione associazione",
    hint: "Verifica che il nome e le impostazioni statuto/privacy siano conformi.",
  },
  {
    key: "first_member",
    label: "Anagrafica soci iniziale",
    hint: "Registra il primo socio o carica il database esistente via CSV.",
    link: { to: "/org-admin/soci", label: "Gestione soci" },
  },
  {
    key: "verify_stock",
    label: "Pacchetto tessere digitali",
    hint: "Assicurati di avere disponibilità di card per i nuovi iscritti.",
    link: { to: "/org-admin/tessere", label: "Stock tessere" },
  },
  {
    key: "contacts",
    label: "Recapiti istituzionali e PEC",
    hint: "Verifica email, telefono e PEC per le comunicazioni ufficiali.",
  },
];

const STORAGE_PREFIX = "onboarding_checklist_";

function loadChecks(orgId: number): CheckState {
  try {
    const raw = localStorage.getItem(`${STORAGE_PREFIX}${orgId}`);
    if (raw) return JSON.parse(raw);
  } catch {
    // ignore corrupted values
  }
  return { verify_data: false, first_member: false, verify_stock: false, contacts: false };
}

function saveChecks(orgId: number, state: CheckState) {
  localStorage.setItem(`${STORAGE_PREFIX}${orgId}`, JSON.stringify(state));
}

const OnboardingChecklist = ({ orgId }: { orgId: number }) => {
  const [checks, setChecks] = useState<CheckState>(() => loadChecks(orgId));

  const toggle = useCallback(
    (key: CheckKey) => {
      setChecks((prev) => {
        const next = { ...prev, [key]: !prev[key] };
        saveChecks(orgId, next);
        return next;
      });
    },
    [orgId],
  );

  const done = Object.values(checks).filter(Boolean).length;
  const total = CHECKLIST_ITEMS.length;
  const allDone = done === total;

  return (
    <details className="org-section-panel org-overview__panel">
      <summary className="org-overview__checklist-toggle">
        Checklist di attivazione <span className="org-overview__check-count">{done} di {total} completati</span>
      </summary>

      <ul className="org-overview__checklist">
        {CHECKLIST_ITEMS.map((item) => {
          const checked = checks[item.key];
          const hintId = `overview-check-${item.key}`;
          return (
            <li key={item.key}>
              <label className="org-overview__check">
                <input type="checkbox" checked={checked} aria-labelledby={`${hintId}-title`} aria-describedby={hintId} onChange={() => toggle(item.key)} />
                <span>
                  <span className="org-overview__check-title" id={`${hintId}-title`}>{item.label}</span>
                  <span className="org-overview__check-hint" id={hintId}>{item.hint}</span>
                </span>
              </label>
              {item.link && !checked && (
                <Link to={item.link.to} className="org-overview__check-link">
                  {item.link.label}
                </Link>
              )}
            </li>
          );
        })}
      </ul>

      {allDone && (
        <p className="mt-3 text-sm font-semibold text-[var(--oa-success)]" role="status">
          La piattaforma è ora operativa al 100%.
        </p>
      )}
    </details>
  );
};

export default OrgAdminDashboard;
