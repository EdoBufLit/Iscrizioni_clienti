import type { FormDraftEditorProps } from "./formWorkspaceTypes";
import { derivePublicSlug } from "./formWorkspaceUtils";
import type { AssociationFormVisibility } from "../../../../lib/api";

type Props = FormDraftEditorProps & {
  selectedFormUrl: string;
  publicUrl: string;
  copyPublicLink: (link: string) => Promise<void>;
  locked: boolean;
};

export function FormAccessSettings({
  selectedFormUrl,
  publicUrl,
  copyPublicLink,
  locked,
  formDraft,
  syncFormDraft,
}: Props) {
  return (
    <section className="rounded-[1.45rem] border border-[#e6dccb] bg-white p-5 shadow-[0_18px_40px_-28px_rgba(15,23,42,0.18)]">
      <div className="border-b border-[#efe8db] pb-4">
        <p className="text-[10px] font-bold uppercase tracking-[0.2em] text-[#8a948d]">Accesso e notifiche</p>
      </div>
      <div className="mt-4 space-y-4">
        <div>
          <label className="text-[11px] font-semibold uppercase tracking-[0.14em] text-[#5f6b72]">Link pubblico</label>
          <div className="mt-2 flex items-center gap-2">
            <input
              className="h-11 flex-1 rounded-[0.95rem] border border-[#ddd5c9] bg-white px-4 text-sm text-[#182126] outline-none transition focus:border-brand focus:ring-2 focus:ring-brand/12"
              readOnly
              value={selectedFormUrl || publicUrl || ""}
              placeholder="Salva per generare il link"
            />
            <button
              type="button"
              className="inline-flex h-11 items-center justify-center rounded-[0.95rem] bg-[#1e3a8a] px-4 text-sm font-semibold text-white transition hover:bg-[#162b66] disabled:cursor-not-allowed disabled:opacity-50"
              onClick={() => void copyPublicLink(selectedFormUrl || publicUrl)}
              disabled={!selectedFormUrl && !publicUrl}
            >
              Copia
            </button>
          </div>
        </div>
        <label className="block">
          <span className="text-[11px] font-semibold uppercase tracking-[0.14em] text-[#5f6b72]">Personalizza URL</span>
          <input
            className="mt-2 h-11 w-full rounded-[0.95rem] border border-[#ddd5c9] bg-white px-4 text-sm text-[#182126] outline-none transition focus:border-brand focus:ring-2 focus:ring-brand/12"
            disabled={locked}
            value={formDraft.public_slug}
            onChange={(event) => syncFormDraft("public_slug", derivePublicSlug(event.target.value))}
            placeholder="iscrizione-corso"
          />
        </label>
        <div className="grid gap-4 md:grid-cols-[minmax(0,1fr)_220px]">
          <label className="block">
            <span className="text-[11px] font-semibold uppercase tracking-[0.14em] text-[#5f6b72]">Visibilità</span>
            <select
              className="mt-2 h-11 w-full rounded-[0.95rem] border border-[#ddd5c9] bg-white px-4 text-sm text-[#182126] outline-none transition focus:border-brand focus:ring-2 focus:ring-brand/12"
              disabled={locked}
              value={formDraft.visibility}
              onChange={(event) => syncFormDraft("visibility", event.target.value as AssociationFormVisibility)}
            >
              <option value="public">Pubblico</option>
              <option value="members_only">Solo soci</option>
            </select>
          </label>
          <div className="rounded-[1rem] border border-[#ece5d8] bg-[#fcfbf7] px-4 py-3">
            <div className="flex items-center justify-between gap-3">
              <div>
                <p className="text-[11px] font-semibold uppercase tracking-[0.14em] text-[#5f6b72]">Pagina attiva</p>
                <p className="mt-1 text-sm font-medium text-[#182126]">{formDraft.is_active ? "Attiva" : "Disattiva"}</p>
              </div>
              <label className="relative inline-flex cursor-pointer items-center">
                <input type="checkbox" disabled={locked} checked={formDraft.is_active} onChange={(event) => syncFormDraft("is_active", event.target.checked)} className="peer sr-only" />
                <span className="h-6 w-11 rounded-full bg-[#d6d6d6] transition peer-checked:bg-[#1e3a8a]" />
                <span className="absolute left-1 h-4 w-4 rounded-full bg-white transition peer-checked:translate-x-5" />
              </label>
            </div>
          </div>
        </div>
        <div>
          <label className="text-[11px] font-semibold uppercase tracking-[0.14em] text-[#5f6b72]">Email notifiche</label>
          <input
            className="mt-2 h-11 w-full rounded-[0.95rem] border border-[#ddd5c9] bg-white px-4 text-sm text-[#182126] outline-none transition focus:border-brand focus:ring-2 focus:ring-brand/12"
            type="email"
            disabled={locked}
            value={formDraft.notification_email}
            onChange={(event) => syncFormDraft("notification_email", event.target.value)}
            placeholder="Es. segreteria@associazione.it"
          />
        </div>
        <div className="rounded-[1rem] border border-[#ece5d8] bg-[#fcfbf7] px-4 py-4">
          <div className="grid gap-2 text-sm text-[#182126]">
            <label className="inline-flex items-center gap-2">
              <input type="checkbox" disabled={locked} checked={formDraft.notify_admin_on_submit} onChange={(event) => syncFormDraft("notify_admin_on_submit", event.target.checked)} className="rounded border-neutral-300 text-brand" />
              Notifica segreteria
            </label>
            <label className="inline-flex items-center gap-2">
              <input type="checkbox" disabled={locked} checked={formDraft.send_user_confirmation} onChange={(event) => syncFormDraft("send_user_confirmation", event.target.checked)} className="rounded border-neutral-300 text-brand" />
              Conferma utente
            </label>
            <label className="inline-flex items-center gap-2">
              <input type="checkbox" disabled={locked} checked={formDraft.allow_multiple_submissions} onChange={(event) => syncFormDraft("allow_multiple_submissions", event.target.checked)} className="rounded border-neutral-300 text-brand" />
              Invii multipli
            </label>
          </div>
        </div>
      </div>
    </section>
  );
}
