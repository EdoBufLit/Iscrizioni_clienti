import { renewalLaunchAvailable } from "../lib/renewalAvailability";
import {
  type ChangeEvent,
  type DragEvent,
  type FormEvent,
  type InputHTMLAttributes,
  type ReactNode,
  type SelectHTMLAttributes,
  useEffect,
  useMemo,
  useRef,
  useState,
} from "react";
import { AnimatePresence, motion, useReducedMotion } from "framer-motion";
import { Link, useNavigate, useParams, useSearchParams } from "react-router-dom";
import {
  createMembershipPaymentCheckout,
  createMemberRenewalCheckout,
  fetchOrganizationDetail,
  joinOrganization,
  registerMember,
  searchMunicipalities,
  type MunicipalitySearchItem,
  type OrganizationDetail,
} from "../lib/api";
import {
  calculateCodiceFiscale,
  normalizeCodiceFiscale,
  validateCodiceFiscale,
} from "../lib/codiceFiscale";
import { FOREIGN_BIRTH_PLACES, findForeignBirthPlaceByCode } from "../lib/foreignBirthPlaces";
import { applySeo } from "../lib/seo";
import { publicUploadHint, validatePublicDocumentUpload } from "../lib/uploadValidation";
import Skeleton from "../components/ui/Skeleton";
import { EmailDomainReview, useEmailDomainReview } from "../components/ui/EmailDomainReview";
import AppleWalletButton, { appleWalletDownloadPath } from "../components/cards/AppleWalletButton";
import { useUnsavedChangesGuard } from "../components/ui/UnsavedChangesProvider";
import { AnnualEditionPattern } from "../components/theme/AnnualEditionBanner";
import PublicRenewal from "./PublicRenewal";

const MEMBER_PASSWORD_MIN_LENGTH = 8;

const STEPS = [
  { label: "Dati", title: "I tuoi dati" },
  { label: "Documenti", title: "Documenti e dichiarazioni" },
  { label: "Conferma", title: "Riepilogo e invio" },
] as const;

const fieldBaseClass =
  "theme-input mt-2 block w-full rounded-xl border px-4 py-3 text-base";
const fieldOkClass =
  fieldBaseClass;
const fieldErrClass =
  `${fieldBaseClass} !border-[var(--theme-danger)]`;
const labelClass = "block text-sm font-semibold text-[var(--theme-text)]";
const primaryActionClass =
  "btn-primary inline-flex items-center justify-center gap-2 px-6 py-3 text-base font-semibold";
const secondaryActionClass =
  "btn-secondary inline-flex items-center justify-center gap-2 px-5 py-3 text-base font-semibold";

const FIELD_LABELS: Record<string, string> = {
  nome: "Nome",
  cognome: "Cognome",
  dataNascita: "Data di nascita",
  sesso: "Sesso",
  comuneNascita: "Luogo di nascita",
  codiceFiscale: "Codice fiscale",
  email: "Indirizzo email",
  telefono: "Numero di telefono",
  modalitaPagamento: "Modalità di pagamento",
  password: "Password",
  documentoIdentita: "Documento di identità",
  privacy: "Informativa privacy",
  statuto: "Statuto dell'associazione",
};

type FormData = {
  membershipType: "annual" | "temporary";
  nome: string;
  cognome: string;
  dataNascita: string;
  sesso: "" | "M" | "F";
  statoEsteroNascita: boolean;
  comuneNascita: string;
  comuneNascitaCode: string;
  codiceFiscale: string;
  email: string;
  telefono: string;
  modalitaPagamento: "" | "CASH" | "BONIFICO";
  password: string;
  documentoIdentita: File | null;
  privacy: boolean;
  marketingEmailConsent: boolean;
  statuto: boolean;
};

const initial: FormData = {
  membershipType: "annual",
  nome: "",
  cognome: "",
  dataNascita: "",
  sesso: "",
  statoEsteroNascita: false,
  comuneNascita: "",
  comuneNascitaCode: "",
  codiceFiscale: "",
  email: "",
  telefono: "",
  modalitaPagamento: "",
  password: "",
  documentoIdentita: null,
  privacy: false,
  marketingEmailConsent: false,
  statuto: false,
};

const serializeMembershipForm = (value: FormData) =>
  JSON.stringify({
    ...value,
    documentoIdentita: value.documentoIdentita
      ? {
          name: value.documentoIdentita.name,
          size: value.documentoIdentita.size,
          lastModified: value.documentoIdentita.lastModified,
        }
      : null,
  });

function validateStep1(
  f: FormData,
  requireOnlinePayment: boolean,
  cashOnlySignupPayment: boolean,
  adultsOnlyEnabled: boolean,
  requirePassword: boolean,
): Record<string, string> {
  const e: Record<string, string> = {};
  if (!f.nome.trim()) e.nome = "Il campo nome è obbligatorio.";
  if (!f.cognome.trim()) e.cognome = "Il campo cognome è obbligatorio.";
  if (!f.dataNascita) e.dataNascita = "Inserisci la data di nascita.";
  else if (adultsOnlyEnabled && !isAtLeast18YearsOld(f.dataNascita)) {
    e.dataNascita = "Per questa associazione l'iscrizione è consentita solo ai maggiori di 18 anni.";
  }
  if (!f.sesso) e.sesso = "Seleziona il sesso.";
  if (f.statoEsteroNascita) {
    if (!/^Z(?!000)\d{3}$/.test(f.comuneNascitaCode)) {
      e.comuneNascita = "Seleziona lo stato estero di nascita.";
    }
  } else if (!f.comuneNascita.trim()) {
    e.comuneNascita = "Il comune di nascita è obbligatorio.";
  } else if (!f.comuneNascitaCode) {
    e.comuneNascita = "Seleziona un comune valido dall'elenco.";
  }
  if (!f.codiceFiscale.trim()) {
    e.codiceFiscale = "Il codice fiscale è obbligatorio.";
  } else if (
    !validateCodiceFiscale({
      fiscalCode: f.codiceFiscale,
      firstName: f.nome,
      lastName: f.cognome,
      birthDate: f.dataNascita,
      gender: f.sesso,
      birthPlaceCode: f.comuneNascitaCode,
    }).isFormallyValid
  ) {
    e.codiceFiscale = "Il codice fiscale non è valido. Verifica formato e checksum.";
  }
  if (!f.email.trim()) {
    e.email = "L'indirizzo email è obbligatorio.";
  } else if (!/^[^\s@]+@[^\s@]+\.[^\s@]+$/.test(f.email)) {
    e.email = "L'indirizzo email non sembra valido.";
  }
  if (!f.telefono.trim()) e.telefono = "Il numero di telefono è obbligatorio.";
  if (!requireOnlinePayment && !cashOnlySignupPayment && !f.modalitaPagamento) {
    e.modalitaPagamento = "Seleziona la modalità di pagamento.";
  }
  if (requirePassword && f.password.length < MEMBER_PASSWORD_MIN_LENGTH) {
    e.password = `La password deve avere almeno ${MEMBER_PASSWORD_MIN_LENGTH} caratteri.`;
  }
  return e;
}

function validateStep2(
  f: FormData,
  hasStatute: boolean,
  requireMembershipDocument: boolean,
): Record<string, string> {
  const e: Record<string, string> = {};
  if (requireMembershipDocument && !f.documentoIdentita) {
    e.documentoIdentita = "Carica il documento di identità per procedere.";
  }
  if (!f.privacy) {
    e.privacy = "È necessario dichiarare di aver letto l'informativa privacy per procedere.";
  }
  if (hasStatute && !f.statuto) {
    e.statuto = "È necessario accettare lo statuto dell'associazione per procedere.";
  }
  return e;
}

function formatDateDisplay(value: string): string {
  if (!value) return "-";
  const [year, month, day] = value.split("-");
  if (!year || !month || !day) return value;
  return `${day}/${month}/${year}`;
}

function getAdultBirthDateLimit(referenceDate = new Date()): string {
  const cutoff = new Date(referenceDate);
  cutoff.setHours(0, 0, 0, 0);
  cutoff.setFullYear(cutoff.getFullYear() - 18);
  return cutoff.toISOString().slice(0, 10);
}

function isAtLeast18YearsOld(value: string, referenceDate = new Date()): boolean {
  if (!value) return false;
  return value <= getAdultBirthDateLimit(referenceDate);
}

function iconFor(path: string, className = "h-5 w-5") {
  return (
    <svg
      className={className}
      viewBox="0 0 24 24"
      fill="none"
      stroke="currentColor"
      strokeWidth={1.8}
      strokeLinecap="round"
      strokeLinejoin="round"
      aria-hidden="true"
    >
      <path d={path} />
    </svg>
  );
}

type StepIndicatorProps = {
  current: number;
  progress: number;
  shouldReduceMotion: boolean;
  onStepSelect?: (stepNumber: number) => void;
};

const StepIndicator = ({ current, progress, shouldReduceMotion, onStepSelect }: StepIndicatorProps) => (
  <nav className="mx-auto max-w-3xl" aria-label="Avanzamento iscrizione">
    <p className="sr-only" aria-live="polite">
      Passaggio {current} di {STEPS.length}: {STEPS[current - 1].title}
    </p>
    <div className="relative px-2 pt-2">
      <div
        className="absolute left-[16.66%] right-[16.66%] top-7 h-[3px] rounded-full bg-[var(--theme-border)] sm:top-8"
        aria-hidden="true"
      />
      <motion.div
        className="absolute left-[16.66%] top-7 h-[3px] rounded-full bg-[var(--theme-brand)] sm:top-8"
        initial={false}
        animate={{ width: `calc((66.68%) * ${progress / 100})` }}
        transition={shouldReduceMotion ? { duration: 0.01 } : { duration: 0.45, ease: [0.22, 1, 0.36, 1] }}
        aria-hidden="true"
      />
      <ol className="grid grid-cols-3 gap-3">
        {STEPS.map((stepItem, index) => {
          const number = index + 1;
          const completed = number < current;
          const active = number === current;
          const canNavigate = completed && Boolean(onStepSelect);

          const circleContent = (
            <motion.div
              initial={false}
              animate={{
                scale: active && !shouldReduceMotion ? 1.03 : 1,
              }}
              transition={shouldReduceMotion ? { duration: 0.01 } : { duration: 0.24, ease: [0.22, 1, 0.36, 1] }}
              className={`relative z-10 flex h-12 w-12 items-center justify-center rounded-full border-2 text-base font-semibold transition-colors sm:h-14 sm:w-14 sm:text-lg ${
                completed
                  ? "border-[var(--theme-brand)] bg-[var(--theme-brand)] text-[var(--theme-on-brand)]"
                  : active
                    ? "border-[var(--theme-brand)] bg-[var(--theme-surface-solid)] text-[var(--theme-brand)] ring-4 ring-brand/15"
                    : "border-[var(--theme-border)] bg-[var(--theme-surface-solid)] text-[var(--theme-text-soft)]"
              }`}
            >
              <AnimatePresence mode="wait" initial={false}>
                {completed ? (
                  <motion.span
                    key="check"
                    initial={shouldReduceMotion ? false : { opacity: 0, scale: 0.6 }}
                    animate={shouldReduceMotion ? { opacity: 1 } : { opacity: 1, scale: 1 }}
                    exit={shouldReduceMotion ? { opacity: 0 } : { opacity: 0, scale: 0.7 }}
                  >
                    {iconFor("m5 13 4 4L19 7", "h-6 w-6")}
                  </motion.span>
                ) : (
                  <motion.span
                    key={`step-${number}`}
                    initial={shouldReduceMotion ? false : { opacity: 0, y: 6 }}
                    animate={shouldReduceMotion ? { opacity: 1 } : { opacity: 1, y: 0 }}
                    exit={shouldReduceMotion ? { opacity: 0 } : { opacity: 0, y: -6 }}
                  >
                    {number}
                  </motion.span>
                )}
              </AnimatePresence>
            </motion.div>
          );

          const labelContent = (
            <p
              className={`mt-3 text-xs font-semibold sm:mt-4 sm:text-sm md:text-base ${
                active
                  ? "text-[var(--theme-brand)]"
                  : completed
                    ? "text-[var(--theme-text)]"
                    : "text-[var(--theme-text-soft)]"
              }`}
            >
              {stepItem.label}
            </p>
          );

          return (
            <li
              key={stepItem.label}
              className="flex flex-col items-center text-center"
              aria-current={active ? "step" : undefined}
            >
              {canNavigate ? (
                <button
                  type="button"
                  onClick={() => onStepSelect?.(number)}
                  className="group flex flex-col items-center rounded-xl p-1 focus:outline-none focus-visible:ring-2 focus-visible:ring-[var(--theme-brand)]"
                  aria-label={`Torna al passaggio ${number}: ${stepItem.label}`}
                >
                  {circleContent}
                  {labelContent}
                </button>
              ) : (
                <>
                  {circleContent}
                  {labelContent}
                </>
              )}
            </li>
          );
        })}
      </ol>
    </div>
  </nav>
);

type CardHeaderProps = {
  iconPath: string;
  title: string;
  description: string;
  rightSlot?: ReactNode;
};

const CardHeader = ({ iconPath, title, description, rightSlot }: CardHeaderProps) => (
  <div className="flex flex-col gap-4 sm:flex-row sm:items-start sm:justify-between">
    <div className="flex items-start gap-4">
      <div className="flex h-14 w-14 shrink-0 items-center justify-center rounded-2xl bg-[var(--theme-surface-2)] text-[var(--theme-brand)]">
        {iconFor(iconPath, "h-7 w-7")}
      </div>
      <div>
        <h2 className="text-xl font-semibold tracking-tight text-[var(--theme-text)] sm:text-2xl">{title}</h2>
        <p className="mt-1 text-base leading-7 text-[var(--theme-text-muted)]">{description}</p>
      </div>
    </div>
    {rightSlot}
  </div>
);

type TextFieldProps = {
  id: keyof FormData | string;
  label: string;
  error?: string;
  hint?: string;
  hintTone?: "muted" | "warning";
  inputClassName?: string;
} & Omit<InputHTMLAttributes<HTMLInputElement>, "id">;

const TextField = ({
  id,
  label,
  error,
  hint,
  hintTone = "muted",
  inputClassName = "",
  "aria-describedby": describedBy,
  ...props
}: TextFieldProps) => {
  const messageId = `${id}-message`;
  const hasMessage = Boolean(error || hint);
  const description = [hasMessage ? messageId : undefined, describedBy].filter(Boolean).join(" ");

  return (
    <div>
      <label htmlFor={id} className={labelClass}>
        {label}
      </label>
      <input
        id={id}
        className={`${error ? fieldErrClass : fieldOkClass} ${inputClassName}`.trim()}
        {...props}
        aria-invalid={error ? true : undefined}
        aria-describedby={description || undefined}
      />
      <FieldMessage
        id={hasMessage ? messageId : undefined}
        message={error || hint}
        tone={error ? "error" : hintTone}
      />
    </div>
  );
};

type SelectFieldProps = {
  id: keyof FormData | string;
  label: string;
  error?: string;
  hint?: string;
  children: ReactNode;
} & Omit<SelectHTMLAttributes<HTMLSelectElement>, "id" | "children">;

const SelectField = ({ id, label, error, hint, children, ...props }: SelectFieldProps) => {
  const messageId = `${id}-message`;
  const hasMessage = Boolean(error || hint);

  return (
    <div>
      <label htmlFor={id} className={labelClass}>
        {label}
      </label>
      <div className="relative">
        <select
          id={id}
          className={`${error ? fieldErrClass : fieldOkClass} appearance-none pr-14`}
          {...props}
          aria-invalid={error ? true : undefined}
          aria-describedby={hasMessage ? messageId : undefined}
        >
          {children}
        </select>
        <div className="pointer-events-none absolute inset-y-0 right-5 flex items-center text-[var(--theme-text-soft)]">
          {iconFor("m6 9 6 6 6-6", "h-5 w-5")}
        </div>
      </div>
      <FieldMessage
        id={hasMessage ? messageId : undefined}
        message={error || hint}
        tone={error ? "error" : "muted"}
      />
    </div>
  );
};

type FieldMessageProps = {
  id?: string;
  message?: string;
  tone: "muted" | "warning" | "error";
};

const FieldMessage = ({ id, message, tone }: FieldMessageProps) => {
  if (!message) return null;

  const toneClass =
    tone === "error"
      ? "text-rose-600"
      : tone === "warning"
        ? "text-amber-600"
        : "text-[var(--theme-text-muted)]";

  return (
    <p
      id={id}
      className={`mt-2 text-sm leading-6 ${toneClass}`}
    >
      {message}
    </p>
  );
};

type CheckboxCardProps = {
  id: string;
  checked: boolean;
  error?: string;
  label: string;
  description: ReactNode;
  onChange: (event: ChangeEvent<HTMLInputElement>) => void;
};

const CheckboxCard = ({ id, checked, error, label, description, onChange }: CheckboxCardProps) => (
  <div
    onClick={(event) => {
      const target = event.target as HTMLElement | null;
      if (!target || target.closest("a, button, input, label")) return;
      document.getElementById(id)?.click();
    }}
    className={`block cursor-pointer rounded-2xl border px-5 py-5 transition md:px-7 ${
      error
        ? "border-rose-200 bg-rose-50/40"
        : checked
          ? "border-[var(--theme-brand)] bg-[var(--theme-surface-2)]"
          : "border-[var(--theme-border)] bg-[var(--theme-surface-solid)] hover:border-[var(--theme-brand)] hover:bg-[var(--theme-surface-2)]"
    }`}
  >
    <div className="flex items-start gap-4">
      <label
        htmlFor={id}
        className="flex h-11 w-11 shrink-0 cursor-pointer items-center justify-center rounded-xl"
      >
        <input
          id={id}
          className="h-6 w-6 rounded-md border-2 border-[var(--theme-border-strong)] text-[var(--theme-brand)] focus:ring-[var(--theme-focus)]"
          type="checkbox"
          checked={checked}
          onChange={onChange}
          aria-invalid={error ? true : undefined}
          aria-describedby={error ? `${id}-message` : undefined}
        />
      </label>
      <div className="min-w-0">
        <label htmlFor={id} className="cursor-pointer text-lg font-semibold text-[var(--theme-text)]">
          {label}
        </label>
        <div className="mt-2 text-base leading-7 text-[var(--theme-text-muted)]">{description}</div>
      </div>
    </div>
    {error ? <FieldMessage id={`${id}-message`} message={error} tone="error" /> : null}
  </div>
);

type SummaryItemProps = {
  label: string;
  value: string;
  muted?: boolean;
};

const SummaryItem = ({ label, value, muted = false }: SummaryItemProps) => (
  <div className="min-w-0 border-b border-[var(--theme-border)] pb-4 last:border-b-0 last:pb-0">
    <dt className="text-xs font-semibold uppercase tracking-wider text-[var(--theme-text-soft)]">{label}</dt>
    <dd className={`mt-1.5 break-words text-base font-semibold tracking-tight [overflow-wrap:anywhere] sm:text-lg ${muted ? "text-[var(--theme-text-soft)]" : "text-[var(--theme-text)]"}`}>
      {value}
    </dd>
  </div>
);

const Iscrizione = () => {
  const { slug } = useParams<{ slug: string }>();
  const navigate = useNavigate();
  const [searchParams] = useSearchParams();
  const [renewalMode, setRenewalMode] = useState(searchParams.get("rinnovo") === "1");
  const [renewalLinkRequested, setRenewalLinkRequested] = useState(false);
  const shouldReduceMotion = useReducedMotion() ?? false;

  const [org, setOrg] = useState<OrganizationDetail | null>(null);
  const [orgLoading, setOrgLoading] = useState(true);
  const [orgError, setOrgError] = useState("");

  const [step, setStep] = useState(1);
  const [stepDirection, setStepDirection] = useState<1 | -1>(1);
  const [form, setForm] = useState<FormData>(initial);
  const emailReview = useEmailDomainReview(form.email, "email");
  const [errors, setErrors] = useState<Record<string, string>>({});
  const [submitted, setSubmitted] = useState(false);
  const [submittedAppleWalletUrl, setSubmittedAppleWalletUrl] = useState<string | null>(null);
  const [submittedCardPageUrl, setSubmittedCardPageUrl] = useState<string | null>(null);
  const [accountConfirmationRequired, setAccountConfirmationRequired] = useState(false);
  const [signupWithEmail, setSignupWithEmail] = useState(false);
  const [submitting, setSubmitting] = useState(false);
  const [submitError, setSubmitError] = useState("");
  const [confirmReady, setConfirmReady] = useState(step !== STEPS.length);
  const [userEditedCF, setUserEditedCF] = useState(false);
  const [municipalitySuggestions, setMunicipalitySuggestions] = useState<MunicipalitySearchItem[]>([]);
  const [municipalityLoading, setMunicipalityLoading] = useState(false);
  const [municipalityLookupError, setMunicipalityLookupError] = useState("");
  const [showMunicipalitySuggestions, setShowMunicipalitySuggestions] = useState(false);
  const [showPassword, setShowPassword] = useState(false);
  const [isDraggingDoc, setIsDraggingDoc] = useState(false);
  const errorSummaryRef = useRef<HTMLDivElement | null>(null);
  const stepHeadingRef = useRef<HTMLHeadingElement | null>(null);
  const previousStepRef = useRef(step);

  const hasUnsavedMembershipChanges = useMemo(
    () => !renewalMode && !submitted && !submitting && serializeMembershipForm(form) !== serializeMembershipForm(initial),
    [form, submitted, submitting, renewalMode],
  );

  useUnsavedChangesGuard({
    when: hasUnsavedMembershipChanges,
    title: "Iscrizione non inviata",
    message: "Hai compilato dati dell'iscrizione che non sono ancora stati inviati. Se esci ora, li perderai.",
  });

  useEffect(() => {
    if (!slug) return;
    setOrgLoading(true);
    fetchOrganizationDetail(slug)
      .then(setOrg)
      .catch(() => setOrgError("Associazione non trovata."))
      .finally(() => setOrgLoading(false));
  }, [slug]);

  useEffect(() => {
    if (!org) return;
    applySeo({
      title: `Iscriviti ora a ${org.name}`,
      description: `Tesseramento online ${org.name}`,
      canonicalPath: `/associazioni/${slug}/iscrizione`,
      imagePath: org.logo_url || "/logo.jpg",
      appendSiteName: false,
      noindex: true,
    });
  }, [org, slug]);

  useEffect(() => {
    if (Object.keys(errors).length === 0) return;
    const frameId = window.requestAnimationFrame(() => errorSummaryRef.current?.focus());
    return () => window.cancelAnimationFrame(frameId);
  }, [errors]);

  useEffect(() => {
    if (previousStepRef.current === step) return;
    previousStepRef.current = step;
    const frameId = window.requestAnimationFrame(() => stepHeadingRef.current?.focus());
    return () => window.cancelAnimationFrame(frameId);
  }, [step]);

  useEffect(() => {
    if (step !== STEPS.length) {
      setConfirmReady(true);
      return;
    }

    setConfirmReady(false);
    const timeoutId = window.setTimeout(() => {
      setConfirmReady(true);
    }, shouldReduceMotion ? 80 : 320);

    return () => window.clearTimeout(timeoutId);
  }, [shouldReduceMotion, step]);

  useEffect(() => {
    if (form.statoEsteroNascita) {
      setMunicipalitySuggestions([]);
      setMunicipalityLoading(false);
      setMunicipalityLookupError("");
      return;
    }

    const query = form.comuneNascita.trim();
    if (query.length < 2 || form.comuneNascitaCode) {
      setMunicipalitySuggestions([]);
      setMunicipalityLoading(false);
      return;
    }

    let cancelled = false;
    setMunicipalityLoading(true);
    setMunicipalityLookupError("");
    const timeoutId = window.setTimeout(() => {
      searchMunicipalities(query)
        .then((items) => {
          if (cancelled) return;
          setMunicipalitySuggestions(items);
        })
        .catch(() => {
          if (cancelled) return;
          setMunicipalitySuggestions([]);
          setMunicipalityLookupError("Ricerca comuni temporaneamente non disponibile.");
        })
        .finally(() => {
          if (!cancelled) {
            setMunicipalityLoading(false);
          }
        });
    }, 250);

    return () => {
      cancelled = true;
      window.clearTimeout(timeoutId);
    };
  }, [form.comuneNascita, form.comuneNascitaCode, form.statoEsteroNascita]);

  useEffect(() => {
    if (
      userEditedCF ||
      !form.nome.trim() ||
      !form.cognome.trim() ||
      !form.dataNascita ||
      !form.sesso ||
      !form.comuneNascitaCode
    ) {
      return;
    }

    const timeoutId = window.setTimeout(() => {
      try {
        const calculated = calculateCodiceFiscale({
          firstName: form.nome,
          lastName: form.cognome,
          birthDate: form.dataNascita,
          gender: form.sesso as "M" | "F",
          birthPlaceCode: form.comuneNascitaCode,
        });
        setForm((prev) => (
          prev.codiceFiscale === calculated
            ? prev
            : { ...prev, codiceFiscale: calculated }
        ));
      } catch {
        // Ignore intermediate invalid states while typing.
      }
    }, 300);

    return () => window.clearTimeout(timeoutId);
  }, [
    form.cognome,
    form.comuneNascitaCode,
    form.dataNascita,
    form.nome,
    form.sesso,
    userEditedCF,
  ]);

  const associationName = org?.name ?? "questa associazione";
  const membershipDocumentRequired = Boolean(org?.require_membership_document);
  const adultsOnlyBannerEnabled = Boolean(org?.adults_only_banner_enabled);
  const adultBirthDateLimit = getAdultBirthDateLimit();
  const membershipPaymentConfig = org?.membership_payment;
  const membershipConfig = org?.membership_config;
  const customMembershipTypesEnabled = Boolean(membershipConfig?.custom_types_enabled);
  const membershipPaymentRequired = Boolean(membershipPaymentConfig?.required);
  const cashOnlySignupPayment = Boolean(org?.cash_only_signup_payment);
  const membershipPaymentAmount = membershipPaymentConfig?.amount ?? null;
  const membershipPaymentCurrency = membershipPaymentConfig?.currency ?? "EUR";
  const membershipPaymentLabel = membershipPaymentConfig?.label || "Quota associativa";
  const membershipPaymentButtonLabel =
    membershipPaymentConfig?.button_label || "Paga con carta";
  const selectedMembershipType = form.membershipType;
  const selectedMembershipTypeLabel =
    selectedMembershipType === "temporary" ? "Tessera temporanea" : "Tessera annuale";
  const selectedMembershipFee =
    selectedMembershipType === "temporary"
      ? membershipConfig?.temporary_fee_amount ?? membershipPaymentConfig?.temporary_amount ?? null
      : membershipConfig?.annual_fee_amount ?? membershipPaymentAmount;
  const temporaryDurationLabel = membershipConfig?.temporary_duration_label ?? "1 giorno";
  const fiscalCodeValidation = validateCodiceFiscale({
    fiscalCode: form.codiceFiscale,
    firstName: form.nome,
    lastName: form.cognome,
    birthDate: form.dataNascita,
    gender: form.sesso,
    birthPlaceCode: form.comuneNascitaCode,
  });
  const liveFiscalCodeError =
    form.codiceFiscale.trim() && !fiscalCodeValidation.isFormallyValid
      ? "Il codice fiscale non è valido. Verifica formato e checksum."
      : "";
  const fiscalCodeWarning =
    form.codiceFiscale.trim() &&
    fiscalCodeValidation.isFormallyValid &&
    fiscalCodeValidation.matchesExpected === false
      ? "Il codice fiscale inserito non coincide con quello calcolato dai dati anagrafici. Puoi correggerlo manualmente se necessario."
      : "";
  const liveAdultsOnlyBirthDateError =
    adultsOnlyBannerEnabled &&
    form.dataNascita &&
    !isAtLeast18YearsOld(form.dataNascita)
      ? "Per questa associazione l'iscrizione è consentita solo ai maggiori di 18 anni."
      : "";

  const updateField = (field: keyof FormData, value: string | boolean | File | null) => {
    setForm((prev) => ({ ...prev, [field]: value }));
    if (errors[field]) {
      setErrors((prev) => {
        const next = { ...prev };
        delete next[field];
        return next;
      });
    }
  };

  const fieldError = (field: string) => {
    if (field === "codiceFiscale") {
      return errors.codiceFiscale || liveFiscalCodeError;
    }
    return errors[field];
  };

  const scrollToTop = () => {
    window.scrollTo({
      top: 0,
      behavior: shouldReduceMotion ? "auto" : "smooth",
    });
  };

  const moveToStep = (nextStep: number, direction: 1 | -1) => {
    setStepDirection(direction);
    setStep(nextStep);
    scrollToTop();
  };

  const handleText =
    (field: keyof FormData) =>
    (event: ChangeEvent<HTMLInputElement>) =>
      updateField(field, event.target.value);

  const applyIdentityFile = (file: File | null, resetInput?: () => void) => {
    if (!file) {
      updateField("documentoIdentita", null);
      return;
    }

    const validationError = validatePublicDocumentUpload(file);
    if (validationError) {
      resetInput?.();
      updateField("documentoIdentita", null);
      setErrors((prev) => ({ ...prev, documentoIdentita: validationError }));
      return;
    }

    updateField("documentoIdentita", file);
  };

  const handleFile = (event: ChangeEvent<HTMLInputElement>) => {
    const file = event.target.files?.[0] ?? null;
    applyIdentityFile(file, () => {
      event.target.value = "";
    });
  };

  const handleDropFile = (event: DragEvent<HTMLLabelElement>) => {
    event.preventDefault();
    event.stopPropagation();
    setIsDraggingDoc(false);
    const file = event.dataTransfer.files?.[0] ?? null;
    applyIdentityFile(file);
  };

  const handleCheck =
    (field: "privacy" | "marketingEmailConsent" | "statuto") =>
    (event: ChangeEvent<HTMLInputElement>) =>
      updateField(field, event.target.checked);

  const handleGenderChange = (event: ChangeEvent<HTMLSelectElement>) =>
    updateField("sesso", event.target.value as "" | "M" | "F");

  const handleForeignBirthPlaceChange = (event: ChangeEvent<HTMLInputElement>) => {
    const checked = event.target.checked;
    setForm((prev) => ({
      ...prev,
      statoEsteroNascita: checked,
      comuneNascita: "",
      comuneNascitaCode: "",
    }));
    setShowMunicipalitySuggestions(false);
    setMunicipalityLookupError("");
    setMunicipalitySuggestions([]);
    if (errors.comuneNascita) {
      setErrors((prev) => {
        const next = { ...prev };
        delete next.comuneNascita;
        return next;
      });
    }
  };

  const handleForeignBirthCountryChange = (event: ChangeEvent<HTMLSelectElement>) => {
    const code = event.target.value;
    const country = findForeignBirthPlaceByCode(code);
    setForm((prev) => ({
      ...prev,
      comuneNascita: country?.name || "",
      comuneNascitaCode: country?.code || "",
    }));
    if (errors.comuneNascita) {
      setErrors((prev) => {
        const next = { ...prev };
        delete next.comuneNascita;
        return next;
      });
    }
  };

  const handleBirthPlaceChange = (event: ChangeEvent<HTMLInputElement>) => {
    const value = event.target.value;
    if (form.statoEsteroNascita) return;
    setShowMunicipalitySuggestions(true);
    setMunicipalityLookupError("");
    setForm((prev) => ({
      ...prev,
      comuneNascita: value,
      comuneNascitaCode: "",
    }));
    if (errors.comuneNascita) {
      setErrors((prev) => {
        const next = { ...prev };
        delete next.comuneNascita;
        return next;
      });
    }
  };

  const handleFiscalCodeChange = (event: ChangeEvent<HTMLInputElement>) => {
    const nextValue = normalizeCodiceFiscale(event.target.value).slice(0, 16);
    setUserEditedCF(nextValue.length > 0);
    updateField("codiceFiscale", nextValue);
    if (!nextValue) {
      setUserEditedCF(false);
    }
  };

  const selectMunicipality = (item: MunicipalitySearchItem) => {
    setForm((prev) => ({
      ...prev,
      comuneNascita: item.name,
      comuneNascitaCode: item.code,
    }));
    setShowMunicipalitySuggestions(false);
    setMunicipalityLookupError("");
    setMunicipalitySuggestions([]);
    if (errors.comuneNascita) {
      setErrors((prev) => {
        const next = { ...prev };
        delete next.comuneNascita;
        return next;
      });
    }
  };

  const goNext = () => {
    let newErrors: Record<string, string> = {};
    if (step === 1) {
      newErrors = validateStep1(
        form,
        membershipPaymentRequired,
        cashOnlySignupPayment,
        adultsOnlyBannerEnabled,
        !signupWithEmail,
      );
    } else if (step === 2) {
      newErrors = validateStep2(form, Boolean(org?.has_statute), membershipDocumentRequired);
    }

    if (Object.keys(newErrors).length > 0) {
      setErrors(newErrors);
      return;
    }

    setErrors({});
    if (step === 1 && !emailReview.requireConfirmation()) return;
    moveToStep(Math.min(step + 1, STEPS.length), 1);
  };

  const goBack = () => {
    setErrors({});
    moveToStep(Math.max(step - 1, 1), -1);
  };

  const submitMembership = async () => {
    if (submitting) return;

    if (membershipDocumentRequired && !form.documentoIdentita) {
      setErrors((prev) => ({
        ...prev,
        documentoIdentita: "Carica il documento di identità per completare l'iscrizione.",
      }));
      setSubmitError("Completa il caricamento del documento richiesto per inviare la richiesta.");
      moveToStep(2, -1);
      return;
    }

    if (
      !membershipPaymentRequired
      && !cashOnlySignupPayment
      && !form.modalitaPagamento
    ) {
      setSubmitError("Seleziona la modalità di pagamento.");
      return;
    }

    setSubmitError("");
    setSubmitting(true);
    try {
      if (membershipPaymentRequired) {
        const checkout = await createMembershipPaymentCheckout(slug!, {
          first_name: form.nome,
          last_name: form.cognome,
          birth_date: form.dataNascita,
          birth_place: form.comuneNascita,
          birth_place_code: form.comuneNascitaCode,
          birth_place_foreign: form.statoEsteroNascita,
          gender: form.sesso as "M" | "F",
          email: form.email,
          phone: form.telefono,
          fiscal_code: normalizeCodiceFiscale(form.codiceFiscale),
          password: form.password,
          accept_statute: form.statuto,
          accepted_statute_version: org?.has_statute ? org.statute_version || null : null,
          accept_privacy: form.privacy,
          marketing_email_consent: form.marketingEmailConsent,
          membership_type: form.membershipType,
          id_document: form.documentoIdentita,
        });
        if ("status" in checkout) {
          if (checkout.status === "renewal_verification_required") {
            setRenewalLinkRequested(true);
            setRenewalMode(true);
            return;
          }
          if (checkout.checkout_required) {
            const renewalCheckout = await createMemberRenewalCheckout(checkout.term.id);
            window.location.assign(renewalCheckout.hosted_checkout_url);
          } else {
            setSubmitted(true);
            navigate("/dashboard");
          }
          return;
        }
        window.location.assign(checkout.hosted_checkout_url);
        return;
      }

      const joinResult = await joinOrganization(slug!, {
        first_name: form.nome,
        last_name: form.cognome,
        birth_date: form.dataNascita,
        birth_place: form.comuneNascita,
        birth_place_code: form.comuneNascitaCode,
        birth_place_foreign: form.statoEsteroNascita,
        gender: form.sesso as "M" | "F",
        email: form.email,
        phone: form.telefono,
        fiscal_code: normalizeCodiceFiscale(form.codiceFiscale),
        accept_statute: form.statuto,
        accepted_statute_version: org?.has_statute ? org.statute_version || null : null,
        accept_privacy: form.privacy,
        marketing_email_consent: form.marketingEmailConsent,
        password: form.password,
        payment_method: (
          cashOnlySignupPayment ? "CASH" : form.modalitaPagamento
        ) as "CASH" | "BONIFICO",
        membership_type: form.membershipType,
        id_document: form.documentoIdentita,
      });

      if (joinResult.status === "renewal_verification_required") {
        setRenewalLinkRequested(true);
        setRenewalMode(true);
        return;
      }
      if (joinResult.status === "renewal_requested") {
        if (joinResult.checkout_required && joinResult.term) {
          const checkout = await createMemberRenewalCheckout(joinResult.term.id);
          window.location.assign(checkout.hosted_checkout_url);
        } else {
          setSubmitted(true);
          navigate("/dashboard");
        }
        return;
      }

      const appleWalletUrl = appleWalletDownloadPath(joinResult.card_wallet_apple_url);
      if (!joinResult.active_card_page_url) {
        setSubmittedAppleWalletUrl(appleWalletUrl);
        setSubmitted(true);
      }

      let authenticated = false;
      try {
        const registrationResult = await registerMember({
          email: form.email,
          password: form.password,
          first_name: form.nome,
          last_name: form.cognome,
          phone: form.telefono,
          fiscal_code: normalizeCodiceFiscale(form.codiceFiscale),
          org_slug: slug!,
        });
        if (registrationResult.email_confirmation_required) {
          setAccountConfirmationRequired(true);
          setSubmittedAppleWalletUrl(appleWalletUrl);
          setSubmittedCardPageUrl(joinResult.active_card_page_url ?? null);
          setSubmitted(true);
          return;
        }
        authenticated = Boolean(registrationResult.authenticated);
      } catch {
        console.warn("Credential setup failed after signup save");
      }

      if (joinResult.active_card_page_url) {
        window.location.assign(joinResult.active_card_page_url);
        return;
      }

      if (authenticated && !appleWalletUrl) {
        setTimeout(() => navigate("/dashboard"), 3000);
      }
    } catch (err) {
      const message = err instanceof Error ? err.message : "Errore sconosciuto";
      setSubmitError(message);
    } finally {
      setSubmitting(false);
    }
  };

  const handleSubmit = (event: FormEvent) => {
    event.preventDefault();
    if (step !== STEPS.length || !confirmReady) return;
    void submitMembership();
  };

  const progress = ((step - 1) / (STEPS.length - 1)) * 100;
  const hasErrors = Object.keys(errors).length > 0;
  const paymentMethodLabel =
    membershipPaymentRequired
      ? membershipPaymentButtonLabel
      : cashOnlySignupPayment
        ? "Contanti"
      : form.modalitaPagamento === "CASH"
      ? "Contanti"
      : form.modalitaPagamento === "BONIFICO"
        ? "Bonifico"
        : "-";
  const genderLabel =
    form.sesso === "M"
      ? "Maschile"
      : form.sesso === "F"
        ? "Femminile"
        : "-";
  const fullName = [form.nome, form.cognome].filter(Boolean).join(" ").trim() || "futuro socio";
  const birthPlaceHint = fieldError("comuneNascita")
    ? fieldError("comuneNascita")
    : form.statoEsteroNascita
      ? form.comuneNascitaCode
        ? `Codice Stato estero: ${form.comuneNascitaCode}`
        : "Seleziona lo Stato estero: il codice fiscale verrà calcolato con il relativo codice catastale."
    : municipalityLookupError
      ? municipalityLookupError
      : form.comuneNascitaCode
        ? `Codice catastale: ${form.comuneNascitaCode}`
        : "Seleziona il comune dalla lista per calcolare il codice fiscale.";

  const panelVariants = {
    enter: (direction: 1 | -1) =>
      shouldReduceMotion
        ? { opacity: 0 }
        : { opacity: 0, x: direction > 0 ? 40 : -40, y: 8, scale: 0.99 },
    center: { opacity: 1, x: 0, y: 0, scale: 1 },
    exit: (direction: 1 | -1) =>
      shouldReduceMotion
        ? { opacity: 0 }
        : { opacity: 0, x: direction > 0 ? -28 : 28, y: -4, scale: 0.995 },
  };
  const panelTransition = shouldReduceMotion
    ? { duration: 0.01 }
    : { duration: 0.3, ease: [0.22, 1, 0.36, 1] };

  if (orgLoading) {
    return (
      <section className="signup-wizard-shell py-10 sm:py-16 md:py-20" data-reveal="fade-up">
        <div className="container-shell max-w-4xl">
          <div className="mx-auto max-w-3xl">
            <Skeleton className="mx-auto h-8 w-60" />
            <Skeleton className="mx-auto mt-4 h-5 w-full max-w-96" />
            <Skeleton className="mt-12 h-80 rounded-2xl" />
          </div>
        </div>
      </section>
    );
  }

  if (orgError || !org) {
    return (
      <section className="signup-wizard-shell py-10 sm:py-16 md:py-20" data-reveal="fade-up">
        <div className="container-shell">
          <div className="surface mx-auto max-w-2xl p-8">
            <h1 className="text-lg font-semibold text-[var(--theme-text)]">Associazione non trovata</h1>
            <p className="mt-3 text-sm leading-7 text-[var(--theme-text-muted)]">
              Il collegamento non è corretto oppure l'associazione non è disponibile.
            </p>
            <div className="mt-6">
              <Link className="btn-primary" to="/associazioni">
                Torna all'elenco
              </Link>
            </div>
          </div>
        </div>
      </section>
    );
  }

  if (renewalMode) {
    return <PublicRenewal key={slug} slug={slug!} associationName={associationName} email={form.email} linkRequested={renewalLinkRequested} onNewSignup={() => {
      setRenewalMode(false);
      setRenewalLinkRequested(false);
    }} />;
  }

  if (submitted) {
    return (
      <section className="signup-wizard-shell py-10 sm:py-16 md:py-20" data-reveal="fade-up">
        <div className="container-shell">
          <div className="signup-wizard-card surface mx-auto max-w-2xl px-8 py-10 text-center md:px-12 md:py-14">
            <div className="mx-auto flex h-24 w-24 items-center justify-center rounded-full bg-[var(--theme-surface-2)] text-[var(--theme-brand)] ring-8 ring-[var(--theme-surface-solid)]">
              {iconFor("m5 13 4 4L19 7", "h-11 w-11")}
            </div>
            <h1 className="mt-8 text-4xl font-semibold tracking-tight text-[var(--theme-text)]">
              Richiesta registrata
            </h1>
            <p className="mx-auto mt-4 max-w-xl text-lg leading-8 text-[var(--theme-text-muted)]">
              La richiesta di iscrizione a <span className="font-semibold text-[var(--theme-text)]">{associationName}</span> è stata inviata correttamente.
              {accountConfirmationRequired && " Controlla la tua email e apri il link ricevuto per aggiungere l’iscrizione al tuo account."}
            </p>
            <div className="mt-8 rounded-xl border border-[var(--theme-border)] bg-[var(--theme-surface-2)] px-6 py-5">
              <p className="text-sm leading-7 text-[var(--theme-text-muted)]">
                {submittedAppleWalletUrl || submittedCardPageUrl
                  ? "La tua tessera digitale è pronta."
                  : "La verifica dei dati e dei documenti avviene entro pochi giorni lavorativi."}
              </p>
              <AppleWalletButton href={submittedAppleWalletUrl} />
            </div>
            <div className="mt-10 flex flex-wrap justify-center gap-3">
              {submittedCardPageUrl ? <a className={primaryActionClass} href={submittedCardPageUrl}>Apri la tessera</a>
                : <Link className={primaryActionClass} to="/dashboard">Vai alla tua area</Link>}
              <Link className={secondaryActionClass} to="/associazioni">
                Torna alle associazioni
              </Link>
            </div>
          </div>
        </div>
      </section>
    );
  }

  return (
    <section className="signup-wizard-shell py-10 sm:py-16 md:py-20" data-reveal="fade-up">
      <div className="container-shell max-w-5xl">
        <div className="mx-auto max-w-5xl">
          <div className="mb-8 flex items-center justify-center gap-2 text-sm font-medium text-[var(--theme-text-soft)]">
            <Link className="transition hover:text-[var(--theme-text-muted)]" to={`/associazioni/${slug}`}>
              {associationName}
            </Link>
            <span>/</span>
            <span className="text-[var(--theme-text-muted)]">Iscrizione</span>
          </div>

          <header className="text-center">
            <h1 className="text-3xl font-semibold tracking-tight text-[var(--theme-text)] sm:text-4xl">
              Diventa socio
            </h1>
            <p className="mx-auto mt-4 max-w-3xl text-base leading-7 text-[var(--theme-text-muted)] sm:mt-5 sm:text-lg">
              Compila i dati, aggiungi i documenti e controlla il riepilogo prima di inviare.
            </p>
            <AnnualEditionPattern className="signup-annual-pattern" />
            {step === 1 && renewalLaunchAvailable() ? (
              <button type="button" className="btn-secondary mt-4" onClick={() => setRenewalMode(true)}>
                Già socio? Rinnova la tessera
              </button>
            ) : null}
          </header>

          {adultsOnlyBannerEnabled ? (
            <div className="signup-adults-only-banner mx-auto mt-8 max-w-3xl rounded-2xl border border-amber-200 bg-amber-50 px-5 py-5 text-left md:px-7 md:py-6">
              <div className="flex items-start gap-4">
                <div className="signup-adults-only-banner__icon flex h-12 w-12 shrink-0 items-center justify-center rounded-2xl bg-amber-100 text-amber-700">
                  {iconFor("M12 8.5h.01M11 12h1v4h1m-8 3.25h14a2.25 2.25 0 0 0 2.25-2.25v-10.5A2.25 2.25 0 0 0 19 4.25H5A2.25 2.25 0 0 0 2.75 6.5V17A2.25 2.25 0 0 0 5 19.25Z", "h-6 w-6")}
                </div>
                <div className="min-w-0">
                  <p className="signup-adults-only-banner__title text-lg font-semibold text-[var(--theme-text)]">Avviso importante</p>
                  <p className="signup-adults-only-banner__copy mt-2 text-base leading-7 text-[var(--theme-text-muted)]">
                    Iscrizione consentita solo ai maggiori di 18 anni.
                  </p>
                </div>
              </div>
            </div>
          ) : null}

          <div className="mt-9 sm:mt-12 md:mt-14">
            <StepIndicator
              current={step}
              progress={progress}
              shouldReduceMotion={shouldReduceMotion}
              onStepSelect={(targetStep) => {
                if (targetStep < step) {
                  setErrors({});
                  moveToStep(targetStep, -1);
                }
              }}
            />
          </div>

          <form className="mt-8 sm:mt-10 md:mt-14" onSubmit={handleSubmit}>
            <div className="space-y-4">
              {hasErrors ? (
                <div
                  ref={errorSummaryRef}
                  className="rounded-xl border border-rose-200 bg-rose-50/70 px-6 py-4 text-base text-rose-700 focus-visible:outline focus-visible:outline-2 focus-visible:outline-offset-2 focus-visible:outline-rose-500"
                  role="alert"
                  tabIndex={-1}
                  aria-labelledby="signup-error-summary-title"
                >
                  <p id="signup-error-summary-title" className="font-semibold">
                    Correggi i campi indicati per continuare:
                  </p>
                  <ul className="mt-2 list-disc space-y-1 pl-5 text-sm">
                    {Object.entries(errors).map(([field, message]) => (
                      <li key={field}>
                        <button
                          type="button"
                          className="min-h-11 rounded underline decoration-rose-300 underline-offset-2 hover:decoration-rose-600 focus-visible:outline focus-visible:outline-2 focus-visible:outline-offset-2 focus-visible:outline-rose-600"
                          onClick={() => document.getElementById(field)?.focus()}
                        >
                          {FIELD_LABELS[field] || field}: {message}
                        </button>
                      </li>
                    ))}
                  </ul>
                </div>
              ) : null}

              {submitError ? (
                <div
                  className="rounded-xl border border-rose-200 bg-rose-50/70 px-6 py-4 text-base text-rose-700"
                  role="alert"
                >
                  {submitError}
                </div>
              ) : null}
            </div>

            <h2 ref={stepHeadingRef} className="sr-only" tabIndex={-1}>
              Passaggio {step} di {STEPS.length}: {STEPS[step - 1].title}
            </h2>

            <AnimatePresence custom={stepDirection} initial={false} mode="wait">
              <motion.div
                key={step}
                custom={stepDirection}
                variants={panelVariants}
                initial="enter"
                animate="center"
                exit="exit"
                transition={panelTransition}
                className="mt-8 space-y-6"
              >
                {step === 1 ? (
                  <>
                    {customMembershipTypesEnabled ? (
                      <div className="signup-wizard-card surface px-6 py-7 md:px-10 md:py-10">
                        <CardHeader
                          iconPath="M4.5 12.75l6 6 9-13.5M4.5 6.75h15M4.5 17.25h9"
                          title="Scegli la tessera"
                          description="Seleziona il tipo di tessera prima di completare l'iscrizione. La durata della temporanea segue la regola generale impostata dall'associazione."
                        />

                        <div
                          className="mt-8 grid gap-4 md:grid-cols-2"
                          role="radiogroup"
                          aria-label="Tipo di tessera"
                        >
                          {[
                            {
                              value: "annual" as const,
                              title: "Tessera annuale",
                              description: "",
                              fee: membershipConfig?.annual_fee_amount ?? membershipPaymentAmount,
                              extra: null,
                            },
                            {
                              value: "temporary" as const,
                              title: "Tessera temporanea",
                              description: "Pensata per accessi brevi o occasionali.",
                              fee:
                                membershipConfig?.temporary_fee_amount ??
                                membershipPaymentConfig?.temporary_amount ??
                                null,
                              extra: `Durata: ${temporaryDurationLabel}`,
                            },
                          ].map((option) => {
                            const active = form.membershipType === option.value;
                            return (
                              <button
                                key={option.value}
                                type="button"
                                role="radio"
                                aria-checked={active}
                                onClick={() => updateField("membershipType", option.value)}
                                className={`rounded-2xl border px-6 py-6 text-left transition ${
                                  active
                                    ? "border-[var(--theme-brand)] bg-[var(--theme-surface-2)]"
                                    : "border-[var(--theme-border)] bg-[var(--theme-surface-solid)] hover:border-[var(--theme-brand)] hover:bg-[var(--theme-surface-2)]"
                                }`}
                              >
                                <div className="flex items-start justify-between gap-4">
                                  <div>
                                    <p className="text-lg font-semibold text-[var(--theme-text)]">{option.title}</p>
                                    {option.description ? (
                                      <p className="mt-2 text-sm leading-7 text-[var(--theme-text-muted)]">{option.description}</p>
                                    ) : null}
                                  </div>
                                  <span
                                    className={`mt-1 inline-flex h-6 w-6 items-center justify-center rounded-full border ${
                                      active
                                        ? "border-[var(--theme-brand)] bg-[var(--theme-brand)] text-[var(--theme-on-brand)]"
                                        : "border-[var(--theme-border-strong)] bg-[var(--theme-surface-solid)] text-transparent"
                                    }`}
                                  >
                                    {iconFor("m5 13 4 4L19 7", "h-4 w-4")}
                                  </span>
                                </div>
                                {option.fee != null || option.extra ? (
                                  <div className="mt-5 flex flex-wrap items-center gap-3 text-sm">
                                    {option.fee != null ? (
                                      <span className="rounded-full bg-[var(--theme-surface-2)] px-3 py-1 font-semibold text-[var(--theme-text-muted)]">
                                        {`${option.fee.toFixed(2)} ${membershipPaymentCurrency}`}
                                      </span>
                                    ) : null}
                                    {option.extra ? (
                                      <span className="rounded-full bg-amber-50 px-3 py-1 font-medium text-amber-700">
                                        {option.extra}
                                      </span>
                                    ) : null}
                                  </div>
                                ) : null}
                              </button>
                            );
                          })}
                        </div>
                      </div>
                    ) : null}

                    <div className="signup-wizard-card surface px-6 py-7 md:px-10 md:py-10">
                      <CardHeader
                        iconPath="M15.75 6a3.75 3.75 0 1 1-7.5 0 3.75 3.75 0 0 1 7.5 0ZM4.501 20.118a7.5 7.5 0 0 1 14.998 0A17.933 17.933 0 0 1 12 21.75c-2.676 0-5.216-.584-7.499-1.632Z"
                        title="I tuoi dati personali"
                        description="Inserisci i dati anagrafici esattamente come li userai per completare l'iscrizione."
                      />

                      <div className="mt-10 grid gap-x-7 gap-y-8 md:grid-cols-2">
                        <TextField
                          id="nome"
                          label="Nome"
                          error={errors.nome}
                          placeholder="es. Mario"
                          value={form.nome}
                          onChange={handleText("nome")}
                          autoComplete="given-name"
                        />
                        <TextField
                          id="cognome"
                          label="Cognome"
                          error={errors.cognome}
                          placeholder="es. Rossi"
                          value={form.cognome}
                          onChange={handleText("cognome")}
                          autoComplete="family-name"
                        />
                        <TextField
                          id="dataNascita"
                          label="Data di nascita"
                          error={errors.dataNascita || liveAdultsOnlyBirthDateError}
                          hint={
                            adultsOnlyBannerEnabled
                              ? `Sono ammessi solo maggiorenni. Data massima consentita: ${formatDateDisplay(adultBirthDateLimit)}`
                              : undefined
                          }
                          hintTone={adultsOnlyBannerEnabled ? "warning" : "muted"}
                          type="date"
                          max={adultsOnlyBannerEnabled ? adultBirthDateLimit : undefined}
                          value={form.dataNascita}
                          onChange={handleText("dataNascita")}
                        />
                        <SelectField
                          id="sesso"
                          label="Sesso"
                          error={errors.sesso}
                          value={form.sesso}
                          onChange={handleGenderChange}
                        >
                          <option value="">Seleziona...</option>
                          <option value="M">Maschile</option>
                          <option value="F">Femminile</option>
                        </SelectField>

                        <div
                          className="relative md:col-span-2"
                          onBlur={() => window.setTimeout(() => setShowMunicipalitySuggestions(false), 120)}
                        >
                          <div className="flex flex-col gap-3 sm:flex-row sm:items-center sm:justify-between">
                            <label htmlFor="comuneNascita" className={labelClass}>
                              {form.statoEsteroNascita ? "Stato estero di nascita" : "Comune di nascita"}
                            </label>
                            <label className="inline-flex min-h-11 items-center gap-3 rounded-full border border-[var(--theme-border)] bg-[var(--theme-surface-solid)] px-4 py-2 text-sm font-semibold text-[var(--theme-text-muted)] transition hover:border-[var(--theme-brand)] hover:bg-[var(--theme-surface-2)]">
                              <input
                                className="h-5 w-5 rounded border-[var(--theme-border-strong)] text-[var(--theme-brand)] focus:ring-[var(--theme-focus)]"
                                type="checkbox"
                                checked={form.statoEsteroNascita}
                                onChange={handleForeignBirthPlaceChange}
                              />
                              Nato/a all'estero
                            </label>
                          </div>
                          {form.statoEsteroNascita ? (
                            <div className="relative">
                              <select
                                id="comuneNascita"
                                className={`${fieldError("comuneNascita") ? fieldErrClass : fieldOkClass} appearance-none pr-14`}
                                value={form.comuneNascitaCode}
                                onChange={handleForeignBirthCountryChange}
                                aria-invalid={fieldError("comuneNascita") ? true : undefined}
                                aria-describedby="comuneNascita-message"
                              >
                                <option value="">Seleziona lo Stato estero...</option>
                                {FOREIGN_BIRTH_PLACES.map((country) => (
                                  <option key={country.code} value={country.code}>
                                    {country.name} - {country.code}
                                  </option>
                                ))}
                              </select>
                              <div className="pointer-events-none absolute inset-y-0 right-5 flex items-center text-[var(--theme-text-soft)]">
                                {iconFor("m6 9 6 6 6-6", "h-5 w-5")}
                              </div>
                            </div>
                          ) : (
                            <div className="relative">
                              <input
                                id="comuneNascita"
                                className={`${fieldError("comuneNascita") ? fieldErrClass : fieldOkClass} ${form.comuneNascitaCode ? "pr-12" : ""}`}
                                type="text"
                                autoComplete="off"
                                placeholder="es. Roma"
                                value={form.comuneNascita}
                                onChange={handleBirthPlaceChange}
                                onFocus={() => setShowMunicipalitySuggestions(true)}
                                onKeyDown={(event) => {
                                  if (event.key === "Escape") {
                                    setShowMunicipalitySuggestions(false);
                                  } else if (event.key === "ArrowDown" && municipalitySuggestions.length > 0) {
                                    event.preventDefault();
                                    document
                                      .querySelector<HTMLElement>("#municipality-suggestions [role='option']")
                                      ?.focus();
                                  }
                                }}
                                role="combobox"
                                aria-autocomplete="list"
                                aria-expanded={showMunicipalitySuggestions && form.comuneNascita.trim().length >= 2}
                                aria-controls="municipality-suggestions"
                                aria-invalid={fieldError("comuneNascita") ? true : undefined}
                                aria-describedby="comuneNascita-message"
                              />
                              {form.comuneNascitaCode ? (
                                <span
                                  className="pointer-events-none absolute inset-y-0 right-4 flex items-center text-[var(--theme-success)]"
                                  aria-hidden="true"
                                >
                                  {iconFor("m5 13 4 4L19 7", "h-5 w-5")}
                                </span>
                              ) : null}
                            </div>
                          )}
                          {!form.statoEsteroNascita &&
                          showMunicipalitySuggestions &&
                          !form.comuneNascitaCode &&
                          form.comuneNascita.trim().length >= 2 ? (
                            <div className="absolute z-20 mt-2 w-full overflow-hidden rounded-xl border border-[var(--theme-border)] bg-[var(--theme-surface-solid)] shadow-[var(--theme-shadow-lg)]">
                              {municipalityLoading ? (
                                <p className="px-5 py-4 text-sm text-[var(--theme-text-muted)]">Ricerca comuni in corso...</p>
                              ) : municipalitySuggestions.length > 0 ? (
                                <ul id="municipality-suggestions" className="max-h-72 overflow-y-auto py-2" role="listbox">
                                  {municipalitySuggestions.map((item, idx) => (
                                    <li key={item.code}>
                                      <button
                                        className="flex w-full items-center justify-between gap-3 px-5 py-3 text-left text-sm text-[var(--theme-text-muted)] transition hover:bg-[var(--theme-surface-2)] focus:bg-[var(--theme-surface-2)] focus:outline-none"
                                        type="button"
                                        role="option"
                                        aria-selected={false}
                                        onMouseDown={(event) => {
                                          event.preventDefault();
                                          selectMunicipality(item);
                                        }}
                                        onKeyDown={(event) => {
                                          const options = Array.from(
                                            document.querySelectorAll<HTMLElement>("#municipality-suggestions [role='option']"),
                                          );
                                          if (event.key === "ArrowDown") {
                                            event.preventDefault();
                                            options[Math.min(idx + 1, options.length - 1)]?.focus();
                                          } else if (event.key === "ArrowUp") {
                                            event.preventDefault();
                                            if (idx === 0) {
                                              document.getElementById("comuneNascita")?.focus();
                                            } else {
                                              options[idx - 1]?.focus();
                                            }
                                          } else if (event.key === "Escape") {
                                            event.preventDefault();
                                            document.getElementById("comuneNascita")?.focus();
                                            setShowMunicipalitySuggestions(false);
                                          }
                                        }}
                                        onClick={() => selectMunicipality(item)}
                                      >
                                        <span className="font-medium">{item.name}</span>
                                        <span className="text-xs text-[var(--theme-text-soft)]">
                                          {[item.province, item.region].filter(Boolean).join(" - ")}
                                        </span>
                                      </button>
                                    </li>
                                  ))}
                                </ul>
                              ) : (
                                <p className="px-5 py-4 text-sm text-[var(--theme-text-muted)]">Nessun comune trovato.</p>
                              )}
                            </div>
                          ) : null}
                          <FieldMessage
                            id="comuneNascita-message"
                            message={birthPlaceHint}
                            tone={
                              fieldError("comuneNascita")
                                ? "error"
                                : municipalityLookupError
                                  ? "warning"
                                  : "muted"
                            }
                          />
                        </div>

                        <TextField
                          id="codiceFiscale"
                          label="Codice fiscale"
                          error={fieldError("codiceFiscale")}
                          hint={
                            !fieldError("codiceFiscale")
                              ? fiscalCodeWarning || "Il codice fiscale viene precompilato automaticamente e resta modificabile."
                              : undefined
                          }
                          hintTone={fiscalCodeWarning ? "warning" : "muted"}
                          placeholder="RSSMRA85A01H501Z"
                          value={form.codiceFiscale}
                          onChange={handleFiscalCodeChange}
                          inputClassName="uppercase"
                          maxLength={16}
                          autoCapitalize="characters"
                        />
                      </div>
                    </div>

                    <div className="signup-wizard-card surface px-6 py-7 md:px-10 md:py-10">
                      <CardHeader
                        iconPath="M21.75 6.75v10.5a2.25 2.25 0 0 1-2.25 2.25h-15a2.25 2.25 0 0 1-2.25-2.25V6.75m19.5 0A2.25 2.25 0 0 0 19.5 4.5h-15a2.25 2.25 0 0 0-2.25 2.25m19.5 0v.243a2.25 2.25 0 0 1-1.07 1.916l-7.5 4.615a2.25 2.25 0 0 1-2.36 0L3.32 8.91a2.25 2.25 0 0 1-1.07-1.916V6.75"
                        title="I tuoi contatti"
                        description="Qui raccogliamo i recapiti e le informazioni necessarie per completare la richiesta."
                      />

                      <div className="mt-10 grid gap-x-7 gap-y-8 md:grid-cols-2">
                        <div className="min-w-0">
                          <TextField
                            id="email"
                            label="Indirizzo email"
                            error={errors.email}
                            placeholder="es. mario.rossi@email.it"
                            value={form.email}
                            onChange={handleText("email")}
                            autoComplete="email"
                            type="email"
                            aria-describedby={emailReview.descriptionId}
                          />
                          <EmailDomainReview review={emailReview} onChange={(email) => updateField("email", email)} />
                        </div>
                        <TextField
                          id="telefono"
                          label="Numero di telefono"
                          error={errors.telefono}
                          placeholder="es. +39 333 1234567"
                          value={form.telefono}
                          onChange={handleText("telefono")}
                          autoComplete="tel"
                          type="tel"
                        />
                        {membershipPaymentRequired ? (
                          <div className="md:col-span-2 rounded-xl border border-[var(--theme-brand)] bg-[var(--theme-surface-2)] px-5 py-5">
                            <p className="text-sm font-semibold text-[var(--theme-brand)]">
                              Pagamento online obbligatorio
                            </p>
                            <p className="mt-2 text-sm leading-7 text-[var(--theme-text-muted)]">
                              Per completare l&apos;iscrizione è necessario effettuare il pagamento online. Nel passaggio finale vedrai solo il bottone{" "}
                              <span className="font-semibold text-[var(--theme-text)]">{membershipPaymentButtonLabel}</span>.
                            </p>
                          </div>
                        ) : cashOnlySignupPayment ? (
                          <div
                            className="md:col-span-2 rounded-xl border border-success/30 bg-success/70 px-5 py-4"
                            role="status"
                            aria-label="Modalità di pagamento: Contanti"
                          >
                            <p className="text-sm font-semibold text-success">
                              Modalità di pagamento
                            </p>
                            <p className="mt-1 text-base text-success">
                              Contanti
                            </p>
                            <p className="mt-1 text-sm leading-6 text-success">
                              La quota verrà registrata in contanti direttamente dall&apos;associazione.
                            </p>
                          </div>
                        ) : (
                          <SelectField
                            id="modalitaPagamento"
                            label="Modalità di pagamento"
                            error={errors.modalitaPagamento}
                            value={form.modalitaPagamento}
                            onChange={(event) =>
                              updateField(
                                "modalitaPagamento",
                                event.target.value as "" | "CASH" | "BONIFICO",
                              )
                            }
                          >
                            <option value="">Seleziona...</option>
                            <option value="CASH">Contanti</option>
                            <option value="BONIFICO">Bonifico</option>
                          </SelectField>
                        )}
                      </div>

                      <div className="mt-10 border-t border-[var(--theme-border)] pt-8">
                        <div className="max-w-3xl">
                          <h3 className="text-2xl font-semibold tracking-tight text-[var(--theme-text)]">
                            Accesso all’area socio
                          </h3>
                          <p className="mt-2 text-base leading-7 text-[var(--theme-text-muted)]">
                            Hai già un account con questa email? Usa la password che usi per accedere. Puoi anche scegliere il link via email.
                          </p>
                        </div>
                        <div className="mt-6 max-w-2xl">
                          {!signupWithEmail && <div className="relative">
                            <TextField
                              id="password"
                              label="Password"
                              error={errors.password}
                              hint={!errors.password ? `Minimo ${MEMBER_PASSWORD_MIN_LENGTH} caratteri.` : undefined}
                              placeholder="Inserisci una password"
                              value={form.password}
                              onChange={handleText("password")}
                              autoComplete="new-password"
                              type={showPassword ? "text" : "password"}
                              inputClassName="pr-14"
                            />
                            <button
                              type="button"
                              onClick={() => setShowPassword((prev) => !prev)}
                              className="absolute right-3 top-[2.35rem] inline-flex h-9 w-9 items-center justify-center rounded-lg text-[var(--theme-text-muted)] transition hover:bg-[var(--theme-surface-2)] hover:text-[var(--theme-text)]"
                              aria-label={showPassword ? "Nascondi password" : "Mostra password"}
                            >
                              {showPassword
                                ? iconFor("M3.98 8.223A10.477 10.477 0 0 0 1.934 12C3.226 16.338 7.244 19.5 12 19.5c.993 0 1.953-.138 2.863-.395M6.228 6.228A10.451 10.451 0 0 1 12 4.5c4.756 0 8.773 3.162 10.065 7.498a10.522 10.522 0 0 1-4.293 5.774M6.228 6.228 3 3m3.228 3.228 3.65 3.65m7.894 7.894L21 21m-3.228-3.228-3.65-3.65m0 0a3 3 0 1 0-4.243-4.243m4.242 4.242L9.88 9.88", "h-5 w-5")
                                : iconFor("M2.036 12.322a1.012 1.012 0 0 1 0-.639C3.423 7.51 7.36 4.5 12 4.5c4.638 0 8.573 3.007 9.963 7.178.07.207.07.431 0 .639C20.577 16.49 16.64 19.5 12 19.5c-4.638 0-8.573-3.007-9.963-7.178ZM15 12a3 3 0 1 1-6 0 3 3 0 0 1 6 0Z", "h-5 w-5")}
                            </button>
                          </div>}
                          <button
                            type="button"
                            className="mt-3 min-h-11 text-sm font-semibold text-[var(--theme-brand)] underline"
                            onClick={() => {
                              setSignupWithEmail(current => !current);
                              setForm(current => ({ ...current, password: "" }));
                            }}
                          >
                            {signupWithEmail ? "Usa la password" : "Continua con un link via email"}
                          </button>
                          {signupWithEmail && <p className="text-sm text-[var(--theme-text-muted)]">Riceverai il link dopo aver inviato l’iscrizione.</p>}
                        </div>
                      </div>
                    </div>
                  </>
                ) : null}

                {step === 2 ? (
                  <>
                    <div className="signup-wizard-card surface px-6 py-7 md:px-10 md:py-10">
                      <CardHeader
                        iconPath="M19.5 14.25v-2.625a3.375 3.375 0 0 0-3.375-3.375h-1.5A1.125 1.125 0 0 1 13.5 7.125v-1.5a3.375 3.375 0 0 0-3.375-3.375H8.25m2.25 0H5.625c-.621 0-1.125.504-1.125 1.125v17.25c0 .621.504 1.125 1.125 1.125h12.75c.621 0 1.125-.504 1.125-1.125V11.25a9 9 0 0 0-9-9Z"
                        title="Documento di identità"
                        description={
                          membershipDocumentRequired
                            ? "Carica una copia leggibile del documento in corso di validità. Questo passaggio è obbligatorio."
                            : "Se preferisci, puoi allegare subito un documento valido. Il passaggio resta facoltativo."
                        }
                        rightSlot={
                          <span
                            className="inline-flex items-center self-start rounded-full border border-[var(--theme-border)] bg-[var(--theme-surface-2)] px-4 py-2 text-sm font-semibold text-[var(--theme-text-muted)]"
                          >
                            {membershipDocumentRequired ? "Obbligatorio" : "Facoltativo"}
                          </span>
                        }
                      />

                      <div className="mt-8">
                        <AnimatePresence mode="wait" initial={false}>
                          {form.documentoIdentita ? (
                            <motion.div
                              key="uploaded-file"
                              initial={shouldReduceMotion ? false : { opacity: 0, y: 10 }}
                              animate={shouldReduceMotion ? { opacity: 1 } : { opacity: 1, y: 0 }}
                              exit={shouldReduceMotion ? { opacity: 0 } : { opacity: 0, y: -10 }}
                              className="rounded-2xl border border-[var(--theme-brand)] bg-[var(--theme-surface-2)] p-5"
                            >
                              <div className="flex flex-col gap-4 sm:flex-row sm:items-center sm:justify-between">
                                <div className="flex min-w-0 items-center gap-4">
                                  <div className="flex h-14 w-14 shrink-0 items-center justify-center rounded-2xl bg-[var(--theme-surface-solid)] text-[var(--theme-brand)]">
                                    {iconFor("M3 16.5v2.25A2.25 2.25 0 0 0 5.25 21h13.5A2.25 2.25 0 0 0 21 18.75V16.5m-13.5-9L12 3m0 0 4.5 4.5M12 3v13.5", "h-7 w-7")}
                                  </div>
                                  <div className="min-w-0">
                                    <p className="truncate text-lg font-semibold text-[var(--theme-text)]">
                                      {form.documentoIdentita.name}
                                    </p>
                                    <p className="mt-1 text-sm text-[var(--theme-text-muted)]">
                                      Documento pronto per l&apos;invio
                                      {form.documentoIdentita.size > 0
                                        ? ` (${(form.documentoIdentita.size / (1024 * 1024)).toFixed(2)} MB)`
                                        : "."}
                                    </p>
                                  </div>
                                </div>
                                <button
                                  className={secondaryActionClass}
                                  type="button"
                                  onClick={() => updateField("documentoIdentita", null)}
                                >
                                  Rimuovi
                                </button>
                              </div>
                            </motion.div>
                          ) : (
                            <motion.div
                              key="upload-dropzone"
                              initial={shouldReduceMotion ? false : { opacity: 0, y: 10 }}
                              animate={shouldReduceMotion ? { opacity: 1 } : { opacity: 1, y: 0 }}
                              exit={shouldReduceMotion ? { opacity: 0 } : { opacity: 0, y: -10 }}
                            >
                              <label
                                htmlFor="documentoIdentita"
                                onDragEnter={(event) => {
                                  event.preventDefault();
                                  event.stopPropagation();
                                  setIsDraggingDoc(true);
                                }}
                                onDragOver={(event) => {
                                  event.preventDefault();
                                  event.stopPropagation();
                                  if (!isDraggingDoc) setIsDraggingDoc(true);
                                }}
                                onDragLeave={(event) => {
                                  event.preventDefault();
                                  event.stopPropagation();
                                  setIsDraggingDoc(false);
                                }}
                                onDrop={handleDropFile}
                                className={`group block cursor-pointer rounded-2xl border-2 border-dashed px-6 py-10 text-center transition md:px-10 ${
                                  errors.documentoIdentita
                                    ? "border-rose-300 bg-rose-50/40"
                                    : isDraggingDoc
                                      ? "border-[var(--theme-brand)] bg-[var(--theme-brand-soft)]"
                                      : "border-[var(--theme-border)] bg-[var(--theme-surface-2)] hover:border-[var(--theme-brand)] hover:bg-[var(--theme-surface-2)]"
                                }`}
                              >
                                <div className="mx-auto flex h-20 w-20 items-center justify-center rounded-full bg-[var(--theme-surface-solid)] text-[var(--theme-text-soft)] transition group-hover:text-[var(--theme-brand)]">
                                  {iconFor("M3 16.5v2.25A2.25 2.25 0 0 0 5.25 21h13.5A2.25 2.25 0 0 0 21 18.75V16.5m-13.5-9L12 3m0 0 4.5 4.5M12 3v13.5", "h-9 w-9")}
                                </div>
                                <h3 className="mt-6 text-xl font-semibold tracking-tight text-[var(--theme-text)] sm:text-2xl">
                                  <span className="md:hidden">Tocca per scegliere o scattare una foto</span>
                                  <span className="hidden md:inline">Trascina qui o clicca per esplorare</span>
                                </h3>
                                <p className="mt-3 text-base text-[var(--theme-text-muted)]">
                                  {publicUploadHint}
                                </p>
                                <input
                                  id="documentoIdentita"
                                  className="sr-only"
                                  type="file"
                                  accept=".pdf,.jpg,.jpeg,.png"
                                  onChange={handleFile}
                                  aria-invalid={errors.documentoIdentita ? true : undefined}
                                  aria-describedby="documentoIdentita-message"
                                />
                              </label>
                            </motion.div>
                          )}
                        </AnimatePresence>

                        <FieldMessage
                          id="documentoIdentita-message"
                          message={
                            errors.documentoIdentita
                              ? errors.documentoIdentita
                              : membershipDocumentRequired
                                ? "Senza documento non puoi completare l'iscrizione."
                                : "Puoi continuare anche senza allegarlo."
                          }
                          tone={errors.documentoIdentita ? "error" : "muted"}
                        />
                      </div>
                    </div>

                    <div className="signup-wizard-card surface px-6 py-7 md:px-10 md:py-10">
                      <CardHeader
                        iconPath="M12 21c4.97-1.279 8.25-5.775 8.25-10.965V5.625l-8.25-3.375-8.25 3.375v4.41C3.75 15.225 7.03 19.721 12 21Zm0-11.25v3.75m0 3h.008v.008H12v-.008Z"
                        title="Dichiarazioni e preferenze"
                        description="Conferma le dichiarazioni richieste per l'iscrizione; la scelta sulle comunicazioni promozionali resta sempre facoltativa."
                      />

                      {!org.has_statute ? (
                        <div className="mt-8 rounded-xl border border-amber-200 bg-amber-50/70 px-6 py-5 text-base leading-7 text-amber-800">
                          Lo statuto non è ancora disponibile per questa associazione. Puoi comunque proseguire con la sola presa visione dell'informativa privacy.
                        </div>
                      ) : null}

                      <div className="mt-8 space-y-4">
                        <CheckboxCard
                          id="privacy"
                          checked={form.privacy}
                          error={errors.privacy}
                          label="Presa visione dell'informativa privacy"
                          onChange={handleCheck("privacy")}
                          description={
                            <>
                              <span>
                                Dichiaro di aver letto l'informativa sul trattamento dei dati personali prima di proseguire.
                              </span>{" "}
                              <Link
                                className="inline-flex min-h-11 items-center rounded-full bg-[var(--theme-surface-2)] px-3 py-2 text-sm font-semibold text-[var(--theme-brand)] transition hover:bg-[var(--theme-hover)]"
                                to="/privacy"
                                target="_blank"
                                rel="noreferrer"
                                onClick={(event) => event.stopPropagation()}
                              >
                                Apri informativa
                              </Link>
                            </>
                          }
                        />

                        <CheckboxCard
                          id="marketingEmailConsent"
                          checked={form.marketingEmailConsent}
                          label="Comunicazioni promozionali via email (facoltativo)"
                          onChange={handleCheck("marketingEmailConsent")}
                          description="Acconsento a ricevere via email comunicazioni informative e promozionali su attività, eventi e iniziative dell'associazione. Posso revocare il consenso in qualsiasi momento tramite il link presente nelle email."
                        />

                        {org.has_statute ? (
                          <CheckboxCard
                            id="statuto"
                            checked={form.statuto}
                            error={errors.statuto}
                            label="Statuto dell'associazione"
                            onChange={handleCheck("statuto")}
                            description={
                              <>
                                <span>
                                  Dichiaro di aver letto e di accettare integralmente lo statuto dell'associazione, impegnandomi a rispettarne le disposizioni.
                                </span>{" "}
                                {org.statute_url ? (
                                  <a
                                    className="inline-flex min-h-11 items-center rounded-full bg-[var(--theme-surface-2)] px-3 py-2 text-sm font-semibold text-[var(--theme-brand)] transition hover:bg-[var(--theme-hover)]"
                                    href={org.statute_url}
                                    target="_blank"
                                    rel="noopener noreferrer"
                                    onClick={(event) => event.stopPropagation()}
                                  >
                                    Visualizza statuto
                                  </a>
                                ) : null}
                              </>
                            }
                          />
                        ) : null}
                      </div>
                    </div>
                  </>
                ) : null}

                {step === 3 ? (
                  <>
                    <div className="pt-2 text-center md:pt-4">
                      <div className="mx-auto flex h-20 w-20 items-center justify-center rounded-full bg-[var(--theme-surface-2)] text-[var(--theme-brand)] ring-8 ring-[var(--theme-surface-solid)]">
                        {iconFor("m6.75 12.75 3 3 7.5-7.5", "h-12 w-12")}
                      </div>
                      <p className="mt-8 text-sm font-semibold text-[var(--theme-brand)]">
                        {STEPS[step - 1].title}
                      </p>
                      <h2 className="mt-4 break-words text-2xl font-semibold tracking-tight text-[var(--theme-text)] [overflow-wrap:anywhere] sm:text-3xl">
                        Tutto pronto, {fullName}!
                      </h2>
                      <p className="mx-auto mt-5 max-w-3xl text-base leading-7 text-[var(--theme-text-muted)] sm:text-lg">
                        Controlla un'ultima volta il riepilogo dei tuoi dati prima di confermare ufficialmente la tua richiesta di iscrizione.
                      </p>
                    </div>

                    <div className="signup-wizard-card surface px-6 py-8 md:px-10 md:py-10">
                      <div className="grid gap-10 lg:grid-cols-2 lg:gap-16">
                        <section>
                          <div className="flex items-center justify-between gap-3">
                            <p className="flex items-center gap-3 text-sm font-semibold text-[var(--theme-brand)]">
                              {iconFor("M15.75 6a3.75 3.75 0 1 1-7.5 0 3.75 3.75 0 0 1 7.5 0ZM4.501 20.118a7.5 7.5 0 0 1 14.998 0A17.933 17.933 0 0 1 12 21.75c-2.676 0-5.216-.584-7.499-1.632Z", "h-4 w-4")}
                              Dati personali
                            </p>
                            <button
                              type="button"
                              onClick={() => moveToStep(1, -1)}
                              className="text-xs font-semibold text-[var(--theme-brand)] underline-offset-4 hover:underline"
                            >
                              Modifica
                            </button>
                          </div>
                          <dl className="mt-7 space-y-5">
                            <SummaryItem label="Nominativo completo" value={fullName} muted={fullName === "futuro socio"} />
                            <SummaryItem label="Data di nascita" value={formatDateDisplay(form.dataNascita)} muted={!form.dataNascita} />
                            <SummaryItem label="Sesso" value={genderLabel} muted={genderLabel === "-"} />
                            <SummaryItem
                              label={form.statoEsteroNascita ? "Stato di nascita" : "Comune di nascita"}
                              value={form.comuneNascita || "-"}
                              muted={!form.comuneNascita}
                            />
                            <SummaryItem label="Codice fiscale" value={normalizeCodiceFiscale(form.codiceFiscale) || "-"} muted={!form.codiceFiscale} />
                          </dl>
                        </section>

                        <section>
                          <div className="flex items-center justify-between gap-3">
                            <p className="flex items-center gap-3 text-sm font-semibold text-[var(--theme-brand)]">
                              {iconFor("M21.75 6.75v10.5a2.25 2.25 0 0 1-2.25 2.25h-15a2.25 2.25 0 0 1-2.25-2.25V6.75m19.5 0A2.25 2.25 0 0 0 19.5 4.5h-15a2.25 2.25 0 0 0-2.25 2.25m19.5 0v.243a2.25 2.25 0 0 1-1.07 1.916l-7.5 4.615a2.25 2.25 0 0 1-2.36 0L3.32 8.91a2.25 2.25 0 0 1-1.07-1.916V6.75", "h-4 w-4")}
                              Riepilogo contatti
                            </p>
                            <button
                              type="button"
                              onClick={() => moveToStep(2, -1)}
                              className="text-xs font-semibold text-[var(--theme-brand)] underline-offset-4 hover:underline"
                            >
                              Modifica
                            </button>
                          </div>
                          <dl className="mt-7 space-y-5">
                            <SummaryItem
                              label="Tipo tessera"
                              value={selectedMembershipTypeLabel}
                              muted={!selectedMembershipTypeLabel}
                            />
                            <SummaryItem label="Indirizzo email" value={form.email || "-"} muted={!form.email} />
                            <SummaryItem label="Numero di telefono" value={form.telefono || "-"} muted={!form.telefono} />
                            {selectedMembershipType === "temporary" ? (
                              <SummaryItem
                                label="Durata temporanea"
                                value={temporaryDurationLabel}
                              />
                            ) : null}
                            {membershipPaymentRequired ? (
                              <>
                                <SummaryItem
                                  label="Cosa stai pagando"
                                  value={
                                    selectedMembershipType === "temporary"
                                      ? "Quota tessera temporanea"
                                      : membershipPaymentLabel
                                  }
                                  muted={false}
                                />
                                <SummaryItem
                                  label="Importo"
                                  value={
                                    selectedMembershipFee != null
                                      ? `${selectedMembershipFee.toFixed(2)} ${membershipPaymentCurrency}`
                                      : "-"
                                  }
                                  muted={selectedMembershipFee == null}
                                />
                              </>
                            ) : (
                              <SummaryItem
                                label="Modalità di pagamento"
                                value={paymentMethodLabel}
                                muted={paymentMethodLabel === "-"}
                              />
                            )}
                            <SummaryItem
                              label="Documento d'identità allegato"
                              value={
                                form.documentoIdentita?.name ||
                                (membershipDocumentRequired
                                  ? "Non caricato (obbligatorio)"
                                  : "Nessun documento fornito in questa fase")
                              }
                              muted={!form.documentoIdentita}
                            />
                            <SummaryItem
                              label="Privacy e statuto"
                              value={
                                org.has_statute
                                  ? "Informativa privacy letta e statuto accettato"
                                  : "Informativa privacy letta"
                              }
                            />
                          </dl>
                        </section>
                      </div>

                      {membershipPaymentRequired ? (
                        <div className="mt-10 rounded-2xl border border-[var(--theme-brand)] bg-[var(--theme-surface-2)] px-6 py-6">
                          <p className="text-sm font-semibold text-[var(--theme-brand)]">
                            Pagamento quota associativa
                          </p>
                          <p className="mt-3 text-base leading-7 text-[var(--theme-text-muted)]">
                            Per completare l&apos;iscrizione è necessario effettuare il pagamento online.
                          </p>
                          <div className="mt-5 rounded-xl border border-[var(--theme-border)] bg-[var(--theme-surface-solid)] px-5 py-4">
                            <p className="text-sm text-[var(--theme-text-muted)]">
                              {selectedMembershipType === "temporary"
                                ? "Quota tessera temporanea"
                                : membershipPaymentLabel}
                            </p>
                            <p className="mt-2 text-3xl font-semibold tracking-tight text-[var(--theme-text)]">
                              {selectedMembershipFee != null
                                ? `${selectedMembershipFee.toFixed(2)} ${membershipPaymentCurrency}`
                                : "-"}
                            </p>
                          </div>
                        </div>
                      ) : (
                        <div className="mt-10 rounded-xl border border-[var(--theme-border)] bg-[var(--theme-surface-2)] px-6 py-5 text-base leading-7 text-[var(--theme-text-muted)]">
                          Confermando l&apos;invio dichiari che i dati inseriti sono corretti e completi.
                        </div>
                      )}
                    </div>
                  </>
                ) : null}
              </motion.div>
            </AnimatePresence>

            <div className="mt-10 flex flex-col gap-4 border-t border-[var(--theme-border)] px-1 pt-8 sm:flex-row sm:items-center sm:justify-between">
              {step > 1 ? (
                <button className={secondaryActionClass} type="button" onClick={goBack}>
                  {iconFor("m15 6-6 6 6 6", "h-5 w-5")}
                  Indietro
                </button>
              ) : (
                <div />
              )}

              {step < STEPS.length ? (
                <button className={primaryActionClass} type="button" onClick={goNext}>
                  Continua
                  {iconFor("m9 18 6-6-6-6", "h-5 w-5")}
                </button>
              ) : (
                <button
                  className={`${primaryActionClass} w-full disabled:cursor-not-allowed disabled:opacity-70 sm:w-auto sm:min-w-[240px]`}
                  type="button"
                  disabled={submitting || !confirmReady}
                  onClick={() => {
                    if (!confirmReady) return;
                    void submitMembership();
                  }}
                >
                  {submitting
                    ? membershipPaymentRequired
                      ? "Creazione checkout..."
                      : "Invio in corso..."
                    : membershipPaymentRequired
                      ? membershipPaymentButtonLabel
                      : "Conferma iscrizione"}
                  {!submitting ? iconFor("m9 18 6-6-6-6", "h-5 w-5") : null}
                </button>
              )}
            </div>
          </form>
        </div>
      </div>
    </section>
  );
};

export default Iscrizione;
