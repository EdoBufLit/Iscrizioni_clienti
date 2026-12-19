import type { FormData } from "./signupForm";
import { type ChangeEvent, type InputHTMLAttributes, type ReactNode, type SelectHTMLAttributes } from "react";
import { AnimatePresence, motion } from "framer-motion";

export const STEPS = [
  { label: "Dati", title: "I tuoi dati" },
  { label: "Documenti", title: "Documenti e dichiarazioni" },
  { label: "Conferma", title: "Riepilogo e invio" },
] as const;

const fieldBaseClass = "theme-input mt-2 block w-full rounded-xl border px-4 py-3 text-base";

export const fieldOkClass = fieldBaseClass;

export const fieldErrClass = `${fieldBaseClass} !border-[var(--theme-danger)]`;

export const labelClass = "block text-sm font-semibold text-[var(--theme-text)]";

export const primaryActionClass =
  "btn-primary inline-flex items-center justify-center gap-2 px-6 py-3 text-base font-semibold";

export const secondaryActionClass =
  "btn-secondary inline-flex items-center justify-center gap-2 px-5 py-3 text-base font-semibold";

export function iconFor(path: string, className = "h-5 w-5") {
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

export const StepIndicator = ({ current, progress, shouldReduceMotion, onStepSelect }: StepIndicatorProps) => (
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

export const CardHeader = ({ iconPath, title, description, rightSlot }: CardHeaderProps) => (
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

export const TextField = ({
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

export const SelectField = ({ id, label, error, hint, children, ...props }: SelectFieldProps) => {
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

export const FieldMessage = ({ id, message, tone }: FieldMessageProps) => {
  if (!message) return null;

  const toneClass =
    tone === "error" ? "text-rose-600" : tone === "warning" ? "text-amber-600" : "text-[var(--theme-text-muted)]";

  return (
    <p id={id} className={`mt-2 text-sm leading-6 ${toneClass}`}>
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

export const CheckboxCard = ({ id, checked, error, label, description, onChange }: CheckboxCardProps) => (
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

export const SummaryItem = ({ label, value, muted = false }: SummaryItemProps) => (
  <div className="min-w-0 border-b border-[var(--theme-border)] pb-4 last:border-b-0 last:pb-0">
    <dt className="text-xs font-semibold uppercase tracking-wider text-[var(--theme-text-soft)]">{label}</dt>
    <dd
      className={`mt-1.5 break-words text-base font-semibold tracking-tight [overflow-wrap:anywhere] sm:text-lg ${muted ? "text-[var(--theme-text-soft)]" : "text-[var(--theme-text)]"}`}
    >
      {value}
    </dd>
  </div>
);
