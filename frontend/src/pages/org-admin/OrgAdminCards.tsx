import { useApiCache } from "../../hooks/useApiCache";
import { readCachedApi } from "../../lib/swrCache";
import { DEDICATED_ASSOCIATION, isStandard2027CardDesign } from "../../lib/cardIdentity";
import { lazy, Suspense, type FormEvent, type KeyboardEvent, useCallback, useEffect, useRef, useState } from "react";
import { useNavigate } from "react-router-dom";
import {
  AuthError, fetchCardStock, fetchOrgAdminCardReplenishments,
  fetchOrgAdminMembershipSettings,
  patchOrgAdminMembershipSettings, uploadOrgAdminCardAssets,
  type CardReplenishmentCapability, type CardReplenishmentRequest, type CardStock,
  type OrgAdminCardStyle, type OrgAdminMembershipSettings,
} from "../../lib/api";
import Skeleton from "../../components/ui/Skeleton";
import { useToast } from "../../components/ui/ToastProvider";
import { hasAnnualEditionStarted } from "../../themes/annualEdition";
import { usePublicAnnualEdition } from "../../themes/usePublicAnnualEdition";
import { useOrgAdmin } from "./OrgAdminLayout";
import { MembershipTrend } from "./components/OrgAdminAnalytics";
import CardMembershipRules from "./components/cards/CardMembershipRules";
import CardReplenishmentSheet from "./components/cards/CardReplenishmentSheet";
import "./OrgAdminCards.css";

const CardDesignEditor = lazy(() => import("./components/cards/CardDesignEditor"));
const CardOrdersPanel = lazy(() => import("./components/cards/CardOrdersPanel"));
const AnnualCardDesignLab = /* @__PURE__ */ lazy(() => import("./components/cards/annual/AnnualCardDesignLab"));
type CardsTab = "stock" | "history" | "design";
const tabs: Array<{id: CardsTab; label: string; short: string}> = [
  {id: "stock", label: "Stato e magazzino", short: "Magazzino"},
  {id: "history", label: "Movimenti e ordini", short: "Ordini"},
  {id: "design", label: "Configurazione e design", short: "Design"},
];
const formatMoney = (value: number, currency = "EUR") => {
  try { return new Intl.NumberFormat("it-IT", { style: "currency", currency }).format(value); }
  catch { return `${value.toLocaleString("it-IT", {minimumFractionDigits: 2, maximumFractionDigits: 2})} ${currency}`; }
};
const yearInRome = () => Number(new Intl.DateTimeFormat("en", { timeZone: "Europe/Rome", year: "numeric" }).format(new Date()));

const defaultCardStyle: OrgAdminCardStyle = {
  primary_color: "#5A001F",
  secondary_color: "#2A0010",
  accent_color: "#D4B45C",
  text_color: "#FFFFFF",
  muted_text_color: "#F5D66D",
  font_family: "classic",
  surface_pattern: "geometric",
  logo_mode: "watermark",
  logo_position: "top-right",
  logo_opacity: 0.18,
  logo_blend: "normal",
  remove_logo_background: false,
  back_title: "Verifica tessera",
  back_body: "",
  back_show_member: true,
};

function normalizeCardStyle(style?: Partial<OrgAdminCardStyle> | null): OrgAdminCardStyle {
  return { ...defaultCardStyle, ...(style || {}) };
}

function cardStylesMatch(draft: OrgAdminCardStyle, saved: OrgAdminCardStyle) {
  return (Object.keys(draft) as Array<keyof OrgAdminCardStyle>).every((key) => {
    const newValue = draft[key];
    const savedValue = saved[key];
    if (key.endsWith("_color") && typeof newValue === "string" && typeof savedValue === "string") {
      return newValue.toLowerCase() === savedValue.toLowerCase();
    }
    return newValue === savedValue;
  });
}


export default function OrgAdminCards() {
  const { admin, loading: adminLoading } = useOrgAdmin();
  const navigate = useNavigate();
  const { showToast } = useToast();
  const currentYear = yearInRome();
  const [activeTab, setActiveTab] = useState<CardsTab>("stock");
  const [visited, setVisited] = useState<Set<CardsTab>>(() => new Set(["stock"]));
  const tabRefs = useRef<Array<HTMLButtonElement | null>>([]);
  const cachedStock = useApiCache<CardStock>("org-admin:card-stock");
  const [stock, setStock] = useState<CardStock | null>(() => cachedStock ?? null);
  const [overviewLoading, setOverviewLoading] = useState(!cachedStock);
  useEffect(() => { if (cachedStock) setStock(cachedStock); }, [cachedStock]);
  const [overviewError, setOverviewError] = useState("");
  const overviewSequence = useRef(0);
  const [capability, setCapability] = useState<CardReplenishmentCapability | null>(null);
  const [capabilityLoading, setCapabilityLoading] = useState(true);
  const [capabilityError, setCapabilityError] = useState("");
  const [sheetOpen, setSheetOpen] = useState(false);
  const [lastRequest, setLastRequest] = useState<CardReplenishmentRequest | null>(null);
  const [focusRequest, setFocusRequest] = useState<CardReplenishmentRequest | undefined>();
  const [ordersRevision, setOrdersRevision] = useState(0);
  const [requestMessage, setRequestMessage] = useState("");
  const [settings, setSettings] = useState<OrgAdminMembershipSettings | null>(null);
  const [settingsLoading, setSettingsLoading] = useState(false);
  const [settingsLoadError, setSettingsLoadError] = useState("");
  const settingsLock = useRef(false);
  const [styleDraft, setStyleDraft] = useState<OrgAdminCardStyle>(defaultCardStyle);
  const [logoFile, setLogoFile] = useState<File | null>(null);
  const [logoPreview, setLogoPreview] = useState<string | null>(null);
  const [rulesSaving, setRulesSaving] = useState(false);
  const [designSaving, setDesignSaving] = useState(false);
  const [showAnnualPreviews, setShowAnnualPreviews] = useState(false);
  const rulesLock = useRef(false);
  const designLock = useRef(false);
  const [rulesError, setRulesError] = useState("");
  const [designError, setDesignError] = useState("");
  const annualEditionStarted = hasAnnualEditionStarted();
  const publicAnnualEdition = usePublicAnnualEdition();
  const annualPreviewsAvailable = publicAnnualEdition
    || (import.meta.env.DEV && import.meta.env.VITE_ANNUAL_CARD_DESIGN_PREVIEW === "true");
  const standard2027Preview = annualEditionStarted && settings != null && isStandard2027CardDesign(settings.standard_card_design_variant)
    && !logoFile
    && cardStylesMatch(styleDraft, normalizeCardStyle(settings.card_style));

  const selectTab = useCallback((tab: CardsTab) => {
    setActiveTab(tab);
    setVisited(previous => previous.has(tab) ? previous : new Set([...previous, tab]));
  }, []);

  const loadOverview = useCallback(async () => {
    const sequence = ++overviewSequence.current;
    setOverviewLoading(!readCachedApi("org-admin:card-stock"));
    setOverviewError("");
    try {
      const currentStock = await fetchCardStock();
      if (sequence === overviewSequence.current) setStock(currentStock);
    } catch (reason) {
      if (sequence !== overviewSequence.current) return;
      if (reason instanceof AuthError) navigate("/org-admin/login", { replace: true });
      else setOverviewError("Magazzino non disponibile.");
    } finally {
      if (sequence === overviewSequence.current) setOverviewLoading(false);
    }
  }, [navigate]);

  const loadCapability = useCallback(async () => {
    setCapabilityLoading(true); setCapabilityError("");
    try { setCapability((await fetchOrgAdminCardReplenishments({limit: 1, offset: 0})).capability); }
    catch (reason) {
      if (reason instanceof AuthError) navigate("/org-admin/login", {replace: true});
      else setCapabilityError("Rifornimento non disponibile. Riprova.");
    } finally { setCapabilityLoading(false); }
  }, [navigate]);

  useEffect(() => {
    if (adminLoading || !admin) return;
    void loadOverview(); void loadCapability();
    return () => { overviewSequence.current += 1; };
  }, [admin, adminLoading, loadOverview, loadCapability]);

  const loadSettings = useCallback(async () => {
    if (settingsLock.current) return;
    settingsLock.current = true; setSettingsLoading(true); setSettingsLoadError("");
    try {
      const data = await fetchOrgAdminMembershipSettings();
      setSettings(data); setStyleDraft(normalizeCardStyle(data.card_style));
    } catch (reason) {
      if (reason instanceof AuthError) navigate("/org-admin/login", {replace: true});
      else setSettingsLoadError("Impossibile caricare la configurazione delle tessere.");
    } finally { settingsLock.current = false; setSettingsLoading(false); }
  }, [navigate]);

  useEffect(() => { if (activeTab === "design" && !settings && !settingsLoadError) void loadSettings(); }, [activeTab, settings, settingsLoadError, loadSettings]);
  useEffect(() => {
    if (!logoFile) { setLogoPreview(settings?.card_logo_url || null); return; }
    const preview = URL.createObjectURL(logoFile);
    setLogoPreview(preview);
    return () => URL.revokeObjectURL(preview);
  }, [logoFile, settings?.card_logo_url]);

  const handleRulesSubmit = async (event: FormEvent<HTMLFormElement>) => {
    event.preventDefault();
    if (rulesLock.current || designLock.current || !settings) return;
    const form = event.currentTarget;
    const data = new FormData(form);
    rulesLock.current = true; setRulesSaving(true); setRulesError("");
    try {
      const response = await patchOrgAdminMembershipSettings({
        membership_fee_amount: Number(data.get("membership_fee_amount") || 0) || undefined,
        membership_fee_currency: String(data.get("membership_fee_currency") || "").trim().toUpperCase() || undefined,
        temporary_membership_fee_amount: settings.custom_membership_types_enabled ? Number(data.get("temporary_membership_fee_amount") || 0) || undefined : undefined,
        temporary_membership_duration_value: settings.custom_membership_types_enabled ? Number(data.get("temporary_membership_duration_value") || 0) || undefined : undefined,
        temporary_membership_duration_unit: settings.custom_membership_types_enabled ? String(data.get("temporary_membership_duration_unit") || "days") as "hours" | "days" : undefined,
        cash_only_signup_payment: settings.online_payment_required ? settings.cash_only_signup_payment : data.get("cash_only_signup_payment") === "on",
      });
      setSettings(response.settings);
      showToast({tone: "success", title: "Regole salvate", message: "Prezzi e regole di emissione aggiornati."});
      void loadOverview();
    } catch (reason) {
      if (reason instanceof AuthError) navigate("/org-admin/login", {replace: true});
      else setRulesError(reason instanceof Error ? reason.message : "Impossibile salvare le regole.");
    } finally {
      rulesLock.current = false; setRulesSaving(false);
      window.requestAnimationFrame(() => {
        if (document.activeElement === document.body && form.isConnected && !form.closest("[hidden]")) form.querySelector<HTMLButtonElement>('button[type="submit"]')?.focus();
      });
    }
  };

  const handleDesignSubmit = async (event: FormEvent<HTMLFormElement>) => {
    event.preventDefault();
    if (designLock.current || rulesLock.current || !settings || settings.card_style_locked || standard2027Preview) return;
    const form = event.currentTarget;
    designLock.current = true; setDesignSaving(true); setDesignError("");
    let logoUploaded = false;
    try {
      if (logoFile) {
        const uploaded = await uploadOrgAdminCardAssets({logo: logoFile, removeBackground: styleDraft.remove_logo_background});
        setSettings(uploaded.settings); setLogoFile(null); logoUploaded = true;
      }
      const response = await patchOrgAdminMembershipSettings({card_style: styleDraft});
      setSettings(response.settings); setStyleDraft(normalizeCardStyle(response.settings.card_style));
      showToast({tone: "success", title: "Design salvato", message: "La grafica della tessera è stata aggiornata."});
    } catch (reason) {
      if (reason instanceof AuthError) navigate("/org-admin/login", {replace: true});
      else setDesignError(`${logoUploaded ? "Logo caricato. " : ""}${reason instanceof Error ? reason.message : "Impossibile salvare il design. Riprova."}`);
    } finally {
      designLock.current = false; setDesignSaving(false);
      window.requestAnimationFrame(() => {
        if (document.activeElement === document.body && form.isConnected && !form.closest("[hidden]")) form.querySelector<HTMLButtonElement>('button[type="submit"]')?.focus();
      });
    }
  };

  function onReplenishmentCreated(item: CardReplenishmentRequest, created: boolean) {
    setLastRequest(item); setOrdersRevision(value => value + 1);
    const amount = formatMoney(item.amount_due_cents / 100, item.currency);
    setRequestMessage(created
      ? `Richiesta #${item.id}: ${item.requested_cards} tessere per il ${item.requested_year}, ${amount} ${item.billing_status === "paid" ? "pagati" : "da pagare"}.`
      : `Richiesta #${item.id} già registrata. Nessun nuovo lotto creato.`);
    showToast({tone: "success", title: "Rifornimento registrato", message: `Lotto disponibile per il ${item.requested_year}.`});
    void loadOverview(); void loadCapability();
    window.requestAnimationFrame(() => document.getElementById("cards-tab-stock")?.focus());
  }

  function onTabKey(event: KeyboardEvent, index: number) {
    let next = index;
    if (event.key === "ArrowRight") next = (index + 1) % tabs.length;
    else if (event.key === "ArrowLeft") next = (index + tabs.length - 1) % tabs.length;
    else if (event.key === "Home") next = 0;
    else if (event.key === "End") next = tabs.length - 1;
    else return;
    event.preventDefault(); selectTab(tabs[next].id); tabRefs.current[next]?.focus();
  }

  const total = stock?.total ?? 0;
  const remaining = stock?.remaining ?? 0;
  const usedPercent = total > 0 ? Math.min(100, Math.max(0, Math.round((total - remaining) / total * 100))) : 0;
  const closeSheet = useCallback(() => setSheetOpen(false), []);
  return <div className="container-shell org-admin-mobile-page cards-workspace" data-tour="admin-cards">
    <header className="cards-header"><h1>Tessere</h1><details className="cards-header-menu"><summary aria-label="Azioni tessere"><span aria-hidden="true">⋮</span></summary><div><a href="/api/org-admin/members.xlsx">Esporta soci in Excel</a></div></details></header>
    <div role="tablist" aria-label="Sezioni tessere" className="cards-tabs">
      {tabs.map((tab, index) => <button type="button" role="tab" key={tab.id} id={`cards-tab-${tab.id}`} aria-label={tab.label} aria-controls={`cards-panel-${tab.id}`} aria-selected={activeTab === tab.id} tabIndex={activeTab === tab.id ? 0 : -1} ref={node => { tabRefs.current[index] = node; }} onClick={() => selectTab(tab.id)} onKeyDown={event => onTabKey(event, index)}><span className="cards-tabs-full" aria-hidden="true">{tab.label}</span><span className="cards-tabs-short" aria-hidden="true">{tab.short}</span></button>)}
    </div>
    {requestMessage && <div className="cards-feedback" role="status"><p>{requestMessage}</p><button type="button" onClick={() => { setFocusRequest(lastRequest ? {...lastRequest} : undefined); selectTab("history"); }}>Vedi richiesta →</button></div>}
    <section role="tabpanel" id="cards-panel-stock" aria-labelledby="cards-tab-stock" hidden={activeTab !== "stock"} className="cards-tab-content" tabIndex={0}>
      <div className="org-analytics-grid">
        {admin && <MembershipTrend key={admin.org_id} />}
        <section className="cards-panel cards-stock cards-overview-stock" aria-labelledby="cards-stock-title">
          <div className="cards-stock-heading">
            <h2 id="cards-stock-title">Magazzino {currentYear}</h2>
            {stock && <span>{remaining < 25 ? "Da rifornire" : "Disponibile"}</span>}
          </div>
          {overviewError && <div role="alert" className="cards-load-error"><span>{overviewError}</span><button type="button" onClick={() => void loadOverview()}>Riprova dati</button></div>}
          {overviewLoading && !stock ? <div aria-label="Caricamento magazzino" role="status"><Skeleton className="h-6 w-24" /></div> : stock && (
            <>
              <p className="cards-stock-available"><strong>{remaining.toLocaleString("it-IT")}</strong> disponibili <span>su {total.toLocaleString("it-IT")} tessere</span></p>
              <div className="cards-stock-progress" role="progressbar" aria-label="Tessere utilizzate o riservate" aria-valuemin={0} aria-valuemax={100} aria-valuenow={usedPercent}><span style={{ width: `${usedPercent}%` }} /></div>
              <p className="cards-hint">{usedPercent}% utilizzate o riservate</p>
            </>
          )}
          <div className="cards-replenishment-action">
            <button type="button" className="btn-primary w-full justify-center" disabled={capabilityLoading || !capability?.can_auto_allocate} onClick={() => setSheetOpen(true)}>Richiedi rifornimento tessere</button>
            {capability?.blocked_reason && !capability.can_auto_allocate && <p className="cards-hint">{capability.blocked_reason}</p>}
            {capabilityError && <div className="cards-load-error" role="alert"><span>{capabilityError}</span><button type="button" onClick={() => void loadCapability()}>Riprova rifornimento</button></div>}
          </div>
        </section>
      </div>
    </section>
    <section role="tabpanel" id="cards-panel-history" aria-labelledby="cards-tab-history" hidden={activeTab !== "history"} className="cards-tab-content" tabIndex={0}>{visited.has("history") && <Suspense fallback={<p role="status">Caricamento ordini…</p>}><CardOrdersPanel currentYear={currentYear} revision={ordersRevision} focusRequest={focusRequest} /></Suspense>}</section>
    <section role="tabpanel" id="cards-panel-design" aria-labelledby="cards-tab-design" hidden={activeTab !== "design"} className="cards-tab-content" tabIndex={0}>{visited.has("design") && <>
      {settingsLoading && !settings && <p role="status">Caricamento configurazione…</p>}
      {settingsLoadError && <div role="alert" className="cards-load-error"><span>{settingsLoadError}</span><button type="button" onClick={() => void loadSettings()}>Riprova configurazione</button></div>}
      {settings && annualPreviewsAvailable && <div>
        <button type="button" className="btn-ghost" aria-expanded={showAnnualPreviews} aria-controls="annual-card-design-previews"
          onClick={() => setShowAnnualPreviews(value => !value)}>Anteprime sperimentali</button>
        <div id="annual-card-design-previews" hidden={!showAnnualPreviews} className="mt-3">
          {showAnnualPreviews && <Suspense fallback={<p role="status">Caricamento anteprime…</p>}>
            <AnnualCardDesignLab style={styleDraft} logoUrl={logoPreview} orgName={admin?.organization?.name} />
          </Suspense>}
        </div>
      </div>}
      {settings && <><Suspense fallback={<p role="status">Caricamento anteprima…</p>}><CardDesignEditor style={styleDraft} logoUrl={logoPreview} orgName={admin?.organization?.name} orgSlug={admin?.organization?.slug} locked={Boolean(settings.card_style_locked)} standard2027Preview={standard2027Preview} dedicated={settings.standard_card_design_variant === DEDICATED_ASSOCIATION} saving={designSaving || rulesSaving} error={designError} onChange={(key, value) => setStyleDraft(current => ({...current, [key]: value}))} onLogoFileChange={setLogoFile} onSubmit={handleDesignSubmit} /></Suspense><CardMembershipRules settings={settings} saving={rulesSaving || designSaving} error={rulesError} onSubmit={handleRulesSubmit} /></>}
    </>}</section>
    <CardReplenishmentSheet open={sheetOpen} capability={capability} loading={capabilityLoading} onClose={closeSheet} onCreated={onReplenishmentCreated} />
  </div>;
}
