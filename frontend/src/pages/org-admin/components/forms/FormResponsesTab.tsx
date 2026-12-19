import { formatDateTime, stringifySubmissionValue, submissionStatusLabel, submissionTone } from "./formWorkspaceUtils";
import Skeleton from "../../../../components/ui/Skeleton";
import { buildOrgAdminFormSubmissionsExportUrl, type FormSubmissionSummary, type AssociationFormSubmission } from "../../../../lib/api";
import { EmptyState, KpiCard, SectionPanel, StatusChip } from "../OrgAdminPrimitives";

type Props = {
  selectedFormId: number | null;
  submissions: AssociationFormSubmission[];
  submissionSummary: FormSubmissionSummary;
  submissionsLoading: boolean;
  selectedSubmission: AssociationFormSubmission | null;
  openSubmissionDetail: (submission: AssociationFormSubmission) => Promise<void>;
  selectedSubmissionStatus: { label: string; className: string; };
  selectedSubmissionAttachmentEntries: { key: string; label: string; value: unknown; }[];
  selectedSubmissionEntries: { key: string; label: string; value: unknown; }[];
  submissionActionState: "idle" | "loading" | "success" | "error";
  setSubmissionActionError: React.Dispatch<React.SetStateAction<string | null>>;
  setConfirmActionOpen: React.Dispatch<React.SetStateAction<false | "pending" | "confirmed">>;
  setRejectActionOpen: React.Dispatch<React.SetStateAction<boolean>>;
};

export function FormResponsesTab({
  selectedFormId,
  submissions,
  submissionSummary,
  submissionsLoading,
  selectedSubmission,
  openSubmissionDetail,
  selectedSubmissionStatus,
  selectedSubmissionAttachmentEntries,
  selectedSubmissionEntries,
  submissionActionState,
  setSubmissionActionError,
  setConfirmActionOpen,
  setRejectActionOpen,
}: Props) {
  return (
    <div className="space-y-6">
      <SectionPanel className="p-5">
        <div>
          <p className="admin-eyebrow">Workflow richieste</p>
          <h3 className="mt-2 text-2xl font-semibold tracking-tight text-neutral-950">Risposte e decisioni</h3>
          <p className="mt-1 text-sm text-neutral-500">
            Ogni richiesta ha uno stato esplicito, audit chiaro e feedback immediato per la segreteria.
          </p>
        </div>
        {selectedFormId && submissions.length > 0 ? (
          <a className="btn-secondary" href={buildOrgAdminFormSubmissionsExportUrl(selectedFormId)}>
            Scarica CSV
          </a>
        ) : null}
      </SectionPanel>

      <div className="grid gap-4 md:grid-cols-2 xl:grid-cols-5">
        <KpiCard label="Totale richieste" value={submissionSummary.total} hint="Tutte le risposte ricevute" tone="info" />
        <KpiCard label="In attesa" value={submissionSummary.pending} hint="Da decidere" tone="warning" />
        <KpiCard label="Confermate" value={submissionSummary.confirmed} hint="Richieste approvate" tone="success" />
        <KpiCard label="Rigettate" value={submissionSummary.rejected} hint="Non accettate" tone="danger" />
        <KpiCard label="Con booking" value={submissionSummary.booking} hint="Prenotazioni collegate" tone="info" />
      </div>

      <div className="grid gap-5 xl:grid-cols-[330px_minmax(0,1fr)_320px] xl:items-start">
        <SectionPanel className="min-h-[36rem] overflow-hidden p-0">
          <div className="admin-panel__header">
            <div>
              <p className="admin-eyebrow">Lista richieste</p>
              <h4 className="mt-2 text-lg font-semibold text-neutral-950">Inbox form</h4>
            </div>
            <StatusChip tone="warning">{submissionSummary.pending} in attesa</StatusChip>
          </div>
          <div className="max-h-[58vh] overflow-y-auto">
            {submissionsLoading ? (
              <div className="space-y-3 p-4">
                <Skeleton className="h-24 w-full rounded-xl" />
                <Skeleton className="h-24 w-full rounded-xl" />
                <Skeleton className="h-24 w-full rounded-xl" />
              </div>
            ) : submissions.length === 0 ? (
              <EmptyState
                title="Nessuna risposta ricevuta"
                description="Quando arriveranno nuove richieste le vedrai qui con stato, audit e azioni rapide."
              />
            ) : (
              <div className="divide-y divide-neutral-200">
                {submissions.map((submission) => {
                  const status = submissionStatusLabel(submission.status);
                  const isSelected = selectedSubmission?.id === submission.id;
                  return (
                    <button
                      key={submission.id}
                      type="button"
                      onClick={() => void openSubmissionDetail(submission)}
                      className={`w-full px-4 py-4 text-left transition ${
                        isSelected ? "bg-neutral-950 text-white" : "bg-white hover:bg-neutral-50"
                      }`}
                    >
                      <div className="flex flex-wrap items-start justify-between gap-3">
                        <div className="min-w-0">
                          <p className={`truncate text-sm font-semibold ${isSelected ? "text-white" : "text-neutral-900"}`}>
                            {submission.submitted_by?.name || submission.submitted_by?.email || `Richiesta #${submission.id}`}
                          </p>
                          <p className={`mt-1 text-xs ${isSelected ? "text-white/70" : "text-neutral-500"}`}>
                            {formatDateTime(submission.submitted_at)}
                          </p>
                        </div>
                        <span
                          className={`rounded-full px-2.5 py-1 text-[10px] font-bold uppercase tracking-[0.18em] ${
                            isSelected ? "bg-white/10 text-white" : status.className
                          }`}
                        >
                          {status.label}
                        </span>
                      </div>
                      <div className="mt-3 flex flex-wrap gap-2 text-xs">
                        {submission.booking ? (
                          <span className={`rounded-full px-2.5 py-1 ${isSelected ? "bg-white/10 text-white/80" : "bg-neutral-100 text-neutral-700"}`}>
                            Booking {submission.booking.status}
                          </span>
                        ) : null}
                        {submission.reviewed_by ? (
                          <span className={`rounded-full px-2.5 py-1 ${isSelected ? "bg-white/10 text-white/80" : "bg-neutral-100 text-neutral-700"}`}>
                            Gestita da {submission.reviewed_by.email || `#${submission.reviewed_by.id}`}
                          </span>
                        ) : (
                          <span className={`rounded-full px-2.5 py-1 ${isSelected ? "bg-white/10 text-white/80" : "bg-neutral-100 text-neutral-700"}`}>
                            In attesa di review
                          </span>
                        )}
                      </div>
                    </button>
                  );
                })}
              </div>
            )}
          </div>
        </SectionPanel>

        <SectionPanel className="sticky top-6">
          <div className="admin-panel__header">
            <div>
              <p className="admin-eyebrow">Dettaglio risposta</p>
              <h4 className="mt-2 text-lg font-semibold text-neutral-950">Dati, stato e audit</h4>
            </div>
            {selectedSubmission ? (
              <span className={`rounded-full px-3 py-1 text-[10px] font-bold uppercase tracking-[0.18em] ${selectedSubmissionStatus.className}`}>
                {selectedSubmissionStatus.label}
              </span>
            ) : null}
          </div>
          {selectedSubmission ? (
            <div className="space-y-5">
              <div className="grid gap-3 md:grid-cols-2">
                <div className="rounded-xl border border-neutral-200 bg-white p-4">
                  <p className="text-[11px] font-bold uppercase tracking-[0.18em] text-neutral-500">Mittente</p>
                  <p className="mt-2 text-sm font-semibold text-neutral-900">
                    {selectedSubmission.submitted_by?.name || selectedSubmission.submitted_by?.email || `Richiesta #${selectedSubmission.id}`}
                  </p>
                  <p className="mt-1 text-sm text-neutral-500">{formatDateTime(selectedSubmission.submitted_at)}</p>
                </div>
                <div className="rounded-xl border border-neutral-200 bg-white p-4">
                  <p className="text-[11px] font-bold uppercase tracking-[0.18em] text-neutral-500">Review</p>
                  <p className="mt-2 text-sm font-semibold text-neutral-900">
                    {selectedSubmission.reviewed_by?.email || "Non ancora gestita"}
                  </p>
                  <p className="mt-1 text-sm text-neutral-500">
                    {selectedSubmission.reviewed_at ? formatDateTime(selectedSubmission.reviewed_at) : "Nessuna review registrata"}
                  </p>
                </div>
              </div>

              {selectedSubmission.booking ? (
                <div className="rounded-xl border border-neutral-200 bg-white p-4">
                  <div className="flex flex-wrap items-center justify-between gap-3">
                    <div>
                      <p className="text-[11px] font-bold uppercase tracking-[0.18em] text-neutral-500">Prenotazione collegata</p>
                      <p className="mt-2 text-sm font-semibold text-neutral-900">{selectedSubmission.booking.customer_name}</p>
                      <p className="mt-1 text-sm text-neutral-500">
                        {selectedSubmission.booking.booking_date || "Data da definire"}
                        {selectedSubmission.booking.booking_time ? ` · ${selectedSubmission.booking.booking_time}` : ""}
                        {selectedSubmission.booking.party_size ? ` · ${selectedSubmission.booking.party_size} persone` : ""}
                      </p>
                    </div>
                    <span className="status-badge status-badge--info">{selectedSubmission.booking.status}</span>
                  </div>
                </div>
              ) : null}

              <div className="rounded-xl border border-neutral-200 bg-white p-4">
                <p className="text-[11px] font-bold uppercase tracking-[0.18em] text-neutral-500">Documenti allegati</p>
                {selectedSubmissionAttachmentEntries.length ? (
                  <div className="mt-3 grid gap-2">
                    {selectedSubmissionAttachmentEntries.map((entry) => (
                      <div key={entry.key} className="rounded-[0.8rem] border border-dashed border-slate-200 bg-slate-50 px-3 py-2">
                        <p className="text-xs font-semibold text-slate-900">{entry.label}</p>
                        <p className="mt-1 break-words text-xs text-slate-500">{stringifySubmissionValue(entry.value)}</p>
                      </div>
                    ))}
                  </div>
                ) : (
                  <p className="mt-2 text-sm text-neutral-500">Nessun allegato rilevato in questa risposta.</p>
                )}
              </div>

              {selectedSubmission.review_reason ? (
                <div className="rounded-xl border border-rose-200 bg-rose-50 p-4 text-sm text-rose-900">
                  <p className="text-[11px] font-bold uppercase tracking-[0.18em] text-rose-700">Motivo rigetto</p>
                  <p className="mt-2 leading-6">{selectedSubmission.review_reason}</p>
                </div>
              ) : null}

              <div className="grid gap-3 md:grid-cols-2">
                {selectedSubmissionEntries.map((entry) => (
                  <div key={entry.key} className="rounded-xl border border-neutral-200 bg-white p-4">
                    <div className="text-xs font-medium uppercase tracking-[0.12em] text-neutral-500">{entry.label}</div>
                    <div className="mt-2 break-words text-sm font-medium text-neutral-900">
                      {stringifySubmissionValue(entry.value)}
                    </div>
                  </div>
                ))}
              </div>
            </div>
          ) : (
            <EmptyState
              title="Seleziona una richiesta"
              description="Nel dettaglio vedrai dati inviati, stato corrente, documenti e booking collegato."
            />
          )}
        </SectionPanel>

        <SectionPanel className="sticky top-6" title="Audit e azioni" eyebrow="Controllo operativo">
          {selectedSubmission ? (
            <div className="space-y-5">
              <div className="rounded-[0.85rem] border border-slate-200 bg-white p-4">
                <div className="flex items-center justify-between gap-3">
                  <span className="text-sm font-semibold text-slate-900">Stato richiesta</span>
                  <StatusChip tone={submissionTone(selectedSubmission.status)}>{selectedSubmissionStatus.label}</StatusChip>
                </div>
                <div className="mt-4 space-y-3 border-l border-slate-200 pl-4 text-sm">
                  <div>
                    <p className="font-semibold text-slate-900">Richiesta ricevuta</p>
                    <p className="text-slate-500">{formatDateTime(selectedSubmission.submitted_at)}</p>
                  </div>
                  <div>
                    <p className="font-semibold text-slate-900">Review</p>
                    <p className="text-slate-500">
                      {selectedSubmission.reviewed_by?.email || "In attesa di decisione"}
                      {selectedSubmission.reviewed_at ? ` - ${formatDateTime(selectedSubmission.reviewed_at)}` : ""}
                    </p>
                  </div>
                  {selectedSubmission.booking ? (
                    <div>
                      <p className="font-semibold text-slate-900">Booking collegato</p>
                      <p className="text-slate-500">
                        {selectedSubmission.booking.booking_date || "Data da definire"}
                        {selectedSubmission.booking.booking_time ? ` - ${selectedSubmission.booking.booking_time}` : ""}
                      </p>
                    </div>
                  ) : null}
                </div>
              </div>

              <div className="rounded-[0.85rem] border border-slate-200 bg-white p-4">
                <p className="text-[11px] font-bold uppercase tracking-[0.18em] text-slate-500">Azioni rapide</p>
                <div className="mt-4 grid gap-2">
                  {selectedSubmission.available_actions.confirm ? (
                    <button
                      type="button"
                      className="btn-success w-full justify-center"
                      disabled={submissionActionState === "loading"}
                      onClick={() => {
                        setSubmissionActionError(null);
                        setConfirmActionOpen("confirmed");
                      }}
                    >
                      Conferma richiesta
                    </button>
                  ) : null}
                  {selectedSubmission.available_actions.reject ? (
                    <button
                      type="button"
                      className="btn-danger w-full justify-center"
                      disabled={submissionActionState === "loading"}
                      onClick={() => {
                        setSubmissionActionError(null);
                        setRejectActionOpen(true);
                      }}
                    >
                      Rigetta richiesta
                    </button>
                  ) : null}
                  {selectedSubmission.available_actions.set_pending ? (
                    <button
                      type="button"
                      className="btn-secondary w-full justify-center"
                      disabled={submissionActionState === "loading"}
                      onClick={() => {
                        setSubmissionActionError(null);
                        setConfirmActionOpen("pending");
                      }}
                    >
                      Riporta in attesa
                    </button>
                  ) : null}
                  {submissionActionState === "loading" ? (
                    <p className="text-center text-xs font-semibold text-slate-500">Aggiornamento in corso...</p>
                  ) : null}
                </div>
              </div>
            </div>
          ) : (
            <EmptyState title="Nessuna richiesta selezionata" description="Seleziona una risposta dall'inbox per vedere audit e decisioni disponibili." />
          )}
        </SectionPanel>
      </div>
    </div>
  );
}
