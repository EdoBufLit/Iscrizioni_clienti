import { FormEvent, useEffect, useState } from "react";
import { Link, useNavigate, useSearchParams } from "react-router-dom";
import { requestOrgAdminMagicLink, fetchWhoAmI, verifyOrgAdminCode } from "../../lib/api";
import { useAnnualPlatformPreviewEnabled } from "../../lib/annualPlatformPreview";
import OrgAdminMfaChallenge from "./components/OrgAdminMfaChallenge";
import { safeOrgAdminNext } from "../../lib/orgAdminNavigation";

const OrgAdminLogin = () => {
  const navigate = useNavigate();
  const [searchParams] = useSearchParams();
  const nextPath = safeOrgAdminNext(searchParams.get("next"));
  const [email, setEmail] = useState("");
  const [sent, setSent] = useState(false);
  const [error, setError] = useState("");
  const [submitting, setSubmitting] = useState(false);
  const [accessCode, setAccessCode] = useState("");
  const [codeError, setCodeError] = useState("");
  const [verifyingCode, setVerifyingCode] = useState(false);
  const [mfaChallenge, setMfaChallenge] = useState("");

  useEffect(() => {
    let active = true;
    fetchWhoAmI()
      .then((w) => {
        if (active && w.authenticated && w.redirect_to) {
          navigate(w.role === "org_admin" ? nextPath || "/org-admin" : w.redirect_to, { replace: true });
        }
      })
      .catch(() => {});
    return () => { active = false; };
  }, [navigate, nextPath]);

  const canSubmit = email.trim().length > 0 && !submitting;

  const handleSubmit = async (e: FormEvent) => {
    e.preventDefault();
    if (!canSubmit) return;
    setError("");
    setSubmitting(true);
    try {
      await requestOrgAdminMagicLink(email.trim(), nextPath ?? undefined);
      setSent(true);
    } catch {
      setError("Si è verificato un errore. Riprova più tardi.");
    } finally {
      setSubmitting(false);
    }
  };

  const normalizedAccessCode = accessCode.replace(/\D/g, "").slice(0, 6);
  const canVerifyCode = email.trim().length > 0 && normalizedAccessCode.length === 6 && !verifyingCode;

  const handleCodeSubmit = async (e: FormEvent) => {
    e.preventDefault();
    if (!canVerifyCode) return;
    setCodeError("");
    setVerifyingCode(true);
    try {
      const result = await verifyOrgAdminCode(email.trim(), normalizedAccessCode, nextPath ?? undefined);
      if (result.mfa_required && result.challenge) {
        setMfaChallenge(result.challenge);
        return;
      }
      navigate(nextPath || safeOrgAdminNext(result.redirect_to) || "/org-admin", { replace: true });
    } catch {
      setCodeError("Codice non valido o scaduto. Richiedi una nuova email e riprova.");
    } finally {
      setVerifyingCode(false);
    }
  };

  const imagePanel = useAnnualPlatformPreviewEnabled() ? null : (
    <div className="auth-media annual-auth-legacy-decoration hidden md:block">
      <img
        src={`${import.meta.env.BASE_URL}studio-commercialista_800x504.jpg`}
        alt=""
        className="auth-media__image"
        aria-hidden="true"
      />
      <div className="auth-media__overlay" aria-hidden="true" />
      <div className="auth-media__content flex h-full flex-col justify-end p-10">
        <p className="auth-media__eyebrow text-sm font-semibold">
          Area amministratori
        </p>
        <p className="mt-2 text-lg font-semibold leading-snug text-white">
          Gestione soci,
          <br />
          tessere e pratiche.
        </p>
        <p className="auth-media__copy mt-3 text-sm leading-6">
          Accedi per gestire l'associazione, monitorare le iscrizioni e controllare lo stock
          tessere.
        </p>
      </div>
    </div>
  );

  if (mfaChallenge) {
    return (
      <section className="auth-page auth-page--standalone">
        <div className="container-shell w-full">
          <div className="auth-shell mx-auto grid max-w-4xl md:grid-cols-2">
            <div className="annual-auth-legacy-wrap flex items-center px-6 py-10 sm:px-10">
              <OrgAdminMfaChallenge
                challenge={mfaChallenge}
                nextPath={nextPath ?? undefined}
                onSuccess={(redirectTo) => navigate(nextPath || safeOrgAdminNext(redirectTo) || "/org-admin", { replace: true })}
              />
            </div>
            {imagePanel}
          </div>
        </div>
      </section>
    );
  }

  if (sent) {
    return (
      <section className="auth-page auth-page--standalone">
        <div className="container-shell w-full">
          <div className="auth-shell mx-auto grid max-w-4xl md:grid-cols-2">
            <div className="auth-panel flex flex-col justify-center px-8 py-12 sm:px-12">
              <div className="annual-auth-legacy-brand flex items-center gap-3">
                <img
                  src={`${import.meta.env.BASE_URL}logo-transparent.png`}
                  alt="ASSO.N.A.M."
                  className="auth-logo-mark h-10 rounded-xl"
                />
                <div>
                  <p className="auth-copy-strong text-base font-semibold">ASSO.N.A.M.</p>
                  <p className="auth-kicker text-sm leading-tight">Amministrazione associazione</p>
                </div>
              </div>
              <div className="mt-10">
                <svg
                  className="annual-auth-legacy-decoration h-10 w-10 text-brand/80"
                  viewBox="0 0 24 24"
                  fill="none"
                  stroke="currentColor"
                  strokeWidth={1.5}
                  strokeLinecap="round"
                  strokeLinejoin="round"
                  aria-hidden="true"
                >
                  <path d="M21.75 6.75v10.5a2.25 2.25 0 0 1-2.25 2.25h-15a2.25 2.25 0 0 1-2.25-2.25V6.75m19.5 0A2.25 2.25 0 0 0 19.5 4.5h-15a2.25 2.25 0 0 0-2.25 2.25m19.5 0v.243a2.25 2.25 0 0 1-1.07 1.916l-7.5 4.615a2.25 2.25 0 0 1-2.36 0L3.32 8.91a2.25 2.25 0 0 1-1.07-1.916V6.75" />
                </svg>
                <h1 className="auth-title mt-4 text-3xl font-semibold tracking-tight">Controlla la tua email</h1>
                <p className="auth-copy mt-3 text-sm leading-6">
                  Se l'indirizzo è associato a un account amministratore, riceverai un link e un
                  codice a 6 cifre. Per restare nell'app, copia il codice qui sotto.
                </p>
              </div>
              <form className="mt-7" onSubmit={handleCodeSubmit} aria-describedby={codeError ? "org-admin-code-error" : undefined}>
                <label htmlFor="org-admin-code" className="auth-label block text-sm font-semibold">
                  Codice ricevuto via email
                </label>
                <input
                  id="org-admin-code"
                  className="auth-input theme-input mt-1.5 w-full rounded-xl px-4 py-3 text-center text-lg font-semibold tracking-[0.35em] outline-none"
                  type="text"
                  inputMode="numeric"
                  autoComplete="one-time-code"
                  placeholder="000000"
                  maxLength={6}
                  value={normalizedAccessCode}
                  onChange={(e) => setAccessCode(e.target.value)}
                  aria-invalid={codeError ? true : undefined}
                  aria-describedby={codeError ? "org-admin-code-error" : undefined}
                />
                {codeError ? <p id="org-admin-code-error" className="auth-alert mt-3 px-4 py-3 text-sm" role="alert">{codeError}</p> : null}
                <button
                  className="btn-primary mt-5 w-full py-3 text-base"
                  type="submit"
                  disabled={!canVerifyCode}
                  aria-busy={verifyingCode}
                >
                  {verifyingCode ? "Verifica in corso..." : "Entra con codice"}
                </button>
              </form>
              <div className="auth-divider mt-10 border-t pt-6">
                <button
                  type="button"
                  className="auth-link inline-flex min-h-11 items-center text-sm font-semibold"
                  onClick={() => {
                    setSent(false);
                    setAccessCode("");
                    setCodeError("");
                  }}
                >
                  Cambia email o reinvia codice
                </button>
              </div>
            </div>
            {imagePanel}
          </div>
        </div>
      </section>
    );
  }

  return (
    <section className="auth-page auth-page--standalone">
      <div className="container-shell w-full">
        <div className="auth-shell mx-auto grid max-w-4xl md:grid-cols-2">
          <div className="auth-panel flex flex-col justify-center px-8 py-12 sm:px-12">
            <div className="annual-auth-legacy-brand flex items-center gap-3">
              <img
                src={`${import.meta.env.BASE_URL}logo-transparent.png`}
                alt="ASSO.N.A.M."
                className="auth-logo-mark h-10 rounded-xl"
              />
              <div>
                <p className="auth-copy-strong text-base font-semibold">ASSO.N.A.M.</p>
                <p className="auth-kicker text-sm leading-tight">Amministrazione associazione</p>
              </div>
            </div>

            <div className="mt-10">
              <h1 className="auth-title text-3xl font-semibold tracking-tight">Accesso amministratore</h1>
              <p className="auth-copy mt-1.5 text-sm leading-6">
                Inserisci l'email associata al tuo account per ricevere un link e un codice di
                accesso. Il codice ti permette di restare nell'app senza aprire un browser esterno.
              </p>
            </div>

            {error ? (
              <div id="org-admin-login-error" className="auth-alert mt-6 px-4 py-3" role="alert">
                <p className="text-sm">{error}</p>
              </div>
            ) : null}

            <form className="mt-8" onSubmit={handleSubmit} aria-describedby={error ? "org-admin-login-error" : undefined}>
              <div>
                <label htmlFor="org-admin-email" className="auth-label block text-sm font-semibold">
                  Email
                </label>
                <input
                  id="org-admin-email"
                  className="auth-input theme-input mt-1.5 w-full rounded-xl px-4 py-3 text-base outline-none"
                  type="email"
                  placeholder="admin@associazione.it"
                  autoComplete="email"
                  value={email}
                  onChange={(e) => setEmail(e.target.value)}
                />
              </div>

              <button
                className="btn-primary mt-7 w-full py-3 text-base"
                type="submit"
                disabled={!canSubmit}
                aria-busy={submitting}
                data-component="org-admin-login-submit"
              >
                {submitting ? "Invio in corso..." : "Ricevi link e codice"}
              </button>
            </form>

            <p className="auth-kicker mt-6 text-center text-xs leading-5">
              Accesso riservato agli amministratori delle associazioni affiliate.
            </p>

            <div className="auth-divider mt-6 border-t pt-4">
              <Link className="auth-link text-sm font-semibold" to="/">
                &larr; Torna alla home
              </Link>
            </div>
          </div>
          {imagePanel}
        </div>
      </div>
    </section>
  );
};

export default OrgAdminLogin;
