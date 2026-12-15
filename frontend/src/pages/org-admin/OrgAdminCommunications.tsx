import { lazy, Suspense, useCallback, useEffect, useRef, useState } from "react";
import { useSearchParams } from "react-router-dom";
import { applySeo } from "../../lib/seo";
import { fetchOrgAdminCommunicationSettings, type OrgAdminCommunicationSettings } from "../../lib/api";
import Skeleton from "../../components/ui/Skeleton";

const loadCommunicationsOverview = () => import("./components/communications/CommunicationsOverview").then((module) => ({ default: module.CommunicationsOverview }));
const loadMessagesHub = () => import("./components/communications/MessagesComposerHub").then((module) => ({ default: module.MessagesHub }));
const loadPublicFormsHub = () => import("./components/communications/PublicFormsHub").then((module) => ({ default: module.PublicFormsHub }));
const loadEmailSendingSettings = () => import("./components/communications/EmailSendingSettings").then((module) => ({ default: module.EmailSendingSettings }));
const loadWhatsAppHub = () => import("./components/communications/WhatsAppHub").then((module) => ({ default: module.WhatsAppHub }));
const loadWhatsAppAutomationsHub = () => import("./components/communications/WhatsAppAutomationsHub").then((module) => ({ default: module.WhatsAppAutomationsHub }));

const CommunicationsOverview = lazy(loadCommunicationsOverview);
const MessagesHub = lazy(loadMessagesHub);
const PublicFormsHub = lazy(loadPublicFormsHub);
const EmailSendingSettings = lazy(loadEmailSendingSettings);
const WhatsAppHub = lazy(loadWhatsAppHub);
const WhatsAppAutomationsHub = lazy(loadWhatsAppAutomationsHub);
import { PageHeader, StatusChip } from "./components/OrgAdminPrimitives";

type WhatsAppView = "inbox" | "automazioni";

const COMMUNICATIONS_LOCKED_MESSAGE = "Modulo Comunicazioni non attivo. Contatta ASSONAM per abilitarlo.";

type TabKey = "panoramica" | "campagne" | "modelli" | "moduli" | "sondaggi" | "whatsapp" | "email";

const communicationsTabs: Array<{
  key: TabKey;
  label: string;
}> = [
  { key: "panoramica", label: "Panoramica" },
  { key: "campagne", label: "Campagne" },
  { key: "modelli", label: "Modelli" },
  { key: "moduli", label: "Form" },
  { key: "sondaggi", label: "Sondaggi" },
  { key: "whatsapp", label: "WhatsApp" },
  { key: "email", label: "Email" },
];

/** Tab mostrate nella barra di navigazione. Email e WhatsApp restano raggiungibili via URL e dalle righe "Canali" in Panoramica. */
const visibleCommunicationsTabs = communicationsTabs.slice(0, 5);

const tabLoaders: Record<TabKey, () => Promise<unknown>> = {
  panoramica: loadCommunicationsOverview,
  campagne: loadMessagesHub,
  modelli: loadMessagesHub,
  moduli: loadPublicFormsHub,
  sondaggi: loadPublicFormsHub,
  whatsapp: loadWhatsAppHub,
  email: loadEmailSendingSettings,
};

const preloadTab = (tab: TabKey) => {
  void tabLoaders[tab]().catch(() => undefined);
};

function normalizeTab(value: string | null | undefined): TabKey {
  const normalized = (value || "").trim().toLowerCase();
  if (normalized === "campagne") return "campagne";
  if (normalized === "modelli" || normalized === "messaggi") return "modelli";
  if (normalized === "moduli" || normalized === "form-pubblici" || normalized === "pagine-e-moduli") return "moduli";
  if (normalized === "sondaggi" || normalized === "survey" || normalized === "surveys") return "sondaggi";
  if (normalized === "invii" || normalized === "invii-statistiche" || normalized === "panoramica") return "panoramica";
  if (normalized === "impostazioni" || normalized === "invio-email" || normalized === "email") return "email";
  if (normalized === "whatsapp") return "whatsapp";
  return "panoramica";
}

function normalizeWhatsAppView(value: string | null | undefined, hasFormLink: boolean): WhatsAppView {
  const normalized = (value || "").trim().toLowerCase();
  if (normalized === "automazioni" || normalized === "automation" || normalized === "rules") return "automazioni";
  if (normalized === "inbox" || normalized === "chat" || normalized === "qr") return "inbox";
  if (hasFormLink) return "automazioni";
  return "inbox";
}

export default function OrgAdminCommunications() {
  const [searchParams, setSearchParams] = useSearchParams();
  const [activeTab, setActiveTab] = useState<TabKey>(normalizeTab(searchParams.get("tab")));
  const [loading, setLoading] = useState(true);
  const [settings, setSettings] = useState<OrgAdminCommunicationSettings | null>(null);
  const [settingsError, setSettingsError] = useState(false);
  const settingsRequest = useRef(0);
  const communicationsLocked = settings ? !settings.communications_enabled : false;
  const whatsappEnabled = Boolean(settings?.whatsapp_enabled ?? settings?.whatsapp_evolution_enabled);
  const activeWhatsAppView = normalizeWhatsAppView(
    searchParams.get("whatsappView"),
    Boolean(searchParams.get("formId")),
  );

  const loadSettings = useCallback(async () => {
    const requestId = ++settingsRequest.current;
    setLoading(true);
    setSettingsError(false);
    try {
      const next = await fetchOrgAdminCommunicationSettings();
      if (requestId !== settingsRequest.current) return;
      setSettings(next);
      setSettingsError(false);
    } catch {
      if (requestId !== settingsRequest.current) return;
      setSettingsError(true);
    } finally {
      if (requestId === settingsRequest.current) setLoading(false);
    }
  }, []);

  useEffect(() => {
    applySeo({
      title: "Comunicazioni Associazione",
      description: "Invia email ai soci, collega form pubblici e gestisci automazioni WhatsApp in modo guidato.",
      noindex: true,
    });
  }, []);

  useEffect(() => {
    void loadSettings();
    return () => { settingsRequest.current += 1; };
  }, [loadSettings]);

  useEffect(() => {
    if (loading) return;
    preloadTab(activeTab);
  }, [activeTab, loading]);

  const selectTab = (tab: TabKey) => {
    preloadTab(tab);
    setActiveTab(tab);
    const nextParams = new URLSearchParams(searchParams);
    nextParams.set("tab", tab);
    nextParams.delete("mode");
    nextParams.delete("intent");
    if (tab !== "whatsapp") {
      nextParams.delete("whatsappView");
    }
    setSearchParams(nextParams, { replace: true });
  };

  const selectWhatsAppView = (view: WhatsAppView) => {
    const nextParams = new URLSearchParams(searchParams);
    nextParams.set("tab", "whatsapp");
    nextParams.set("whatsappView", view);
    if (view === "inbox") {
      nextParams.delete("formId");
    }
    setSearchParams(nextParams, { replace: true });
    setActiveTab("whatsapp");
  };

  const createActionLabel =
    activeTab === "modelli" ? "+ Modello"
    : activeTab === "moduli" ? "+ Form"
    : activeTab === "sondaggi" ? "+ Sondaggio"
    : activeTab === "whatsapp" ? "+ Nuova regola"
    : "+ Campagna";

  const openContextualCreate = () => {
    if (communicationsLocked) return;
    const nextParams = new URLSearchParams(searchParams);
    if (activeTab === "modelli") {
      nextParams.set("tab", "modelli");
      nextParams.set("mode", "create-template");
      setSearchParams(nextParams, { replace: true });
      setActiveTab("modelli");
      return;
    }
    if (activeTab === "moduli" || activeTab === "sondaggi") {
      nextParams.set("tab", activeTab);
      nextParams.set("mode", "create");
      setSearchParams(nextParams, { replace: true });
      setActiveTab(activeTab);
      return;
    }
    if (activeTab === "whatsapp") {
      nextParams.set("tab", "whatsapp");
      nextParams.set("whatsappView", "automazioni");
      nextParams.set("mode", "create");
      setSearchParams(nextParams, { replace: true });
      setActiveTab("whatsapp");
      return;
    }
    nextParams.set("tab", "campagne");
    nextParams.set("mode", "create");
    setSearchParams(nextParams, { replace: true });
    setActiveTab("campagne");
  };

  useEffect(() => {
    const next = normalizeTab(searchParams.get("tab"));
    if (next !== activeTab) {
      setActiveTab(next);
    }
  }, [activeTab, searchParams]);

  if (loading) {
    return (
      <div className="container-shell py-8 space-y-5">
        <Skeleton className="h-10 w-64" />
        <Skeleton className="h-96 w-full rounded-xl" />
      </div>
    );
  }

  if (settingsError || !settings) {
    return (
      <div className="org-admin-communications-page container-shell py-8 pb-28 space-y-5">
        <PageHeader
          eyebrow="Comunicazioni"
          title="Comunicazioni"
          subtitle="Gestisci campagne, modelli, form pubblici e canali di comunicazione in un workspace operativo."
        />
        <section className="communications-workspace rounded-xl border border-neutral-200 bg-white p-6 shadow-sm">
          <div role="alert" className="rounded-lg border border-amber-200 bg-amber-50 px-5 py-4 text-sm text-amber-900">
            <p>Le impostazioni delle comunicazioni sono temporaneamente non disponibili.</p>
            <button type="button" className="btn-secondary mt-3" onClick={() => void loadSettings()}>
              Riprova
            </button>
          </div>
        </section>
      </div>
    );
  }

  const isChannelTab = activeTab === "email" || activeTab === "whatsapp";

  return (
    <div className="org-admin-communications-page container-shell py-8 pb-28 space-y-5">
      <PageHeader
        eyebrow="Comunicazioni"
        title="Comunicazioni"
        subtitle="Gestisci campagne, modelli, form pubblici e canali di comunicazione in un workspace operativo."
        actions={
          activeTab === "email" ? null : (
            <button
              type="button"
              className="btn-primary comm-create-action"
              disabled={communicationsLocked}
              onClick={openContextualCreate}
              aria-label={communicationsLocked ? `${createActionLabel} (modulo bloccato)` : createActionLabel}
              title={communicationsLocked ? COMMUNICATIONS_LOCKED_MESSAGE : undefined}
            >
              {createActionLabel}
            </button>
          )
        }
      />

      <section className="communications-workspace overflow-hidden rounded-xl border border-neutral-200 bg-white shadow-sm">
        {communicationsLocked && (
          <div className="mx-6 mt-6 rounded-lg border border-amber-200 bg-amber-50 px-5 py-4 text-sm text-amber-900 md:mx-8">
            <div className="flex flex-wrap items-center justify-between gap-3">
              <div>
                <p className="text-xs font-bold uppercase tracking-[0.2em] text-amber-700">Modulo non attivo</p>
                <p className="mt-1">{COMMUNICATIONS_LOCKED_MESSAGE}</p>
              </div>
            </div>
          </div>
        )}

        <div className="px-5 pt-5 md:px-6">
          <div className="flex flex-col gap-4 border-b border-neutral-200 pb-4 lg:flex-row lg:items-center lg:justify-between">
            <div className="min-w-0">
              <div className="flex flex-wrap gap-2 text-xs font-semibold">
                <StatusChip tone={communicationsLocked ? "warning" : "success"}>
                  {communicationsLocked ? "Modulo bloccato" : "Modulo attivo"}
                </StatusChip>
                <StatusChip tone={whatsappEnabled ? "success" : "muted"}>
                  WhatsApp {whatsappEnabled ? "attivo" : "non attivo"}
                </StatusChip>
                <StatusChip tone="info">Email configurabile</StatusChip>
              </div>
            </div>
            {isChannelTab ? (
              <button
                type="button"
                onClick={() => selectTab("panoramica")}
                className="inline-flex min-h-[2.75rem] items-center gap-1 self-start rounded-md px-3 py-2 text-sm font-semibold text-slate-600 transition hover:bg-white hover:text-slate-950"
                aria-label="Torna a Panoramica comunicazioni"
              >
                <span aria-hidden="true">‹</span> Comunicazioni
              </button>
            ) : null}
            <nav aria-label="Sezioni comunicazioni" className="overflow-x-auto scrollbar-none pb-1">
              <div className="inline-flex min-w-max rounded-lg border border-neutral-200 bg-neutral-50 p-1 scrollbar-none" role="tablist" aria-label="Sezioni comunicazioni">
                {visibleCommunicationsTabs.map((tab, tabIndex) => (
                  <button
                    key={tab.key}
                    type="button"
                    role="tab"
                    aria-selected={activeTab === tab.key}
                    aria-current={activeTab === tab.key ? "page" : undefined}
                    tabIndex={activeTab === tab.key || (isChannelTab && tabIndex === 0) ? 0 : -1}
                    onMouseEnter={() => preloadTab(tab.key)}
                    onFocus={() => preloadTab(tab.key)}
                    onTouchStart={() => preloadTab(tab.key)}
                    onKeyDown={(event) => {
                      if (event.key !== "ArrowRight" && event.key !== "ArrowLeft") return;
                      event.preventDefault();
                      const next =
                        event.key === "ArrowRight"
                          ? visibleCommunicationsTabs[(tabIndex + 1) % visibleCommunicationsTabs.length]
                          : visibleCommunicationsTabs[(tabIndex - 1 + visibleCommunicationsTabs.length) % visibleCommunicationsTabs.length];
                      selectTab(next.key);
                      requestAnimationFrame(() => {
                        document.querySelector<HTMLButtonElement>(`[data-comm-tab="${next.key}"]`)?.focus();
                      });
                    }}
                    data-comm-tab={tab.key}
                    className={`rounded-md px-3 py-2 text-sm font-semibold transition ${
                      activeTab === tab.key
                        ? "bg-brand text-white shadow-sm"
                        : "text-slate-600 hover:bg-white hover:text-slate-950"
                    }`}
                    onClick={() => selectTab(tab.key)}
                  >
                    {tab.label}
                  </button>
                ))}
              </div>
            </nav>
          </div>
        </div>

        <div className="px-5 py-6 md:px-6">
          <Suspense fallback={<Skeleton className="h-96 w-full rounded-xl" />} >
          {activeTab === "panoramica" && (
            <CommunicationsOverview
              settings={settings}
              communicationsLocked={communicationsLocked}
              whatsappEnabled={whatsappEnabled}
              onQuickAction={(intent) => {
                const nextParams = new URLSearchParams(searchParams);
                nextParams.set("tab", "campagne");
                nextParams.set("mode", "create");
                nextParams.set("intent", intent);
                setSearchParams(nextParams, { replace: true });
                setActiveTab("campagne");
              }}
              onTabChange={(tab) => {
                if (tab === "invii") {
                  selectTab("panoramica");
                  return;
                }
                if (tab === "impostazioni") {
                  selectTab("email");
                  return;
                }
                selectTab(tab);
              }}
            />
          )}
          {activeTab === "campagne" && (
            <MessagesHub communicationsLocked={communicationsLocked} forcedSubtab="campaigns" hideSubtabNav />
          )}
          {activeTab === "modelli" && (
            <MessagesHub communicationsLocked={communicationsLocked} forcedSubtab="templates" hideSubtabNav />
          )}
          {activeTab === "whatsapp" && (
            whatsappEnabled ? (
              <div className="space-y-6">
                <div className="inline-flex rounded-lg border border-neutral-200 bg-neutral-50 p-1" role="tablist" aria-label="Viste WhatsApp">
                  {([
                    { key: "inbox", label: "Chat e connessione" },
                    { key: "automazioni", label: "Automazioni" },
                  ] as const).map((item) => (
                    <button
                      key={item.key}
                      type="button"
                      role="tab"
                      aria-selected={activeWhatsAppView === item.key}
                      onClick={() => selectWhatsAppView(item.key)}
                      className={`rounded-md px-3 py-2 text-sm font-semibold transition ${
                        activeWhatsAppView === item.key
                          ? "bg-brand text-white shadow-sm"
                          : "text-slate-600 hover:bg-white hover:text-slate-950"
                      }`}
                    >
                      {item.label}
                    </button>
                  ))}
                </div>

                {activeWhatsAppView === "inbox" ? (
                  <WhatsAppHub communicationsLocked={communicationsLocked} />
                ) : (
                  <WhatsAppAutomationsHub communicationsLocked={communicationsLocked} />
                )}
              </div>
            ) : (
              <div className="rounded-lg border border-dashed border-neutral-300 bg-neutral-50 px-6 py-10 text-sm text-neutral-600">
                WhatsApp non è ancora attivo per questa associazione. Quando la connessione sarà disponibile, qui vedrai le automazioni collegate ai form pubblici.
              </div>
            )
          )}
          {activeTab === "moduli" && (
            <PublicFormsHub locked={communicationsLocked} />
          )}
          {activeTab === "sondaggi" && (
            <PublicFormsHub locked={communicationsLocked} mode="surveys" />
          )}
          {activeTab === "email" && (
            <EmailSendingSettings
              communicationsLocked={communicationsLocked}
              initialSettings={settings}
              onSettingsChange={setSettings}
            />
          )}
          </Suspense>
        </div>
      </section>
    </div>
  );
}
