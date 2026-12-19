import type { FormDraftEditorProps, UserConfirmationEmailDraft, UserConfirmationPreview } from "./formWorkspaceTypes";
import { inputClass, labelClass } from "./formWorkspaceUtils";
import type { OrgAdminEmailTemplate } from "../../../../lib/api";

type Props = FormDraftEditorProps & {
  locked: boolean;
  activeTemplates: OrgAdminEmailTemplate[];
  userEmailDraft: UserConfirmationEmailDraft;
  setUserEmailDraft: React.Dispatch<React.SetStateAction<UserConfirmationEmailDraft>>;
  savingUserEmailTemplate: boolean;
  handleSaveUserConfirmationTemplate: () => Promise<void>;
  userEmailPreview: UserConfirmationPreview | null;
  userEmailPreviewLoading: boolean;
};

export function FormEmailSettings({
  formDraft,
  locked,
  syncFormDraft,
  activeTemplates,
  userEmailDraft,
  setUserEmailDraft,
  savingUserEmailTemplate,
  handleSaveUserConfirmationTemplate,
  userEmailPreview,
  userEmailPreviewLoading,
}: Props) {
  return (
    <section className="rounded-xl sm:rounded-[1.35rem] border border-neutral-200 bg-white p-3 sm:p-5 shadow-[0_18px_40px_-28px_rgba(15,23,42,0.16)]">
      <div className="flex flex-wrap items-start justify-between gap-3">
        <div>
          <h3 className="text-sm font-semibold text-neutral-900">Notifiche email</h3>
          <p className="mt-1 text-xs leading-5 text-neutral-500">Seleziona, modifica e controlla la mail che riceve chi compila il form.</p>
        </div>
        {formDraft.send_user_confirmation ? (
          <span className="rounded-full bg-success-soft px-3 py-1 text-[11px] font-bold uppercase tracking-[0.14em] text-success">Conferma attiva</span>
        ) : (
          <span className="rounded-full bg-neutral-100 px-3 py-1 text-[11px] font-bold uppercase tracking-[0.14em] text-neutral-500">Conferma disattiva</span>
        )}
      </div>
      <div className="mt-4 space-y-4">
        <label className={labelClass}>
          Template notifica admin
          <select className={inputClass} disabled={locked} value={formDraft.admin_notification_template_id ?? ""} onChange={(event) => syncFormDraft("admin_notification_template_id", event.target.value ? Number(event.target.value) : null)}>
            <option value="">Riepilogo automatico standard</option>
            {activeTemplates.map((template) => (<option key={`admin-${template.id}`} value={template.id}>{template.name}</option>))}
          </select>
        </label>
        <label className={labelClass}>
          Template conferma utente
          <select className={inputClass} disabled={locked} value={formDraft.user_confirmation_template_id ?? ""} onChange={(event) => syncFormDraft("user_confirmation_template_id", event.target.value ? Number(event.target.value) : null)}>
            <option value="">Conferma automatica standard</option>
            {activeTemplates.map((template) => (<option key={`user-${template.id}`} value={template.id}>{template.name}</option>))}
          </select>
        </label>
        {formDraft.booking_enabled ? (
          <div className="border-l-4 border-success bg-success/20 p-3 sm:p-4">
            <div className="flex flex-wrap items-start justify-between gap-3">
              <div>
                <p className="text-[11px] font-bold uppercase tracking-[0.16em] text-success">Email dopo conferma admin</p>
                <p className="mt-1 text-xs leading-5 text-success/75">Questa e separata dalla conferma di invio form e dai sondaggi. Disattivala se vuoi usare solo WhatsApp.</p>
              </div>
              <label className="relative inline-flex cursor-pointer items-center">
                <input type="checkbox" disabled={locked} checked={formDraft.booking_admin_confirmation_email_enabled} onChange={(event) => syncFormDraft("booking_admin_confirmation_email_enabled", event.target.checked)} className="peer sr-only" />
                <span className="h-6 w-11 rounded-full bg-success-soft transition peer-checked:bg-brand" />
                <span className="absolute left-1 h-4 w-4 rounded-full bg-white transition peer-checked:translate-x-5" />
              </label>
            </div>
            {formDraft.booking_admin_confirmation_email_enabled ? (
              <div className="mt-4 grid gap-3">
                <label className={labelClass}>
                  Oggetto
                  <input className={inputClass} disabled={locked} value={formDraft.booking_admin_confirmation_email_subject} onChange={(event) => syncFormDraft("booking_admin_confirmation_email_subject", event.target.value)} placeholder="Prenotazione confermata: {{titolo_form}}" />
                </label>
                <label className={labelClass}>
                  Testo email
                  <textarea className={`${inputClass} min-h-[132px] resize-y leading-6`} disabled={locked} value={formDraft.booking_admin_confirmation_email_body} onChange={(event) => syncFormDraft("booking_admin_confirmation_email_body", event.target.value)} placeholder={"La tua prenotazione e stata confermata.\n\nNome: {{nome_contatto}}\nData: {{data_prenotazione}}\nOrario: {{orario_prenotazione}}\nPersone: {{numero_persone}}\n\nTi aspettiamo all'orario indicato."} />
                </label>
                <div className="flex flex-wrap gap-2">
                  {["{{nome_contatto}}", "{{data_prenotazione}}", "{{orario_prenotazione}}", "{{numero_persone}}", "{{riepilogo_prenotazione}}"].map((placeholder) => (
                    <button key={`booking-confirm-${placeholder}`} type="button" className="rounded-full border border-success/30 bg-white px-3 py-1.5 text-xs font-semibold text-success transition hover:border-success/40" disabled={locked} onClick={() => syncFormDraft("booking_admin_confirmation_email_body", `${formDraft.booking_admin_confirmation_email_body}${formDraft.booking_admin_confirmation_email_body.endsWith(" ") || formDraft.booking_admin_confirmation_email_body.endsWith("\n") ? "" : " "}${placeholder}`)}>{placeholder}</button>
                  ))}
                </div>
              </div>
            ) : null}
          </div>
        ) : null}
        <div className="form-settings-mail-editor grid gap-4 xl:grid-cols-[minmax(0,0.9fr)_minmax(420px,1.2fr)]">
          <div className="space-y-3">
            <div>
              <p className="text-[11px] font-bold uppercase tracking-[0.16em] text-neutral-500">Editor rapido conferma utente</p>
              <p className="mt-1 text-xs leading-5 text-neutral-500">I template di sistema vengono salvati come copia modificabile dell'associazione.</p>
            </div>
            <label className={labelClass}>
              Nome modello
              <input className={inputClass} disabled={locked} value={userEmailDraft.name} onChange={(event) => setUserEmailDraft((current) => ({ ...current, name: event.target.value }))} />
            </label>
            <label className={labelClass}>
              Oggetto
              <input className={inputClass} disabled={locked} value={userEmailDraft.subject} onChange={(event) => setUserEmailDraft((current) => ({ ...current, subject: event.target.value }))} />
            </label>
            <label className={labelClass}>
              Testo email
              <textarea className={`${inputClass} min-h-[180px] resize-y leading-6`} disabled={locked} value={userEmailDraft.bodyText} onChange={(event) => setUserEmailDraft((current) => ({ ...current, bodyText: event.target.value }))} />
            </label>
            <div className="flex flex-wrap items-center gap-2">
              {["{{nome_socio}}", "{{titolo_form}}", "{{nome_associazione}}", "{{email_destinatario}}"].map((placeholder) => (
                <button key={placeholder} type="button" className="rounded-full border border-neutral-200 bg-white px-3 py-1.5 text-xs font-semibold text-neutral-600 transition hover:border-neutral-300 hover:text-neutral-900" disabled={locked} onClick={() => setUserEmailDraft((current) => ({ ...current, bodyText: `${current.bodyText}${current.bodyText.endsWith(" ") || current.bodyText.endsWith("\n") ? "" : " "}${placeholder}` }))}>{placeholder}</button>
              ))}
            </div>
            <button type="button" className="btn-primary w-full justify-center py-2.5 text-sm disabled:opacity-60" disabled={locked || savingUserEmailTemplate} onClick={() => void handleSaveUserConfirmationTemplate()}>
              {savingUserEmailTemplate ? "Salvataggio..." : userEmailDraft.id ? "Salva modifiche mail" : "Crea mail modificabile"}
            </button>
          </div>
          <div className="form-settings-mail-preview">
            <div className="flex items-start justify-between gap-3 border-b border-neutral-100 pb-3">
              <div>
                <p className="text-[11px] font-bold uppercase tracking-[0.16em] text-neutral-500">Anteprima reale</p>
                <p className="mt-1 text-sm font-semibold text-neutral-950">{userEmailPreview?.subject || userEmailDraft.subject || "Oggetto email"}</p>
              </div>
              {userEmailPreviewLoading ? <span className="text-xs font-semibold text-neutral-400">Aggiorno...</span> : null}
            </div>
            <div className="form-settings-mail-preview__frame">
              {userEmailPreview?.bodyHtml ? (
                <iframe title="Anteprima mail conferma utente" className="h-full w-full bg-white" sandbox="" srcDoc={userEmailPreview.bodyHtml} />
              ) : (
                <div className="h-full overflow-auto whitespace-pre-wrap p-4 text-sm leading-6 text-neutral-700">{userEmailPreview?.bodyText || userEmailDraft.bodyText || "Compila il testo per vedere la preview."}</div>
              )}
            </div>
          </div>
        </div>
      </div>
    </section>
  );
}
