import { useApiCache } from "../../hooks/useApiCache";
import { readCachedApi } from "../../lib/swrCache";
import { membersCacheKey } from "../../lib/dashboardCacheKeys";
import { useCallback, useEffect, useMemo, useRef, useState } from "react";
import { useNavigate, useSearchParams } from "react-router-dom";
import {
  fetchOrgAdminMembers,
  fetchOrgAdminMetrics,
  fetchOrgAdminMembershipSettings,
  AuthError,
  type OrgAdminMember,
  type OrgAdminMembersResponse,
  type OrgAdminMetrics,
  type OrgAdminMembershipSettings,
} from "../../lib/api";
import { useOrgAdmin } from "./OrgAdminLayout";
import CampaignSegmentActions from "./components/CampaignSegmentActions";
import DocumentReviewQueue from "./components/DocumentReviewQueue";
import CreateMemberModal from "./components/CreateMemberModal";
import MemberImportModal from "./components/MemberImportModal";
import MemberBulkActions from "./components/MemberBulkActions";
import useMemberSelection from "../../hooks/useMemberSelection";
import DebouncedSearchInput from "./components/DebouncedSearchInput";
import MembersTable from "./components/MembersTable";
import ModalShell from "../../components/ui/ModalShell";
import { useToast } from "../../components/ui/ToastProvider";
import { formatMemberDate } from "../../lib/memberDates";
import { displayCardNumber } from "../../lib/cardIdentity";
import { memberLifecycleStatusMeta, memberWorkflowStatusMeta, resolveStatusMeta } from "../../lib/statusLabels";
import { DetailPanel, KpiCard, SectionPanel, StatusChip } from "./components/OrgAdminPrimitives";
import MemberAttendanceSummary from "./components/MemberAttendanceSummary";
import "./OrgAdminMembers.css";

const STATUS_OPTIONS = [
  { value: "active", label: "Mostra: Attivi", chipLabel: "Attivi" },
  { value: "all", label: "Mostra: Tutti", chipLabel: "Tutti" },
  { value: "expiring", label: "Mostra: In scadenza", chipLabel: "In scadenza" },
  { value: "review", label: "Mostra: Da verificare", chipLabel: "Da verificare" },
  { value: "pending", label: "Mostra: Da approvare", chipLabel: "Da approvare" },
  { value: "expired", label: "Mostra: Scaduti", chipLabel: "Scaduti" },
  { value: "deleted", label: "Mostra: Eliminati", chipLabel: "Eliminati" },
];

const ACCESS_OPTIONS = [
  { value: "", label: "Accesso (tutti)", chipLabel: "Tutti" },
  { value: "with", label: "Con accesso", chipLabel: "Con accesso" },
  { value: "without", label: "Senza accesso", chipLabel: "Senza accesso" },
];

const SOURCE_OPTIONS = [
  { value: "", label: "Iscrizione (tutte)", chipLabel: "Tutte" },
  { value: "online", label: "Online", chipLabel: "Online" },
  { value: "manual", label: "Manuale", chipLabel: "Manuale" },
];

const DOCS_OPTIONS = [
  { value: "", label: "Documenti (tutti)", chipLabel: "Tutti" },
  { value: "pending", label: "Documenti da verificare", chipLabel: "In verifica" },
  { value: "rejected", label: "Documenti rigettati", chipLabel: "Rigettati" },
  { value: "approved", label: "Documenti approvati", chipLabel: "Approvati" },
];

const ORDER_OPTIONS = [
  { value: "joined_at_desc", label: "Data iscrizione (recenti)", chipLabel: "Più recenti", pillLabel: "Più recenti" },
  { value: "joined_at_asc", label: "Data iscrizione (meno recenti)", chipLabel: "Meno recenti", pillLabel: "Meno recenti" },
  { value: "last_name_asc", label: "Cognome (A-Z)", chipLabel: "Cognome A-Z", pillLabel: "A-Z" },
  { value: "last_name_desc", label: "Cognome (Z-A)", chipLabel: "Cognome Z-A", pillLabel: "Z-A" },
  { value: "status_asc", label: "Stato (A-Z)", chipLabel: "Stato A-Z", pillLabel: "Stato A-Z" },
  { value: "status_desc", label: "Stato (Z-A)", chipLabel: "Stato Z-A", pillLabel: "Stato Z-A" },
];

const MOBILE_ORDER_OPTIONS = ORDER_OPTIONS;

const PAGE_SIZE = 25;

function memberInitials(name: string) {
  return name
    .split(/\s+/)
    .filter(Boolean)
    .slice(0, 2)
    .map((part) => part[0]?.toUpperCase() || "")
    .join("") || "S";
}

function workflowTone(member: OrgAdminMember): "success" | "warning" | "danger" | "muted" {
  const status = (member.status || "").toUpperCase();
  if (member.deleted_at || status === "DELETED") return "muted";
  if (status === "EXPIRED" || member.workflow_status === "rejected") return "danger";
  if (status === "PENDING" || member.workflow_status?.startsWith("pending")) return "warning";
  if (status === "ACTIVE" || member.workflow_status === "active") return "success";
  return "muted";
}

type CreatedMember = {
  id: number;
  first_name: string;
  last_name: string;
  email_sent?: boolean;
  email_status?: string;
  registration_email_status?: string;
};

const OrgAdminMembers = () => {
  const { admin, loading: adminLoading } = useOrgAdmin();
  const navigate = useNavigate();
  const { showToast } = useToast();
  const [searchParams, setSearchParams] = useSearchParams();
  const synchronizedSearch = useRef(searchParams.toString());

  const [error, setError] = useState(false);
  const membersRequestId = useRef(0);

  const [debouncedSearch, setDebouncedSearch] = useState(searchParams.get("q") || "");
  const [status, setStatus] = useState(searchParams.get("status") || "active");
  const [access, setAccess] = useState(searchParams.get("access") || "");
  const [source, setSource] = useState(searchParams.get("source") || "");
  const [docs, setDocs] = useState(searchParams.get("docs") || "");
  const [order, setOrder] = useState(searchParams.get("order") || "joined_at_desc");
  const [page, setPage] = useState(Math.max(1, Number(searchParams.get("page") || 1) || 1));

  const cacheKey = membersCacheKey({ q: debouncedSearch, status, access, source, docs, order, limit: PAGE_SIZE, offset: (page - 1) * PAGE_SIZE });
  const cachedMembers = useApiCache<OrgAdminMembersResponse>(cacheKey);
  const cachedMetrics = useApiCache<OrgAdminMetrics>("org-admin:metrics");
  const cachedSettings = useApiCache<OrgAdminMembershipSettings>("org-admin:membership-settings");
  const [members, setMembers] = useState<OrgAdminMember[]>(() => cachedMembers?.items ?? []);
  const [total, setTotal] = useState(() => cachedMembers?.total ?? 0);
  const [metrics, setMetrics] = useState<OrgAdminMetrics | null>(() => cachedMetrics ?? null);
  const [membershipSettings, setMembershipSettings] = useState<OrgAdminMembershipSettings | null>(() => cachedSettings ?? null);
  const [loading, setLoading] = useState(!cachedMembers);
  useEffect(() => { if (cachedMembers) { setMembers(cachedMembers.items); setTotal(cachedMembers.total); setLoading(false); setError(false); } }, [cachedMembers]);
  useEffect(() => { if (cachedMetrics) setMetrics(cachedMetrics); }, [cachedMetrics]);
  useEffect(() => { if (cachedSettings) setMembershipSettings(cachedSettings); }, [cachedSettings]);

  const [reviewOpen, setReviewOpen] = useState(searchParams.get("review") === "documents");
  const [showModal, setShowModal] = useState(false);
  const [showImportModal, setShowImportModal] = useState(false);
  const [showFiltersSheet, setShowFiltersSheet] = useState(false);
  const [showActionsSheet, setShowActionsSheet] = useState(false);
  const [mobileSelectionMode, setMobileSelectionMode] = useState(false);
  const [searchResetKey, setSearchResetKey] = useState(0);
  const [successMessage, setSuccessMessage] = useState("");
  const [createdMemberId, setCreatedMemberId] = useState<number | null>(null);
  const [selectedMemberId, setSelectedMemberId] = useState<number | null>(null);
  const [wideProfile, setWideProfile] = useState(() => Boolean(window.matchMedia?.("(min-width: 1440px)").matches));
  const profileCloseRef = useRef<HTMLButtonElement>(null);
  const bulkSelection = useMemberSelection(
    { q: debouncedSearch || undefined, status, access: access || undefined, source: source || undefined, docs: docs || undefined, order },
    members.map((member) => member.id),
    total,
  );

  const loadMembershipSettings = useCallback(async () => {
    if (adminLoading || !admin) return;
    try {
      const settings = await fetchOrgAdminMembershipSettings();
      setMembershipSettings(settings);
    } catch (err) {
      if (err instanceof AuthError) {
        navigate("/org-admin/login", { replace: true });
      }
    }
  }, [adminLoading, admin, navigate]);

  const loadMetrics = useCallback(async () => {
    if (adminLoading || !admin) return;
    try {
      setMetrics(await fetchOrgAdminMetrics());
    } catch (err) {
      if (err instanceof AuthError) {
        navigate("/org-admin/login", { replace: true });
      }
    }
  }, [adminLoading, admin, navigate]);

  const loadMembers = useCallback(async () => {
    const requestId = ++membersRequestId.current;
    if (adminLoading || !admin) {
      return;
    }

    const warm = readCachedApi<OrgAdminMembersResponse>(cacheKey);
    if (warm) { setMembers(warm.items); setTotal(warm.total); }
    setLoading(!warm);
    setError(false);

    try {
      const response = await fetchOrgAdminMembers({
        q: debouncedSearch || undefined,
        status: status || undefined,
        access: access || undefined,
        source: source || undefined,
        docs: docs || undefined,
        order: order || undefined,
        limit: PAGE_SIZE,
        offset: (page - 1) * PAGE_SIZE,
      });
      if (requestId !== membersRequestId.current) return;
      setMembers(response.items);
      setTotal(response.total);
      setSelectedMemberId((current) => {
        if (current && response.items.some((member) => member.id === current)) return current;
        return null;
      });
    } catch (err) {
      if (requestId !== membersRequestId.current) return;
      if (err instanceof AuthError) {
        navigate("/org-admin/login", { replace: true });
      } else {
        setError(true);
      }
    } finally {
      if (requestId === membersRequestId.current) setLoading(false);
    }
  }, [adminLoading, admin, debouncedSearch, status, access, source, docs, order, page, navigate, cacheKey]);

  useEffect(() => {
    void loadMembers();
    return () => {
      membersRequestId.current += 1;
    };
  }, [loadMembers]);

  useEffect(() => {
    void loadMembershipSettings();
  }, [loadMembershipSettings]);

  useEffect(() => {
    void loadMetrics();
  }, [loadMetrics]);

  const closeFiltersSheet = useCallback(() => setShowFiltersSheet(false), []);
  const closeActionsSheet = useCallback(() => setShowActionsSheet(false), []);
  const closeQuickProfile = useCallback(() => {
    setSelectedMemberId(null);
    window.requestAnimationFrame(() => {
      if (document.activeElement === document.body || document.activeElement === profileCloseRef.current) {
        const row = document.querySelector<HTMLElement>(`[data-member-id="${selectedMemberId}"]`);
        (row ?? document.querySelector<HTMLElement>('input[type="search"]'))?.focus();
      }
    });
  }, [selectedMemberId]);
  useEffect(() => {
    if (!window.matchMedia) return;
    const media = window.matchMedia("(min-width: 1440px)");
    const update = () => setWideProfile(media.matches);
    media.addEventListener("change", update);
    return () => media.removeEventListener("change", update);
  }, []);
  useEffect(() => {
    if (!wideProfile || selectedMemberId === null) return;
    const onEscape = (event: KeyboardEvent) => {
      if (event.key === "Escape" && !document.querySelector('[role="dialog"]')) closeQuickProfile();
    };
    window.addEventListener("keydown", onEscape);
    return () => window.removeEventListener("keydown", onEscape);
  }, [wideProfile, selectedMemberId, closeQuickProfile]);
  useEffect(() => {
    if (!window.matchMedia) return;
    const media = window.matchMedia("(min-width: 768px)");
    const closeDesktopSheets = () => {
      if (media.matches) { closeFiltersSheet(); closeActionsSheet(); }
    };
    closeDesktopSheets();
    media.addEventListener("change", closeDesktopSheets);
    return () => media.removeEventListener("change", closeDesktopSheets);
  }, [closeActionsSheet, closeFiltersSheet]);

  useEffect(() => {
    const currentSearch = searchParams.toString();
    // A navigation to this mounted page must replace the previous filters.
    // Remember our own URL writes so typing/filter changes do not reset them.
    if (currentSearch !== synchronizedSearch.current) {
      synchronizedSearch.current = currentSearch;
      setDebouncedSearch(searchParams.get("q") || "");
      setStatus(searchParams.get("status") || "active");
      setAccess(searchParams.get("access") || "");
      setSource(searchParams.get("source") || "");
      setDocs(searchParams.get("docs") || "");
      setOrder(searchParams.get("order") || "joined_at_desc");
      setPage(Math.max(1, Number(searchParams.get("page") || 1) || 1));
      setReviewOpen(searchParams.get("review") === "documents");
      setSelectedMemberId(null);
      setSearchResetKey(value => value + 1);
      return;
    }
    const next = new URLSearchParams();
    if (debouncedSearch) next.set("q", debouncedSearch);
    if (status !== "active") next.set("status", status);
    if (access) next.set("access", access);
    if (source) next.set("source", source);
    if (docs) next.set("docs", docs);
    if (order !== "joined_at_desc") next.set("order", order);
    if (page > 1) next.set("page", String(page));
    if (reviewOpen) next.set("review", "documents");
    if (next.toString() !== currentSearch) {
      synchronizedSearch.current = next.toString();
      setSearchParams(next, { replace: true });
    }
  }, [access, debouncedSearch, docs, order, page, reviewOpen, searchParams, setSearchParams, source, status]);

  const isLoading = adminLoading || loading;
  const totalPages = Math.max(1, Math.ceil(total / PAGE_SIZE));
  const startIndex = total === 0 ? 0 : (page - 1) * PAGE_SIZE + 1;
  const endIndex = Math.min(page * PAGE_SIZE, total);
  const hasFilters =
    Boolean(debouncedSearch) ||
    status !== "active" ||
    Boolean(access) ||
    Boolean(source) ||
    Boolean(docs) ||
    order !== "joined_at_desc";
  const selectedMember = useMemo(
    () => members.find((member) => member.id === selectedMemberId) || null,
    [members, selectedMemberId],
  );
  const expiringSoonCount = metrics?.expiring_members_count ?? 0;
  const missingDocumentsCount = metrics?.members_pending_documents_review_count ?? 0;
  const pendingRequestsCount = metrics?.pending_requests_count ?? 0;
  const activeMembersCount = metrics?.active_members_count ?? 0;
  const toVerifyCount = metrics?.members_to_review_count ?? 0;

  const onFilterChange = useCallback((setter: (value: string) => void, value: string) => {
    setter(value);
    setPage(1);
    setSelectedMemberId(null);
  }, []);

  const applyKpiFilter = (nextStatus: string, nextDocs = "") => {
    setDebouncedSearch(""); setAccess(""); setSource(""); setOrder("joined_at_desc");
    setStatus(nextStatus); setDocs(nextDocs); setPage(1); setSelectedMemberId(null);
    setSearchResetKey(value => value + 1);
  };
  const globalKpiFilter = !debouncedSearch && !access && !source && order === "joined_at_desc";

  const activeFilterPills = useMemo(() => {
    const pills: Array<{ key: string; label: string; onRemove: () => void }> = [];
    if (!["active", "all", "review", "expiring"].includes(status)) {
      pills.push({
        key: "status",
        label: `Stato: ${STATUS_OPTIONS.find((opt) => opt.value === status)?.chipLabel ?? status}`,
        onRemove: () => onFilterChange(setStatus, "active"),
      });
    }
    if (docs) {
      const docOpt = DOCS_OPTIONS.find((opt) => opt.value === docs);
      pills.push({
        key: "docs",
        label: `Documenti: ${docOpt?.chipLabel ?? docs}`,
        onRemove: () => onFilterChange(setDocs, ""),
      });
    }
    if (access) {
      const accessOpt = ACCESS_OPTIONS.find((opt) => opt.value === access);
      pills.push({
        key: "access",
        label: `Accesso: ${accessOpt?.chipLabel ?? access}`,
        onRemove: () => onFilterChange(setAccess, ""),
      });
    }
    if (source) {
      const sourceOpt = SOURCE_OPTIONS.find((opt) => opt.value === source);
      pills.push({
        key: "source",
        label: `Iscrizione: ${sourceOpt?.chipLabel ?? source}`,
        onRemove: () => onFilterChange(setSource, ""),
      });
    }
    if (order !== "joined_at_desc") {
      const orderOpt = ORDER_OPTIONS.find((opt) => opt.value === order);
      pills.push({
        key: "order",
        label: `Ordine: ${orderOpt?.pillLabel ?? order}`,
        onRemove: () => onFilterChange(setOrder, "joined_at_desc"),
      });
    }
    return pills;
  }, [access, docs, onFilterChange, order, source, status]);

  const activeSheetFiltersCount = useMemo(
    () =>
      [
        status !== "active",
        Boolean(docs),
        Boolean(access),
        Boolean(source),
        order !== "joined_at_desc",
      ].filter(Boolean).length,
    [access, docs, order, source, status],
  );

  const resetFilters = useCallback(() => {
    setDebouncedSearch("");
    setStatus("active");
    setAccess("");
    setSource("");
    setDocs("");
    setOrder("joined_at_desc");
    setPage(1);
    setSelectedMemberId(null);
    setSearchResetKey((prev) => prev + 1);
  }, []);

  const handleCreated = useCallback(
    async (created: CreatedMember) => {
      setShowModal(false);
      setSuccessMessage(
        `Socio ${created.first_name} ${created.last_name} creato con successo.${
          created.email_status === "deferred"
            ? " Accesso previsto dopo attivazione."
            : created.email_status === "queued"
            ? " Accesso accodato."
            : created.email_sent
              ? " Accesso inviato via email."
              : ""
        }`
      );
      setCreatedMemberId(created.id);
      showToast({ tone: "success", title: "Socio creato", message: `${created.first_name} ${created.last_name}: profilo salvato. ${(created.registration_email_status ?? created.email_status) === "queued" ? "Email per password e documenti accodata." : "Puoi inviare l’invito e attivare il socio da qui."}` });
      navigate(`/org-admin/soci/${created.id}`, { state: { memberCreated: true } });
    },
    [navigate, showToast]
  );

  const handleOpenMember = useCallback(
    (memberId: number) => {
      navigate(`/org-admin/soci/${memberId}`);
    },
    [navigate]
  );

  return (
    <div className="container-shell org-admin-mobile-page org-admin-members-page py-10 space-y-6">
      <header className="org-page-header org-admin-members-header">
        <div className="min-w-0">
          <p className="org-eyebrow hidden md:block">Soci e tessere</p>
          <h1 className="org-page-header__title flex items-baseline gap-1.5">
            <span>Soci</span>
            <span className="org-admin-members-header__count md:hidden">({total})</span>
          </h1>
          <p className="org-page-header__subtitle hidden md:block">
            Gestisci i soci, le tessere e la documentazione associativa.
          </p>
        </div>
        {!adminLoading && admin ? (
          <div className="org-page-header__actions flex items-center gap-2 md:flex-wrap md:gap-3">
            <button
              type="button"
              onClick={() => {
                setSuccessMessage("");
                setCreatedMemberId(null);
                setShowModal(true);
              }}
              className="btn-primary org-admin-members-header__add"
              data-tour="admin-add-member"
            >
              <svg className="mr-1.5 h-4 w-4 md:mr-2" fill="none" viewBox="0 0 24 24" stroke="currentColor" strokeWidth={2.5}>
                <path strokeLinecap="round" strokeLinejoin="round" d="M12 4.5v15m7.5-7.5h-15" />
              </svg>
              <span className="md:hidden">Socio</span>
              <span className="hidden md:inline">Aggiungi socio</span>
            </button>
            <button
              type="button"
              onClick={() => setShowActionsSheet(true)}
              className="btn-secondary org-admin-members-header__more md:!hidden"
              aria-label="Azioni secondarie"
              aria-expanded={showActionsSheet}
            >
              <svg className="h-5 w-5" viewBox="0 0 24 24" fill="currentColor" aria-hidden="true">
                <circle cx="5" cy="12" r="1.8" />
                <circle cx="12" cy="12" r="1.8" />
                <circle cx="19" cy="12" r="1.8" />
              </svg>
            </button>
            <button
              type="button"
              onClick={() => {
                setSuccessMessage("");
                setCreatedMemberId(null);
                setShowImportModal(true);
              }}
              className="btn-secondary !hidden md:!inline-flex"
            >
              Importa CSV
            </button>
            <button
              type="button"
              onClick={() => navigate("/org-admin/presenze")}
              className="btn-secondary !hidden md:!inline-flex"
            >
              <svg className="mr-2 h-4 w-4" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth={2} aria-hidden="true">
                <path strokeLinecap="round" strokeLinejoin="round" d="M4 8V4h4M16 4h4v4M20 16v4h-4M8 20H4v-4M8 8h3v3H8V8Zm5 0h3v3h-3V8Zm-5 5h3v3H8v-3Zm6 0h2v2h-2v-2Z" />
              </svg>
              Registra presenza
            </button>
            <a
              href={`/api/org-admin/members.xlsx?${new URLSearchParams({ status, q: debouncedSearch, access, source, docs, order }).toString()}`}
              className="btn-ghost !hidden !px-4 !py-2 text-xs font-bold uppercase tracking-widest md:!inline-flex items-center gap-2"
            >
              <svg
                className="h-4 w-4"
                viewBox="0 0 24 24"
                fill="none"
                stroke="currentColor"
                strokeWidth={2}
                strokeLinecap="round"
                strokeLinejoin="round"
              >
                <path d="M3 16.5v2.25A2.25 2.25 0 0 0 5.25 21h13.5A2.25 2.25 0 0 0 21 18.75V16.5M16.5 12 12 16.5m0 0L7.5 12m4.5 4.5V3" />
              </svg>
              Esporta soci filtrati
            </a>
          </div>
        ) : null}
      </header>

      <div className="flex flex-wrap items-start gap-x-3 gap-y-1 mb-2"><button type="button" className="btn-secondary" onClick={() => setReviewOpen(true)}>Revisiona documenti{missingDocumentsCount > 0 ? ` (${missingDocumentsCount})` : ""}</button>
      {admin && <CampaignSegmentActions source="soci" query={new URLSearchParams({ q: debouncedSearch, status, access, source, docs, order }).toString()} loadPage={async offset => { const result = await fetchOrgAdminMembers({ q: debouncedSearch, status, access, source, docs, order, offset, limit: 100 }); return { ids: result.items.map(item => item.id), total: result.total }; }} />}</div>
      {reviewOpen && <DocumentReviewQueue onClose={() => { setReviewOpen(false); setSearchParams(params => { const next = new URLSearchParams(params); next.delete("review"); return next; }, { replace: true }); }} onChanged={() => { void loadMembers(); void loadMetrics(); }} />}
      {successMessage && (
        <div className="rounded-xl border border-emerald-200/50 bg-emerald-50/50 p-4 md:p-5 flex items-center justify-between gap-4 animate-in slide-in-from-top-2 duration-300">
          <div className="flex items-center gap-3">
            <div className="h-8 w-8 rounded-full bg-emerald-100 text-emerald-600 flex items-center justify-center">
              <svg className="h-5 w-5" fill="none" viewBox="0 0 24 24" stroke="currentColor" strokeWidth={2.5}>
                <path strokeLinecap="round" strokeLinejoin="round" d="M4.5 12.75l6 6 9-13.5" />
              </svg>
            </div>
            <p className="text-sm font-bold text-emerald-900">{successMessage}</p>
          </div>
          {createdMemberId && (
            <button
              type="button"
              className="text-xs font-bold uppercase tracking-widest text-emerald-700 hover:text-emerald-900 transition-colors"
              onClick={() => navigate(`/org-admin/soci/${createdMemberId}`)}
            >
              Vedi profilo
            </button>
          )}
        </div>
      )}

      <div className="org-admin-desktop-kpi-grid org-admin-members-kpis grid gap-3 md:grid-cols-2 xl:grid-cols-4" role="group" aria-label="Scorciatoie elenco soci">
        {([
          { label: "Soci attivi", value: activeMembersCount, hint: "Soci con tessera attiva", tone: "success", status: "active", docs: "" },
          { label: "Da approvare", value: pendingRequestsCount, hint: "Richieste di iscrizione", tone: "warning", status: "pending", docs: "" },
          { label: "Documenti da verificare", value: missingDocumentsCount, hint: "Soci con documenti in attesa", tone: missingDocumentsCount ? "danger" : "muted", status: "review", docs: "pending" },
          { label: "Rinnovi in scadenza", value: expiringSoonCount, hint: "Nei prossimi 30 giorni", tone: "info", status: "expiring", docs: "" },
        ] as const).map(kpi => <button key={kpi.label} type="button" className="org-admin-members-kpi-action" disabled={!metrics}
          aria-label={`${kpi.label}: ${kpi.value} soci`} aria-pressed={globalKpiFilter && status === kpi.status && docs === kpi.docs}
          onClick={() => applyKpiFilter(kpi.status, kpi.docs)}>
          <KpiCard label={kpi.label} value={kpi.value} hint={kpi.hint} tone={kpi.tone} />
        </button>)}
      </div>

      <SectionPanel className="org-admin-mobile-filter-panel org-admin-members-toolbar p-4">
        <div className="org-admin-members-query">
          <div className="org-admin-members-query__search flex items-center gap-2 flex-1 min-w-0">
            <DebouncedSearchInput
              resetKey={searchResetKey}
              initialValue={debouncedSearch}
              describedBy="member-search-hint"
              onDebouncedChange={(value) => {
                setDebouncedSearch(value);
                setPage(1);
              }}
            />
            <p id="member-search-hint" className="sr-only">
              La ricerca trova anche nomi ed email con piccoli errori di scrittura. Le corrispondenze simili sono indicate nei risultati.
            </p>
            <button
              type="button"
              onClick={() => setShowFiltersSheet(true)}
              className={`org-admin-members-filter-trigger ${activeSheetFiltersCount > 0 ? "is-active" : ""}`}
              aria-label={activeSheetFiltersCount > 0 ? `Filtri (${activeSheetFiltersCount} attivi)` : "Filtri"}
              aria-expanded={showFiltersSheet}
            >
              <svg className="h-4 w-4 shrink-0" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth={2} aria-hidden="true">
                <path strokeLinecap="round" strokeLinejoin="round" d="M10.5 6h9.75M10.5 6a1.5 1.5 0 1 1-3 0m3 0a1.5 1.5 0 1 0-3 0M3.75 6H7.5m3 12h9.75m-9.75 0a1.5 1.5 0 0 1-3 0m3 0a1.5 1.5 0 0 0-3 0m-3.75 0H7.5m9-6h3.75m-3.75 0a1.5 1.5 0 0 1-3 0m3 0a1.5 1.5 0 0 0-3 0m-9.75 0h9.75" />
              </svg>
              <span>Filtri</span>
              {activeSheetFiltersCount > 0 && (
                <span className="org-admin-members-filter-trigger__badge" aria-hidden="true">
                  · {activeSheetFiltersCount}
                </span>
              )}
            </button>
            <button type="button" className="org-admin-members-current-status hidden md:inline-flex" onClick={() => setShowFiltersSheet(true)} aria-label={`Stato soci: ${STATUS_OPTIONS.find(option => option.value === status)?.chipLabel ?? status}`}>
              {STATUS_OPTIONS.find(option => option.value === status)?.chipLabel ?? status}
            </button>
          </div>

          {activeFilterPills.length > 0 && (
            <div className="org-admin-members-active-pills flex flex-wrap items-center gap-1.5" aria-label="Filtri avanzati attivi">
              {activeFilterPills.map((pill) => (
                <button
                  key={pill.key}
                  type="button"
                  onClick={pill.onRemove}
                  className="org-admin-members-active-pill"
                  aria-label={`Rimuovi filtro ${pill.label}`}
                >
                  <span>{pill.label}</span>
                  <span aria-hidden="true" className="text-xs leading-none">×</span>
                </button>
              ))}
            </div>
          )}

          <div
            className="org-admin-members-quick-chips flex items-center gap-1 overflow-x-auto scrollbar-none md:hidden"
            role="group"
            aria-label="Filtri rapidi stato soci"
          >
            <button
              type="button"
              onClick={() => {
                setStatus("active");
                setDocs("");
                setPage(1);
              }}
              aria-pressed={status === "active" && !docs}
              className={`org-admin-members-quick-chip ${status === "active" && !docs ? "is-active" : ""}`}
            >
              {status === "active" && !docs && <span className="org-admin-members-quick-chip__dot" aria-hidden="true" />}
              <span>Attivi</span>
              <span className="org-admin-members-quick-chip__sep" aria-hidden="true">·</span>
              <strong>{activeMembersCount}</strong>
            </button>
            {(toVerifyCount > 0 || status === "review") && (
              <button
                type="button"
                onClick={() => {
                  setStatus(status === "review" ? "active" : "review");
                  setDocs("");
                  setPage(1);
                }}
                aria-pressed={status === "review"}
                className={`org-admin-members-quick-chip ${
                  status === "review" ? "is-active is-warning" : "has-attention"
                }`}
              >
                {status === "review" && (
                  <span className="org-admin-members-quick-chip__dot" aria-hidden="true" />
                )}
                <span>Da verificare</span>
                <span className="org-admin-members-quick-chip__sep" aria-hidden="true">·</span>
                <strong>{toVerifyCount}</strong>
              </button>
            )}
            {(expiringSoonCount > 0 || status === "expiring") && (
              <button
                type="button"
                onClick={() => {
                  if (status === "expiring") {
                    setStatus("active");
                  } else {
                    setStatus("expiring");
                    setDocs("");
                  }
                  setPage(1);
                }}
                aria-pressed={status === "expiring"}
                className={`org-admin-members-quick-chip ${
                  status === "expiring" ? "is-active" : "has-attention"
                }`}
              >
                {status === "expiring" && <span className="org-admin-members-quick-chip__dot" aria-hidden="true" />}
                <span>In scadenza</span>
                <span className="org-admin-members-quick-chip__sep" aria-hidden="true">·</span>
                <strong>{expiringSoonCount}</strong>
              </button>
            )}
            <button
              type="button"
              onClick={() => {
                setStatus("all");
                setDocs("");
                setPage(1);
              }}
              aria-pressed={status === "all" && !docs}
              className={`org-admin-members-quick-chip ${status === "all" && !docs ? "is-active" : ""}`}
            >
              {status === "all" && !docs && <span className="org-admin-members-quick-chip__dot" aria-hidden="true" />}
              <span>Tutti</span>
            </button>
          </div>


        </div>
        <div className={`org-admin-members-results ${bulkSelection.count > 0 || mobileSelectionMode ? "has-selection" : ""}`}>
          <p className="org-admin-members-results__count hidden md:block" role="status">{total === 0 ? "Nessun risultato" : `${startIndex}-${endIndex} di ${total} soci`}</p>
          {hasFilters && <button type="button" className="org-admin-members-clear hidden md:inline-flex" onClick={resetFilters}>Azzera filtri</button>}
          {!adminLoading && admin && <div className={mobileSelectionMode || bulkSelection.count > 0 ? "org-admin-members-bulk" : "org-admin-members-bulk hidden md:contents"}>
          <MemberBulkActions
            contextual={!mobileSelectionMode}
            selection={bulkSelection.selection}
            count={bulkSelection.count}
            total={total}
            pageCount={members.length}
            allPageChecked={bulkSelection.allVisibleChecked}
            disabled={isLoading || error}
            storageKey={`assonam-member-bulk:${admin.org_id}:${admin.id}`}
            onTogglePage={bulkSelection.togglePage}
            onSelectAll={bulkSelection.selectAllFiltered}
            onClear={() => {
              bulkSelection.clear();
              setMobileSelectionMode(false);
            }}
            onCompleted={() => { void loadMembers(); }}
            actions={["export", "send_access"]}
          />
          </div>}
        </div>
      </SectionPanel>

      <div className={`org-admin-members-master-detail ${selectedMember && wideProfile ? "has-profile" : ""}`}>
        <MembersTable
          error={error}
          isLoading={isLoading}
          members={members}
          totalPages={totalPages}
          page={page}
          statusFilter={status}
          selectedMemberId={selectedMember?.id ?? null}
          onPageChange={setPage}
          onSelectMember={setSelectedMemberId}
          onOpenMember={handleOpenMember}
          checkedMemberIds={bulkSelection.checkedIds}
          onToggleMember={bulkSelection.toggle}
          onTogglePage={bulkSelection.togglePage}
          mobileSelectionMode={mobileSelectionMode}
        />
        {selectedMember && wideProfile && <DetailPanel title="Profilo rapido" className="org-admin-members-quick-profile"
          action={<button ref={profileCloseRef} type="button" className="org-admin-members-profile-close" aria-label="Chiudi profilo rapido" onClick={closeQuickProfile}><svg viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="1.8" aria-hidden="true"><path d="m6 6 12 12M18 6 6 18" /></svg></button>}>
          <MemberQuickProfile member={selectedMember} onOpenMember={handleOpenMember} />
        </DetailPanel>}
      </div>
      <ModalShell open={Boolean(selectedMember && !wideProfile)} title="Profilo rapido" onClose={closeQuickProfile}
        zIndexClassName="z-[90] org-admin-members-profile-overlay" sizeClassName="org-admin-members-profile-drawer" contentClassName="p-5">
        {selectedMember && <MemberQuickProfile member={selectedMember} onOpenMember={handleOpenMember} />}
      </ModalShell>

      <ModalShell open={showActionsSheet} title="Azioni secondarie soci" onClose={closeActionsSheet}
        placement="bottom" sizeClassName="max-w-lg org-admin-members-sheet__panel" contentClassName="p-0">
            <div className="org-admin-members-sheet__actions">
              <button
                type="button"
                className="org-admin-members-sheet__action-item"
                onClick={() => {
                  setShowActionsSheet(false);
                  setSuccessMessage("");
                  setCreatedMemberId(null);
                  setShowImportModal(true);
                }}
              >
                <svg className="h-5 w-5 shrink-0" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth={1.8}>
                  <path strokeLinecap="round" strokeLinejoin="round" d="M3 16.5v2.25A2.25 2.25 0 0 0 5.25 21h13.5A2.25 2.25 0 0 0 21 18.75V16.5m-13.5-9L12 3m0 0 4.5 4.5M12 3v13.5" />
                </svg>
                <span>Importa CSV</span>
              </button>
              <a
                href={`/api/org-admin/members.xlsx?${new URLSearchParams({ status, q: debouncedSearch, access, source, docs, order }).toString()}`}
                className="org-admin-members-sheet__action-item"
                onClick={() => setShowActionsSheet(false)}
              >
                <svg className="h-5 w-5 shrink-0" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth={1.8}>
                  <path strokeLinecap="round" strokeLinejoin="round" d="M3 16.5v2.25A2.25 2.25 0 0 0 5.25 21h13.5A2.25 2.25 0 0 0 21 18.75V16.5M16.5 12 12 16.5m0 0L7.5 12m4.5 4.5V3" />
                </svg>
                <span>Esporta soci filtrati</span>
              </a>
              <button
                type="button"
                className="org-admin-members-sheet__action-item"
                onClick={() => {
                  setShowActionsSheet(false);
                  if (mobileSelectionMode || bulkSelection.count > 0) { bulkSelection.clear(); setMobileSelectionMode(false); }
                  else setMobileSelectionMode(true);
                }}
              >
                <svg className="h-5 w-5 shrink-0" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth={1.8}>
                  <path strokeLinecap="round" strokeLinejoin="round" d="M9 12.75 11.25 15 15 9.75M21 12a9 9 0 1 1-18 0 9 9 0 0 1 18 0Z" />
                </svg>
                <span>{mobileSelectionMode || bulkSelection.count > 0 ? "Termina selezione multipla" : "Selezione multipla soci"}</span>
              </button>
            </div>
      </ModalShell>

      <ModalShell open={showFiltersSheet} title="Filtri e ordinamento" onClose={closeFiltersSheet}
        sizeClassName="max-w-lg md:max-w-2xl org-admin-members-sheet__panel" contentClassName="p-0">
            <div className="org-admin-members-sheet__body">
              <div className="org-admin-members-filter-group">
                <p className="org-admin-members-filter-group__label">Stato socio</p>
                <div className="org-admin-members-filter-group__chips">
                  {STATUS_OPTIONS.map((opt) => (
                    <button
                      key={opt.value}
                      type="button"
                      onClick={() => onFilterChange(setStatus, opt.value)}
                      aria-pressed={status === opt.value}
                      className={`org-admin-members-segment-chip ${status === opt.value ? "is-active" : ""}`}
                    >
                      {opt.chipLabel}
                    </button>
                  ))}
                </div>
              </div>

              <div className="org-admin-members-filter-group">
                <p className="org-admin-members-filter-group__label">Documenti</p>
                <div className="org-admin-members-filter-group__chips">
                  {DOCS_OPTIONS.map((opt) => (
                    <button
                      key={opt.value || "all"}
                      type="button"
                      onClick={() => onFilterChange(setDocs, opt.value)}
                      aria-pressed={docs === opt.value}
                      className={`org-admin-members-segment-chip ${docs === opt.value ? "is-active" : ""}`}
                    >
                      {opt.chipLabel}
                    </button>
                  ))}
                </div>
              </div>

              <div className="org-admin-members-filter-group">
                <p className="org-admin-members-filter-group__label">Accesso area socio</p>
                <div className="org-admin-members-filter-group__chips">
                  {ACCESS_OPTIONS.map((opt) => (
                    <button
                      key={opt.value || "all"}
                      type="button"
                      onClick={() => onFilterChange(setAccess, opt.value)}
                      aria-pressed={access === opt.value}
                      className={`org-admin-members-segment-chip ${access === opt.value ? "is-active" : ""}`}
                    >
                      {opt.chipLabel}
                    </button>
                  ))}
                </div>
              </div>

              <div className="org-admin-members-filter-group">
                <p className="org-admin-members-filter-group__label">Origine iscrizione</p>
                <div className="org-admin-members-filter-group__chips">
                  {SOURCE_OPTIONS.map((opt) => (
                    <button
                      key={opt.value || "all"}
                      type="button"
                      onClick={() => onFilterChange(setSource, opt.value)}
                      aria-pressed={source === opt.value}
                      className={`org-admin-members-segment-chip ${source === opt.value ? "is-active" : ""}`}
                    >
                      {opt.chipLabel}
                    </button>
                  ))}
                </div>
              </div>

              <div className="org-admin-members-filter-group">
                <p className="org-admin-members-filter-group__label">Ordina per</p>
                <div className="org-admin-members-filter-group__chips">
                  {MOBILE_ORDER_OPTIONS.map((opt) => (
                    <button
                      key={opt.value}
                      type="button"
                      onClick={() => onFilterChange(setOrder, opt.value)}
                      aria-pressed={order === opt.value}
                      className={`org-admin-members-segment-chip ${order === opt.value ? "is-active" : ""}`}
                    >
                      {opt.chipLabel}
                    </button>
                  ))}
                </div>
              </div>
            </div>
            <div className="org-admin-members-sheet__footer">
              <button
                type="button"
                onClick={resetFilters}
                disabled={!hasFilters}
                className="btn-secondary org-admin-members-sheet__reset disabled:opacity-40"
              >
                Reset
              </button>
              <button
                type="button"
                onClick={() => setShowFiltersSheet(false)}
                className="btn-primary org-admin-members-sheet__apply"
                disabled={isLoading}
              >
                {isLoading ? "Caricamento…" : `Mostra ${total} ${total === 1 ? "socio" : "soci"}`}
              </button>
            </div>
      </ModalShell>

      <CreateMemberModal
        open={showModal}
        onClose={() => setShowModal(false)}
        onCreated={handleCreated}
        membershipSettings={membershipSettings}
      />
      <MemberImportModal
        open={showImportModal}
        onClose={() => setShowImportModal(false)}
        onCompleted={async (count) => {
          setSuccessMessage(`${count} soci importati con successo.`);
          setCreatedMemberId(null);
          await Promise.all([loadMembers(), loadMetrics()]);
        }}
      />
    </div>
  );
};

function MemberQuickProfile({ member, onOpenMember }: { member: OrgAdminMember; onOpenMember: (memberId: number) => void }) {
  const lifecycle = resolveStatusMeta(memberLifecycleStatusMeta, member.status, "Stato non disponibile");
  const workflow = resolveStatusMeta(memberWorkflowStatusMeta, member.workflow_status, "Stato non disponibile");
  const isDeleted = Boolean(member.deleted_at) || member.status?.toUpperCase() === "DELETED";
  const isExpired = member.status?.toUpperCase() === "EXPIRED";
  const statusLabel = isDeleted ? "Eliminato" : isExpired ? "Scaduto" : member.workflow_status && member.workflow_status !== "active" ? workflow.label : lifecycle.label;
  const cardNumber = displayCardNumber(member);
  const sourceLabel = ({ assonam_form: "Iscrizione online", online: "Iscrizione online", admin: "Inserito dall’amministratore", manual: "Inserimento manuale", pienissimo: "Integrazione Pienissimo" } as Record<string, string>)[member.signup_source ?? ""] ?? (member.is_manual ? "Inserimento manuale" : "Iscrizione online");
  return <div className="org-admin-members-profile-content">
    <div className="org-admin-members-profile-identity">
      <span className="org-admin-members-profile-avatar" aria-hidden="true">{memberInitials(member.name)}</span>
      <div className="min-w-0"><h3>{member.name}</h3><StatusChip tone={workflowTone(member)}>{statusLabel}</StatusChip>
        {member.search_match === "similar" && <StatusChip tone="warning">Corrispondenza simile</StatusChip>}
      </div>
    </div>
    {!isDeleted && <MemberAttendanceSummary key={member.id} memberId={member.id} heading="h3" />}
    <dl className="org-admin-members-profile-data">
      <div><dt>Email</dt><dd>{member.email || "Non disponibile"}</dd></div>
      <div><dt>Iscrizione</dt><dd>{formatMemberDate(member.joined_at)}</dd></div>
      <div><dt>Password</dt><dd>{member.has_access ? "Impostata" : "Da impostare"}</dd></div>
    </dl>
    <section className="org-admin-members-profile-card" aria-label="Tessera del socio">
      <span>Tessera</span><strong>{cardNumber == null ? "Da assegnare" : `#${cardNumber}${member.card_year ? ` / ${member.card_year}` : ""}`}</strong>
      <p>{member.membership_type_label || "Tipo non indicato"}</p>
      <p>{cardNumber == null ? "" : member.is_active ? "Attiva" : lifecycle.label}{member.valid_until ? ` · Scadenza ${formatMemberDate(member.valid_until)}` : ""}</p>
    </section>
    <dl className="org-admin-members-profile-data">
      <div><dt>Documenti caricati</dt><dd>{member.docs_count ?? 0}</dd></div>
      <div><dt>Pagamento quota</dt><dd>{member.is_paid ? "Registrato" : "Non registrato"}</dd></div>
      <div><dt>Origine</dt><dd>{sourceLabel}</dd></div>
    </dl>
    <div className="org-admin-members-profile-actions">
      <button type="button" className="btn-primary" onClick={() => onOpenMember(member.id)}>Vedi profilo completo</button>
      {!isDeleted && <a className="btn-secondary" href={`/api/org-admin/members.xlsx?member_id=${member.id}`}>Esporta scheda socio</a>}
    </div>
  </div>;
}

export default OrgAdminMembers;
