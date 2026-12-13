import { useCallback, useState } from "react";
import { suggestEmailDomainCorrection } from "../../lib/emailDomainSuggestion";

export function useEmailDomainReview(email: string, inputId: string) {
  const current = email.trim();
  const [kept, setKept] = useState("");
  const [requested, setRequested] = useState("");
  const suggestion = current === kept ? null : suggestEmailDomainCorrection(current);
  const reset = useCallback(() => {
    setKept("");
    setRequested("");
  }, []);

  const focusEmail = () => document.getElementById(inputId)?.focus();

  return {
    suggestion,
    descriptionId: suggestion ? `${inputId}-domain-review` : undefined,
    requireConfirmation() {
      if (!suggestion) return true;
      setRequested(current);
      focusEmail();
      return false;
    },
    onKeep() {
      setKept(current);
      focusEmail();
    },
    onAccept(onChange: (email: string) => void) {
      if (suggestion) onChange(suggestion);
      focusEmail();
    },
    reset,
    confirmationRequested: Boolean(suggestion) && requested === current,
  };
}

export function EmailDomainReview({ review, onChange }: {
  review: ReturnType<typeof useEmailDomainReview>;
  onChange: (email: string) => void;
}) {
  if (!review.suggestion) return null;

  return (
    <div className="mt-2 min-w-0 rounded-lg border border-[var(--theme-border)] bg-[var(--theme-surface-muted)] px-3 py-2 text-sm text-[var(--theme-text)]">
      <p id={review.descriptionId} role={review.confirmationRequested ? "alert" : "status"}>
        {review.confirmationRequested ? "Prima di continuare, scegli quale indirizzo usare." : "Il dominio dell’email potrebbe contenere un refuso."}
      </p>
      <div className="mt-1 flex flex-wrap gap-x-3">
        <button type="button" className="min-h-11 max-w-full break-all text-left font-semibold text-[var(--theme-brand)] underline" onClick={() => review.onAccept(onChange)}>
          Usa {review.suggestion}
        </button>
        <button type="button" className="min-h-11 text-left text-[var(--theme-text-muted)] underline" onClick={review.onKeep}>
          Mantieni l’indirizzo inserito
        </button>
      </div>
    </div>
  );
}
