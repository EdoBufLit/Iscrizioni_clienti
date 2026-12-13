import { useEffect, useMemo, useState } from "react";
import Skeleton from "../../../../components/ui/Skeleton";
import {
  fetchOrgAdminCommunicationSettings,
  fetchOrgAdminCommunicationUsage,
  fetchOrgAdminEmailCampaigns,
  fetchOrgAdminFormSummaries,
  type OrgAdminCommunicationUsage,
} from "../../../../lib/api";
import { useOrgAdmin } from "../../OrgAdminLayout";
import { ActionCard, SectionPanel } from "../OrgAdminPrimitives";

type CommunicationsOverviewProps = {
  onTabChange: (
    tab: "panoramica" | "campagne" | "modelli" | "moduli" | "sondaggi" | "whatsapp" | "email" | "invii" | "impostazioni",
  ) => void;
  onQuickAction: (intent: "form_invite" | "general" | "renewal") => void;
  communicationsLocked: boolean;
  whatsappEnabled: boolean;
};

type RecentActivity = {
  id: string;
  title: string;
  meta: string;
  date?: string | null;
  target: "campagne" | "moduli" | "sondaggi";
};

function formatInteger(value: number | null | undefined) {
  return new Intl.NumberFormat("it-IT").format(Number(value || 0));
}

function formatEuroFromCents(value: number | null | undefined) {
  return new Intl.NumberFormat("it-IT", { style: "currency", currency: "EUR" }).format(Number(value || 0) / 100);
}

function pluralizeIt(count: number, singular: string, plural: string) {
  return `${formatInteger(count)} ${count === 1 ? singular : plural}`;
}

export function CommunicationsOverview({
  onTabChange,
  onQuickAction,
  communicationsLocked,
  whatsappEnabled,
}: CommunicationsOverviewProps) {
  const { admin } = useOrgAdmin();
  const [loading, setLoading] = useState(true);
  const [, setStats] = useState({
    sentCampaigns: 0,
    drafts: 0,
    activeForms: 0,
    totalForms: 0,
    totalCampaigns: 0,
  });
  const [senderInfo, setSenderInfo] = useState<{
    fromHeader: string;
    replyTo: string | null;
    domainLabel: string;
    configured: boolean;
  } | null>(null);
  const [usage, setUsage] = useState<OrgAdminCommunicationUsage | null>(null);
  const [recentActivities, setRecentActivities] = useState<RecentActivity[]>([]);

  useEffect(() => {
    let cancelled = false;
    setLoading(true);

    Promise.all([
      fetchOrgAdminCommunicationSettings().catch(() => null),
      fetchOrgAdminCommunicationUsage().catch(() => null),
      fetchOrgAdminEmailCampaigns().catch(() => ({ items: [] })),
      fetchOrgAdminFormSummaries().catch(() => ({ items: [] })),
    ])
      .then(([settingsData, usageData, campaignData, formData]) => {
        if (cancelled) return;

        setUsage(usageData);

        const campaigns = campaignData.items || [];
        const forms = formData.items || [];
        const sentCampaigns = campaigns.filter((item: any) => ["sent", "partial_failed"].includes(String(item.status || "").toLowerCase()));
        const draftCampaigns = campaigns.filter((item: any) => String(item.status || "").toLowerCase() === "draft");
        const activeForms = forms.filter((item: any) => item.is_active);

        setStats({
          sentCampaigns: sentCampaigns.length,
          drafts: draftCampaigns.length,
          activeForms: activeForms.length,
          totalForms: forms.length,
          totalCampaigns: campaigns.length,
        });

        const activities: RecentActivity[] = [
          ...campaigns.slice(0, 3).map((item: any) => ({
            id: `campaign-${item.id}`,
            title: `Campagna “${item.name || item.subject || "senza nome"}”`,
            meta: pluralizeIt(item.planned_recipient_count ?? item.recipient_count ?? 0, "destinatario", "destinatari"),
            date: item.sent_at || item.scheduled_at || item.created_at,
            target: "campagne" as const,
          })),
          ...forms.slice(0, 3).map((item: any) => {
            const isSurvey = item.form_type === "survey";
            return {
              id: `form-${item.id}`,
              title: `${isSurvey ? "Sondaggio" : "Form"} “${item.title}”`,
              meta: pluralizeIt(item.submission_status_counts?.total ?? item.submission_count ?? 0, "risposta", "risposte"),
              date: item.updated_at || item.created_at,
              target: (isSurvey ? "sondaggi" : "moduli") as "moduli" | "sondaggi",
            };
          }),
        ]
          .sort((left, right) => new Date(right.date || 0).getTime() - new Date(left.date || 0).getTime())
          .slice(0, 5);
        setRecentActivities(activities);

        if (!settingsData) return;

        const domain = settingsData.mail_from_domain?.toLowerCase() || null;
        const fromName = settingsData.email_from_name_override || admin?.organization?.name || "ASSONAM";
        const localPart = settingsData.sender_email_local_part || `org-${admin?.organization?.id || "x"}`;
        const hasAssociationSender = Boolean(settingsData.communications_enabled && domain && localPart);

        if (hasAssociationSender) {
          const fromEmail = `${localPart}@${domain}`;
          setSenderInfo({
            fromHeader: `${fromName} <${fromEmail}>`,
            replyTo: settingsData.reply_to_email || null,
            domainLabel: domain || "Dominio configurato",
            configured: true,
          });
          return;
        }

        setSenderInfo({
          fromHeader: settingsData.system_email_sender?.from_header || settingsData.system_email_sender?.from_email || "noreply@assonam.it",
          replyTo: settingsData.system_email_sender?.reply_to || null,
          domainLabel: settingsData.mail_from_domain || "Mittente di sistema",
          configured: Boolean(settingsData.system_email_sender?.from_email || settingsData.system_email_sender?.from_header),
        });
      })
      .finally(() => {
        if (!cancelled) setLoading(false);
      });

    return () => {
      cancelled = true;
    };
  }, [admin?.organization?.id, admin?.organization?.name]);

  const channelRows = useMemo(
    () => [
      {
        key: "email",
        label: "Email",
        detail: senderInfo?.domainLabel || "Mittente da configurare",
        status: senderInfo?.configured ? "Attiva" : "Da configurare",
      },
      {
        key: "whatsapp",
        label: "WhatsApp",
        detail: whatsappEnabled ? "Connessione disponibile" : "Modulo non abilitato",
        status: whatsappEnabled ? "Attivo" : "Non attivo",
      },
    ] as const,
    [senderInfo, whatsappEnabled],
  );

  const usageLimit = usage?.included_limit ?? 5000;
  const usagePercent = usageLimit > 0 ? Math.min(100, Math.round(((usage?.used ?? 0) / usageLimit) * 100)) : 0;
  const usageMonth = usage?.period_label?.split(" ")[0] || new Date().toLocaleDateString("it-IT", { month: "long" });
  const showExtraCost = usagePercent >= 80;

  if (loading) {
    return (
      <div className="grid gap-5">
        <Skeleton className="h-28 w-full rounded-xl" />
        <Skeleton className="h-40 w-full rounded-xl" />
        <Skeleton className="h-60 w-full rounded-xl" />
      </div>
    );
  }

  return (
    <div className="space-y-6">
      <section aria-label="Consumo email del mese">
        <div className="flex min-w-0 items-baseline justify-between gap-3">
          <p className="min-w-0 truncate text-sm font-semibold text-slate-950">Email di {usageMonth}</p>
          <p className="shrink-0 text-sm font-bold tabular-nums text-slate-950">
            {formatInteger(usage?.used)} di {formatInteger(usageLimit)}
          </p>
        </div>
        <div
          className="mt-2 h-1.5 w-full overflow-hidden rounded-full bg-slate-200"
          role="progressbar"
          aria-label={`Email inviate a ${usageMonth}`}
          aria-valuemin={0}
          aria-valuemax={usageLimit}
          aria-valuenow={usage?.used ?? 0}
        >
          <div className="h-full rounded-full bg-brand transition-[width]" style={{ width: `${usagePercent}%` }} />
        </div>
        {showExtraCost ? (
          <p className="mt-2 text-xs text-slate-500">
            {usage && usage.extra > 0
              ? `${pluralizeIt(usage.extra, "email extra", "email extra")} · ${formatEuroFromCents(usage.extra_cost_cents)} · 0,01 EUR per ogni email oltre limite.`
              : "0,01 EUR per ogni email oltre le 5.000 incluse."}
          </p>
        ) : null}
      </section>

      <SectionPanel title="Da fare">
        <div className="grid gap-3 md:grid-cols-2">
          <ActionCard
            icon="⏱"
            title="Promemoria rinnovo tessera"
            description="Scrivi a chi deve rinnovare"
            cta="Crea promemoria"
            onClick={() => onQuickAction("renewal")}
            disabled={communicationsLocked}
          />
          <ActionCard
            icon="▣"
            title="Invito a un form"
            description="Raccogli le risposte dei soci"
            cta="Invito form"
            onClick={() => onQuickAction("form_invite")}
            disabled={communicationsLocked}
          />
        </div>
      </SectionPanel>

      <SectionPanel title="Attività recenti">
        {recentActivities.length ? (
          <ul className="divide-y divide-slate-100">
            {recentActivities.map((activity) => (
              <li key={activity.id}>
                <button
                  type="button"
                  onClick={() => onTabChange(activity.target)}
                  className="flex w-full min-w-0 items-center justify-between gap-3 rounded-lg py-3 text-left transition hover:bg-slate-50 focus-visible:outline-2 focus-visible:outline-brand"
                  aria-label={`${activity.title}, ${activity.meta}. Vai a ${activity.target === "campagne" ? "Campagne" : activity.target === "sondaggi" ? "Sondaggi" : "Form"}`}
                >
                  <span className="min-w-0">
                    <span className="block truncate text-sm font-semibold text-slate-950">{activity.title}</span>
                    <span className="mt-0.5 block truncate text-xs text-slate-500">{activity.meta}</span>
                  </span>
                  <span className="shrink-0 text-lg font-bold text-slate-300" aria-hidden="true">›</span>
                </button>
              </li>
            ))}
          </ul>
        ) : (
          <div className="org-empty-state">
            <p className="org-empty-state__title">Nessuna attività recente</p>
            <p className="org-empty-state__description">Le campagne inviate e i form aggiornati compariranno qui.</p>
          </div>
        )}
      </SectionPanel>

      <SectionPanel title="Canali">
        <ul className="divide-y divide-slate-100">
          {channelRows.map((row) => (
            <li key={row.key}>
              <button
                type="button"
                onClick={() => onTabChange(row.key === "email" ? "impostazioni" : "whatsapp")}
                className="flex w-full items-center justify-between gap-3 rounded-lg py-3 text-left transition hover:bg-slate-50 focus-visible:outline-2 focus-visible:outline-brand"
                aria-label={`${row.label}, ${row.detail}, ${row.status}. Apri ${row.label}`}
              >
                <span className="min-w-0">
                  <span className="block text-sm font-semibold text-slate-950">{row.label}</span>
                  <span className="mt-0.5 block truncate text-xs text-slate-500">{row.detail}</span>
                </span>
                <span className="flex shrink-0 items-center gap-1 text-sm font-semibold text-emerald-700">
                  {row.status}
                  <span aria-hidden="true">›</span>
                </span>
              </button>
            </li>
          ))}
        </ul>
      </SectionPanel>
    </div>
  );
}
