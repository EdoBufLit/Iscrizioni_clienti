import { FormEvent, memo, useCallback, useEffect, useRef, useState } from "react";
import {
  createOrgAdminMember,
  type CreateOrgAdminMemberInput,
  type OrgAdminMembershipSettings,
} from "../../../lib/api";
import ModalShell from "../../../components/ui/ModalShell";
import { EmailDomainReview, useEmailDomainReview } from "../../../components/ui/EmailDomainReview";

type CreatedMember = {
  id: number;
  first_name: string;
  last_name: string;
  email_sent?: boolean;
  email_status?: string;
};

type CreateMemberModalProps = {
  open: boolean;
  onClose: () => void;
  onCreated: (created: CreatedMember) => void;
  membershipSettings?: OrgAdminMembershipSettings | null;
};

const todayIsoDate = () => {
  const parts = new Intl.DateTimeFormat("en-CA", {
    timeZone: "Europe/Rome", year: "numeric", month: "2-digit", day: "2-digit",
  }).formatToParts(new Date());
  const part = (type: Intl.DateTimeFormatPartTypes) => parts.find(item => item.type === type)?.value;
  return `${part("year")}-${part("month")}-${part("day")}`;
};

const CreateMemberModal = memo(function CreateMemberModal({
  open,
  onClose,
  onCreated,
  membershipSettings,
}: CreateMemberModalProps) {
  const [isSubmitting, setIsSubmitting] = useState(false);
  const submittingRef = useRef(false);
  const [submitError, setSubmitError] = useState("");
  const [contactEmail, setContactEmail] = useState("");
  const emailReview = useEmailDomainReview(contactEmail, "create-member-email");
  const resetEmailReview = emailReview.reset;
  const [sendCompletionEmail, setSendCompletionEmail] = useState(true);
  const [joinedAtDate, setJoinedAtDate] = useState(todayIsoDate);
  const [membershipType, setMembershipType] = useState<"annual" | "temporary">("annual");
  const [membershipFeeSnapshot, setMembershipFeeSnapshot] = useState("");

  useEffect(() => {
    if (!open || submittingRef.current) return;
    setSubmitError("");
    setIsSubmitting(false);
    setContactEmail("");
    resetEmailReview();
    setSendCompletionEmail(true);
    setJoinedAtDate(todayIsoDate());
    setMembershipType("annual");
    setMembershipFeeSnapshot(
      membershipSettings?.membership_fee_amount != null
        ? String(membershipSettings.membership_fee_amount)
        : ""
    );
  }, [open, resetEmailReview]);

  useEffect(() => {
    if (!open || !membershipSettings?.custom_membership_types_enabled) {
      return;
    }
    const nextDefault =
      membershipType === "temporary"
        ? membershipSettings.temporary_membership_fee_amount
        : membershipSettings.membership_fee_amount;
    setMembershipFeeSnapshot(nextDefault != null ? String(nextDefault) : "");
  }, [
    membershipSettings?.custom_membership_types_enabled,
    membershipSettings?.membership_fee_amount,
    membershipSettings?.temporary_membership_fee_amount,
    membershipType,
    open,
  ]);

  const handleCreateMember = async (event: FormEvent<HTMLFormElement>) => {
    event.preventDefault();
    if (submittingRef.current) return;
    setSubmitError("");

    const form = event.currentTarget;
    const data = new FormData(form);

    const firstName = String(data.get("first_name") ?? "").trim();
    const lastName = String(data.get("last_name") ?? "").trim();

    if (!firstName || !lastName) {
      setSubmitError("Nome e cognome sono obbligatori.");
      return;
    }

    const payload: CreateOrgAdminMemberInput = {
      first_name: firstName,
      last_name: lastName,
      is_manual: data.get("is_manual") === "on",
      send_access_email: data.get("send_access_email") === "on",
    };

    const email = String(data.get("email") ?? "").trim();
    const phone = String(data.get("phone") ?? "").trim();
    const fiscalCode = String(data.get("fiscal_code") ?? "").trim();
    const paymentMethod = String(data.get("payment_method") ?? "")
      .trim()
      .toUpperCase();
    const joinedAt = String(data.get("joined_at") ?? "").trim();
    const memberType = String(data.get("member_type") ?? "").trim();
    const membershipType = String(data.get("membership_type") ?? "").trim();
    const membershipFeeSnapshot = String(data.get("membership_fee_snapshot") ?? "").trim();
    const internalNotes = String(data.get("internal_notes") ?? "").trim();

    if (email) payload.email = email;
    if (phone) payload.phone = phone;
    if (fiscalCode) payload.fiscal_code = fiscalCode;
    if (paymentMethod === "CASH" || paymentMethod === "BONIFICO") {
      payload.payment_method = paymentMethod;
    }
    if (joinedAt) payload.joined_at = joinedAt;
    if (memberType) payload.member_type = memberType;
    if (membershipType === "annual" || membershipType === "temporary") {
      payload.membership_type = membershipType;
    }
    if (membershipFeeSnapshot) {
      payload.membership_fee_snapshot = Number(membershipFeeSnapshot);
    }
    if (internalNotes) payload.internal_notes = internalNotes;

    if (payload.send_access_email && !payload.email) {
      setSubmitError("Inserisci un'email valida per inviare l'accesso.");
      return;
    }
    if (!emailReview.requireConfirmation()) return;

    submittingRef.current = true;
    setIsSubmitting(true);
    try {
      const created = await createOrgAdminMember(payload);
      onCreated(created);
    } catch (err) {
      setSubmitError(
        err instanceof Error ? err.message : "Errore durante la creazione"
      );
    } finally {
      submittingRef.current = false;
      setIsSubmitting(false);
    }
  };
  const handleClose = useCallback(() => {
    if (!submittingRef.current) onClose();
  }, [onClose]);

  if (!open) {
    return null;
  }

  return (
    <ModalShell
      open={open}
      title="Aggiungi socio"
      description="Il socio viene creato in attesa di approvazione."
      onClose={handleClose}
      closeOnOverlay={!isSubmitting}
      closeOnEscape={!isSubmitting}
      closeDisabled={isSubmitting}
      sizeClassName="max-w-2xl"
      contentClassName="max-h-[90vh] overflow-y-auto p-6"
    >
      <div data-component="orgadmin-member-create-modal">

        <div className="mt-4 min-h-[50px]">
          {submitError && (
            <div className="rounded-md border border-red-200/60 bg-red-50 px-4 py-3" role="alert">
              <p className="text-sm text-red-700">{submitError}</p>
            </div>
          )}
        </div>

        <form className="mt-2 grid gap-4" onSubmit={handleCreateMember}>
          <fieldset disabled={isSubmitting} className="m-0 grid min-w-0 gap-4 border-0 p-0">
          <div className="grid grid-cols-1 gap-4 md:grid-cols-2">
            <div>
              <label htmlFor="create-member-first-name" className="block text-xs font-medium text-neutral-600">
                Nome *
              </label>
              <input
                id="create-member-first-name"
                className="mt-1 w-full rounded-md border border-neutral-200 bg-white px-3 py-2 text-sm text-neutral-800 placeholder:text-neutral-400 outline-none transition focus:border-brand focus:ring-2 focus:ring-brand/20"
                type="text"
                name="first_name"
                required
              />
            </div>
            <div>
              <label htmlFor="create-member-last-name" className="block text-xs font-medium text-neutral-600">
                Cognome *
              </label>
              <input
                id="create-member-last-name"
                className="mt-1 w-full rounded-md border border-neutral-200 bg-white px-3 py-2 text-sm text-neutral-800 placeholder:text-neutral-400 outline-none transition focus:border-brand focus:ring-2 focus:ring-brand/20"
                type="text"
                name="last_name"
                required
              />
            </div>
          </div>

          <div className="grid grid-cols-1 gap-4 md:grid-cols-2">
            <div className="min-w-0">
              <label htmlFor="create-member-email" className="block text-xs font-medium text-neutral-600">
                Email (opzionale)
              </label>
              <input
                id="create-member-email"
                className="mt-1 w-full rounded-md border border-neutral-200 bg-white px-3 py-2 text-sm text-neutral-800 placeholder:text-neutral-400 outline-none transition focus:border-brand focus:ring-2 focus:ring-brand/20"
                type="email"
                name="email"
                value={contactEmail}
                onChange={event => setContactEmail(event.target.value)}
                aria-describedby={emailReview.descriptionId}
              />
              <EmailDomainReview review={emailReview} onChange={setContactEmail} />
            </div>
            <div>
              <label htmlFor="create-member-phone" className="block text-xs font-medium text-neutral-600">
                Telefono (opzionale)
              </label>
              <input
                id="create-member-phone"
                className="mt-1 w-full rounded-md border border-neutral-200 bg-white px-3 py-2 text-sm text-neutral-800 placeholder:text-neutral-400 outline-none transition focus:border-brand focus:ring-2 focus:ring-brand/20"
                type="tel"
                name="phone"
              />
            </div>
          </div>

          <div className="grid grid-cols-1 gap-4 md:grid-cols-2">
            <div>
              <label htmlFor="create-member-fiscal-code" className="block text-xs font-medium text-neutral-600">
                Codice Fiscale (opzionale)
              </label>
              <input
                id="create-member-fiscal-code"
                className="mt-1 w-full rounded-md border border-neutral-200 bg-white px-3 py-2 text-sm text-neutral-800 placeholder:text-neutral-400 outline-none transition focus:border-brand focus:ring-2 focus:ring-brand/20"
                type="text"
                name="fiscal_code"
              />
            </div>
            <div>
              <label htmlFor="create-member-payment-method" className="block text-xs font-medium text-neutral-600">
                Modalità di pagamento (opzionale)
              </label>
              <select
                id="create-member-payment-method"
                className="mt-1 w-full rounded-md border border-neutral-200 bg-white px-3 py-2 text-sm text-neutral-800 outline-none transition focus:border-brand focus:ring-2 focus:ring-brand/20"
                name="payment_method"
                defaultValue=""
              >
                <option value="">Seleziona...</option>
                <option value="CASH">Contanti</option>
                <option value="BONIFICO">Bonifico</option>
              </select>
            </div>
            <div>
              <label htmlFor="create-member-joined-at" className="block text-xs font-medium text-neutral-600">
                Data iscrizione
              </label>
              <input
                id="create-member-joined-at"
                className="mt-1 w-full rounded-md border border-neutral-200 bg-white px-3 py-2 text-sm text-neutral-800 outline-none transition focus:border-brand focus:ring-2 focus:ring-brand/20"
                type="date"
                name="joined_at"
                value={joinedAtDate}
                onChange={event => setJoinedAtDate(event.target.value)}
              />
            </div>
          </div>

          <div>
            <label htmlFor="create-member-type" className="block text-xs font-medium text-neutral-600">
              Categoria / Tipo (opzionale)
            </label>
            <input
              id="create-member-type"
              className="mt-1 w-full rounded-md border border-neutral-200 bg-white px-3 py-2 text-sm text-neutral-800 placeholder:text-neutral-400 outline-none transition focus:border-brand focus:ring-2 focus:ring-brand/20"
              type="text"
              name="member_type"
            />
          </div>

          {membershipSettings?.custom_membership_types_enabled ? (
            <div className="grid grid-cols-1 gap-4 md:grid-cols-2">
              <div>
                <label htmlFor="create-member-membership-type" className="block text-xs font-medium text-neutral-600">
                  Tipo tessera
                </label>
                <select
                  id="create-member-membership-type"
                  className="mt-1 w-full rounded-md border border-neutral-200 bg-white px-3 py-2 text-sm text-neutral-800 outline-none transition focus:border-brand focus:ring-2 focus:ring-brand/20"
                  name="membership_type"
                  value={membershipType}
                  onChange={(event) =>
                    setMembershipType(event.target.value === "temporary" ? "temporary" : "annual")
                  }
                >
                  <option value="annual">Annuale</option>
                  <option value="temporary">Temporanea</option>
                </select>
                <p className="mt-1 text-xs text-neutral-500">
                  La durata della temporanea segue la regola generale impostata nella pagina Soci.
                </p>
              </div>
              <div>
                <label htmlFor="create-member-membership-fee" className="block text-xs font-medium text-neutral-600">
                  Importo tessera
                </label>
                <input
                  id="create-member-membership-fee"
                  className="mt-1 w-full rounded-md border border-neutral-200 bg-white px-3 py-2 text-sm text-neutral-800 outline-none transition focus:border-brand focus:ring-2 focus:ring-brand/20"
                  type="number"
                  step="0.01"
                  min="0.01"
                  name="membership_fee_snapshot"
                  value={membershipFeeSnapshot}
                  onChange={(event) => setMembershipFeeSnapshot(event.target.value)}
                />
              </div>
            </div>
          ) : null}

          <div>
            <label htmlFor="create-member-notes" className="block text-xs font-medium text-neutral-600">
              Note interne (solo admin)
            </label>
            <textarea
              id="create-member-notes"
              className="mt-1 w-full rounded-md border border-neutral-200 bg-white px-3 py-2 text-sm text-neutral-800 placeholder:text-neutral-400 outline-none transition focus:border-brand focus:ring-2 focus:ring-brand/20"
              rows={3}
              name="internal_notes"
            />
          </div>

          <div className="space-y-2">
            <label className="flex items-center gap-2 text-sm text-neutral-700">
              <input
                type="checkbox"
                className="rounded border-gray-300 text-brand focus:ring-brand"
                name="is_manual"
                defaultChecked
              />
              Iscrizione manuale
            </label>
            <label className="flex items-center gap-2 text-sm text-neutral-700">
              <input
                type="checkbox"
                className="rounded border-gray-300 text-brand focus:ring-brand"
                name="send_access_email"
                checked={sendCompletionEmail}
                disabled={!contactEmail.trim()}
                onChange={event => setSendCompletionEmail(event.target.checked)}
              />
              Invia email per completare l’iscrizione
            </label>
            <p className="text-xs text-neutral-500">
              Il socio riceve subito il link per scegliere la password e caricare i documenti. Accesso completo e tessera seguono l’attivazione.
            </p>
          </div>

          <div className="flex flex-wrap justify-end gap-3 pt-2">
            <button
              type="button"
              className="btn-ghost"
              onClick={handleClose}
              disabled={isSubmitting}
            >
              Annulla
            </button>
            <button type="submit" className="btn-primary" disabled={isSubmitting}>
              {isSubmitting ? "Salvataggio..." : "Crea socio"}
            </button>
          </div>
          </fieldset>
        </form>
      </div>
    </ModalShell>
  );
});

export default CreateMemberModal;
