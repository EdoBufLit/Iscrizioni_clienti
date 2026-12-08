import { useApiCache } from "../../hooks/useApiCache";
import { useCallback, useEffect, useState } from "react";
import { Link, useNavigate } from "react-router-dom";
import {
  fetchOrgAdminMetrics,
  fetchOrgAdminReferralSummary,
  AuthError,
  type OrgAdminMetrics,
  type OrgAdminReferralSummary,
} from "../../lib/api";
import { useOrgAdmin } from "./OrgAdminLayout";
import Skeleton from "../../components/ui/Skeleton";
import { AnnualEditionBanner } from "../../components/theme/AnnualEditionBanner";
import { KpiCard } from "./components/OrgAdminPrimitives";
import "./OrgAdminDashboard.css";

const CARD_META: {
  key: keyof OrgAdminMetrics;
  label: string;
  description: string;
  icon: string;
  format: (v: number | null) => string;
  href?: string;
}[] = [
  {
    key: "active_members_count",
    label: "Soci attivi",
    description: "Con tessera emessa e valida.",
    icon: "M15 19.128a9.38 9.38 0 0 0 2.625.372 9.337 9.337 0 0 0 4.121-.952 4.125 4.125 0 0 0-7.533-2.493M15 19.128v-.003c0-1.113-.285-2.16-.786-3.07M15 19.128H5.228A2.25 2.25 0 0 1 3 16.878v-.003c0-1.113.285-2.16.786-3.07m0 0a9.337 9.337 0 0 1 4.121-.952 9.38 9.38 0 0 1 2.625.372M15.97 13.856a9.337 9.337 0 0 1 4.121-.952M12.534 7.828a3.175 3.175 0 1 1-5.196 0m5.196 0a3 3 0 1 0-5.196 0M19.5 9.375a2.25 2.25 0 1 1-4.5 0 2.25 2.25 0 0 1 4.5 0Z",
    format: (v) => String(v ?? 0),
  },
  {
    key: "cards_remaining",
    label: "Tessere rimanenti",
    description: "Disponibili da assegnare.",
    icon: "M15 9h3.75M15 12h3.75M15 15h3.75M4.5 19.5h15a2.25 2.25 0 0 0 2.25-2.25V6.75A2.25 2.25 0 0 0 19.5 4.5h-15a2.25 2.25 0 0 0-2.25 2.25v10.5A2.25 2.25 0 0 0 4.5 19.5Zm6-10.125a1.875 1.875 0 1 1-3.75 0 1.875 1.875 0 0 1 3.75 0Zm-1.875 6.375a3 3 0 0 0-3 3h6a3 3 0 0 0-3-3Z",
    format: (v) => (v === null ? "N/D" : String(v)),
  },
  {
    key: "pending_requests_count",
    label: "Richieste in verifica",
    description: "Da approvare, senza tessera.",
    icon: "M12 6v6h4.5m4.5 0a9 9 0 1 1-18 0 9 9 0 0 1 18 0Z",
    format: (v) => (v === null ? "N/D" : String(v)),
    href: "/org-admin/soci?status=pending",
  },
  {
    key: "documents_pending_review",
    href: "/org-admin/soci?status=review&docs=pending&review=documents",
    label: "Documenti da rivedere",
    description: "In attesa di approvazione.",
    icon: "M12 7.5h6m-6 3h6m-6 3h3m-6.75 5.25h9A2.25 2.25 0 0 0 19.5 16.5V6.75A2.25 2.25 0 0 0 17.25 4.5h-9A2.25 2.25 0 0 0 6 6.75v9.75A2.25 2.25 0 0 0 8.25 18.75Z",
    format: (v) => (v === null ? "N/D" : String(v)),
  },
  {
    key: "documents_rejected",
    label: "Documenti rigettati",
    description: "Da correggere e reinviare.",
    icon: "M12 9v3.75m0 3h.008v.008H12v-.008Zm9-3.75a9 9 0 1 1-18 0 9 9 0 0 1 18 0Z",
    format: (v) => (v === null ? "N/D" : String(v)),
  },
];

const formatDateTime = (value: string | null | undefined) => {
  if (!value) return "-";
  const date = new Date(value);
  if (Number.isNaN(date.getTime())) return value;
  return date.toLocaleString("it-IT", {
    day: "2-digit",
    month: "2-digit",
    year: "numeric",
    hour: "2-digit",
    minute: "2-digit",
  });
};

const OrgAdminDashboard = () => {
  const { admin, loading: adminLoading } = useOrgAdmin();
  const cachedMetrics = useApiCache<OrgAdminMetrics>("org-admin:metrics");
  const [metrics, setMetrics] = useState<OrgAdminMetrics | null>(() => cachedMetrics ?? null);
  const [referralSummary, setReferralSummary] = useState<OrgAdminReferralSummary | null>(null);
  const [loading, setLoading] = useState(!cachedMetrics);
  const [metricsError, setMetricsError] = useState(false);
  const [referralError, setReferralError] = useState("");
  const [videoGuideOpen, setVideoGuideOpen] = useState(false);
  const [videoGuideFailed, setVideoGuideFailed] = useState(false);
  const navigate = useNavigate();

  const loadDashboardData = useCallback(async () => {
    if (adminLoading || !admin) return;

    if (!cachedMetrics) setLoading(true);
    const [metricsResult, referralResult] = await Promise.allSettled([
      fetchOrgAdminMetrics(),
      fetchOrgAdminReferralSummary(),
    ]);

    if (metricsResult.status === "fulfilled") {
      setMetrics(metricsResult.value);
      setMetricsError(false);
    } else {
      const err = metricsResult.reason;
      if (err instanceof AuthError) {
        navigate("/org-admin/login", { replace: true });
        return;
      }
      setMetricsError(true);
    }

    if (referralResult.status === "fulfilled") {
      setReferralSummary(referralResult.value);
      setReferralError("");
    } else {
      const err = referralResult.reason;
      if (err instanceof AuthError) {
        navigate("/org-admin/login", { replace: true });
        return;
      }
      setReferralError(err instanceof Error ? err.message : "Errore caricamento inviti.");
    }

    setLoading(false);
  }, [admin, adminLoading, navigate]);

  useEffect(() => {
    if (adminLoading || !admin) return;
    void loadDashboardData().catch((err) => {
      if (err instanceof AuthError) {
        navigate("/org-admin/login", { replace: true });
      } else {
        setMetricsError(true);
        setReferralError(err instanceof Error ? err.message : "Errore caricamento inviti.");
        setLoading(false);
      }
    });
  }, [admin, adminLoading, loadDashboardData, navigate]);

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

  useEffect(() => { if (cachedMetrics) { setMetrics(cachedMetrics); setLoading(false); setMetricsError(false); } }, [cachedMetrics]);

  const isLoading = adminLoading || loading;

  return (
    <div className="container-shell org-overview" data-tour="admin-dashboard-home">
      <header className="space-y-3">
        <div className="flex flex-wrap items-center justify-between gap-x-4 gap-y-2">
          <div>
            <h2 className="text-2xl font-bold tracking-tight text-neutral-900">Panoramica operativa</h2>
            <p className="mt-1 text-sm font-medium text-neutral-500">
              Monitora lo stato e le performance della tua associazione.
            </p>
          </div>
          <button
            type="button"
            className="btn-ghost min-h-11 px-3 text-sm font-semibold"
            onClick={() => {
              setVideoGuideFailed(false);
              setVideoGuideOpen(true);
            }}
          >
            <svg className="mr-2 h-4 w-4" fill="none" viewBox="0 0 24 24" stroke="currentColor" strokeWidth={2}>
              <path strokeLinecap="round" strokeLinejoin="round" d="M21 12a9 9 0 11-18 0 9 9 0 0118 0z" />
              <path strokeLinecap="round" strokeLinejoin="round" d="M15.91 11.672a.375.375 0 010 .656l-5.603 3.113a.375.375 0 01-.557-.328V8.887c0-.286.307-.466.557-.327l5.603 3.112z" />
            </svg>
            Guida rapida
          </button>
        </div>
        <AnnualEditionBanner />
      </header>

      {isLoading ? (
        <div className="org-overview__stats" role="status" aria-label="Caricamento indicatori">
          {CARD_META.map(({ key }) => (
            <div key={key} className="org-kpi-card" aria-hidden="true">
              <div className="org-kpi-card__body w-full">
                <Skeleton className="h-3 w-3/4" />
                <Skeleton className="h-6 w-10" />
                <Skeleton className="h-3 w-full" />
              </div>
            </div>
          ))}
        </div>
      ) : metricsError ? (
        <div className="rounded-xl border border-red-200/50 bg-red-50/50 p-8 text-center space-y-3">
          <div className="mx-auto h-12 w-12 rounded-full bg-red-100 text-red-600 flex items-center justify-center">
            <svg className="h-6 w-6" fill="none" viewBox="0 0 24 24" stroke="currentColor" strokeWidth={2}>
              <path strokeLinecap="round" strokeLinejoin="round" d="M12 9v2m0 4h.01m-6.938 4h13.856c1.54 0 2.502-1.667 1.732-3L13.732 4c-.77-1.333-2.694-1.333-3.464 0L3.34 16c-.77 1.333.192 3 1.732 3z" />
            </svg>
          </div>
          <h3 className="text-lg font-bold text-red-900">Errore caricamento metriche</h3>
          <p className="text-sm font-medium text-red-600/80 max-w-md mx-auto">
            Non è stato possibile recuperare i dati operativi. Ricarica la pagina o contatta il supporto se il problema persiste.
          </p>
          <button onClick={() => void loadDashboardData()} className="btn-ghost !border-red-200 !text-red-700 hover:!bg-red-100">
            Riprova
          </button>
        </div>
      ) : (
        <div className="org-overview__stats" role="group" aria-label="Indicatori operativi" data-tour="admin-stats">
          {CARD_META.map((card) => {
            const value = metrics?.[card.key] ?? null;
            const total = card.key === "cards_remaining" ? metrics?.cards_total : null;
            const used = metrics?.cards_used ?? 0;
            const exhausted = total != null && value === 0;
            const content = (
              <KpiCard
                label={card.label}
                value={card.format(value)}
                tone={exhausted ? "danger" : "default"}
                icon={(
                  <svg width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth={1.8} aria-hidden="true" focusable="false">
                    <path d={card.icon} />
                  </svg>
                )}
                hint={(
                  <>
                    {exhausted ? "Nessuna tessera disponibile." : card.description}
                    {total != null && <span className="org-overview__stock">{used} usate / {total} totali</span>}
                  </>
                )}
              />
            );

            return card.href ? (
              <Link key={card.key} to={card.href} className="org-overview__stat-link">
                {content}
              </Link>
            ) : (
              <div key={card.key}>{content}</div>
            );
          })}
        </div>
      )}

      {!isLoading && !metricsError && metrics && (
        <div className="rounded-lg border border-brand/15 bg-brand/5 px-4 py-3 text-sm leading-6 text-brand-dark">
          <span className="font-semibold">Conteggio operativo:</span>{" "}
          {metrics.members_count} include {metrics.active_members_count ?? metrics.cards_used ?? 0} soci attivi con tessera
          e {metrics.pending_requests_count ?? 0} richieste non ancora approvate. Le richieste non consumano tessere finche
          non vengono approvate.
        </div>
      )}

      {!isLoading && !metricsError && (
        <section className="org-section-panel org-overview__panel" aria-labelledby="overview-referrals-title">
          <div className="flex flex-wrap items-center justify-between gap-3">
            <div className="max-w-xl">
              <div className="flex items-center gap-3">
                <div>
                  <h3 id="overview-referrals-title" className="org-section-panel__title">Riepilogo inviti</h3>
                  <p className="mt-1 text-sm font-medium text-neutral-500">
                    Performance del programma referral e premi assegnati.
                  </p>
                </div>
              </div>
            </div>
            <Link to="/org-admin/inviti" className="btn-ghost min-h-11 px-3 text-sm font-semibold">
              Gestione Inviti
              <svg className="ml-2 h-4 w-4" fill="none" viewBox="0 0 24 24" stroke="currentColor" strokeWidth={2.5} aria-hidden="true">
                <path strokeLinecap="round" strokeLinejoin="round" d="M13.5 4.5L21 12m0 0l-7.5 7.5M21 12H3" />
              </svg>
            </Link>
          </div>

          {referralError ? (
            <div className="mt-8 rounded-lg border border-red-100 bg-red-50/50 p-4 text-sm font-medium text-red-600 flex items-center gap-3">
              <svg className="h-5 w-5 shrink-0" fill="none" viewBox="0 0 24 24" stroke="currentColor">
                <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M12 8v4m0 4h.01M21 12a9 9 0 11-18 0 9 9 0 0118 0z" />
              </svg>
              {referralError}
            </div>
          ) : (
            <div className="org-overview__stats org-overview__referrals">
              {[
                { label: "Inviti inviati", value: referralSummary?.stats.sent },
                { label: "Approvati", value: referralSummary?.stats.approved },
                { label: "Ruote concluse", value: referralSummary?.stats.rewarded },
              ].map(({ label, value }) => (
                <KpiCard key={label} label={label} value={value ?? 0} />
              ))}
            </div>
          )}

          {referralSummary?.latest_reward?.title && (
            <div className="mt-8 rounded-2xl border border-emerald-200/50 bg-emerald-50/40 p-5 flex items-center gap-4 animate-in fade-in slide-in-from-left-4 duration-500">
              <div className="h-12 w-12 shrink-0 rounded-full bg-emerald-100 text-emerald-600 flex items-center justify-center shadow-inner">
                <span className="text-xl">🏆</span>
              </div>
              <div className="flex-1 min-w-0">
                <p className="text-[10px] font-bold uppercase tracking-widest text-emerald-700/70">
                  Ultimo traguardo raggiunto
                </p>
                <p className="mt-1 text-base font-bold text-emerald-900 truncate">
                  {referralSummary.latest_reward.title}
                </p>
                <p className="mt-0.5 text-xs font-medium text-emerald-600/80">
                  Assegnato il {formatDateTime(referralSummary.latest_reward.rewarded_at)}
                </p>
              </div>
            </div>
          )}
          
        </section>
      )}

      {!isLoading && !metricsError && admin && (
        <OnboardingChecklist orgId={admin.org_id} />
      )}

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
    <section className="org-section-panel org-overview__panel" aria-labelledby="overview-checklist-title">
      <div className="flex flex-wrap items-baseline justify-between gap-2">
        <h3 id="overview-checklist-title" className="org-section-panel__title">Checklist di attivazione</h3>
        <p className="org-overview__check-count">{done} di {total} completati</p>
      </div>
      <p className="mt-1 text-sm text-[var(--oa-muted)]">Passaggi per rendere operativa la piattaforma.</p>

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
    </section>
  );
};

export default OrgAdminDashboard;
