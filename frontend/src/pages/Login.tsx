import { FormEvent, useEffect, useRef, useState } from "react";
import { Link, useNavigate, useSearchParams } from "react-router-dom";
import { fetchWhoAmI, loginWithPassword, MemberLoginError, requestMagicLink } from "../lib/api";
import { applySeo } from "../lib/seo";
import { useAnnualPlatformPreviewEnabled } from "../lib/annualPlatformPreview";

const Login = () => {
  const navigate = useNavigate();
  const annualPreview = useAnnualPlatformPreviewEnabled();
  const [searchParams] = useSearchParams();
  const personalLogin = searchParams.get("personal") === "1";
  const joinNotice = searchParams.get("joined");
  const [email, setEmail] = useState("");
  const [password, setPassword] = useState("");
  const [mode, setMode] = useState<"password" | "magic">("password");
  const [sent, setSent] = useState(false);
  const [error, setError] = useState("");
  const [passwordRejected, setPasswordRejected] = useState(false);
  const [submitting, setSubmitting] = useState(false);
  const sentHeadingRef = useRef<HTMLHeadingElement | null>(null);

  useEffect(() => {
    applySeo({
      title: "Accedi",
      description:
        "Accedi all'area riservata ASSONAM per monitorare iscrizione, documenti e stato tessera.",
      canonicalPath: "/login",
      noindex: true,
    });
  }, []);

  useEffect(() => {
    if (personalLogin) return;
    let active = true;
    fetchWhoAmI()
      .then((whoAmI) => {
        if (active && whoAmI.authenticated && whoAmI.redirect_to) {
          navigate(whoAmI.redirect_to, { replace: true });
        }
      })
      .catch(() => {});
    return () => { active = false; };
  }, [navigate, personalLogin]);

  useEffect(() => {
    if (!sent) return;
    const frameId = window.requestAnimationFrame(() => sentHeadingRef.current?.focus());
    return () => window.cancelAnimationFrame(frameId);
  }, [sent]);

  const canSubmit =
    email.trim().length > 0 &&
    !submitting &&
    (mode === "magic" || password.length > 0);

  const changeMode = () => {
    setError("");
    setPasswordRejected(false);
    setPassword("");
    setMode(current => current === "password" ? "magic" : "password");
  };

  const rejectPassword = () => {
    setError("Password errata.");
    setPasswordRejected(true);
  };

  const handleSubmit = async (event: FormEvent) => {
    event.preventDefault();
    if (!canSubmit) return;

    setSubmitting(true);
    setError("");
    setPasswordRejected(false);
    try {
      if (mode === "password") {
        const result = await loginWithPassword(email.trim(), password);
        if (result.authenticated) {
          navigate("/dashboard");
          return;
        }
        rejectPassword();
      } else {
        await requestMagicLink(email.trim());
        setSent(true);
      }
    } catch (requestError) {
      const status = requestError instanceof MemberLoginError ? requestError.status : null;
      if (mode === "password" && status === 401) {
        rejectPassword();
      } else if (status === 429) {
        setError("Troppi tentativi. Attendi un minuto e riprova.");
      } else if (status === 403) {
        setError("L’account non è attivo.");
      } else {
        setError("Accesso non disponibile. Riprova tra poco.");
      }
    } finally {
      setSubmitting(false);
    }
  };

  if (sent) {
    return (
      <section className="auth-page" data-reveal="fade-up">
        <div className="container-shell w-full">
          <div className="auth-shell mx-auto max-w-3xl p-8 md:p-10">
            {!annualPreview && <p className="section-title">Area riservata</p>}
            <h1 ref={sentHeadingRef} className="auth-title text-3xl font-semibold tracking-tight" tabIndex={-1}>Controlla la tua email</h1>
            <p className="auth-copy mt-5 max-w-2xl text-sm leading-7" role="status">
              Se l'indirizzo è associato a un account, riceverai un link di accesso sicuro entro
              pochi istanti.
            </p>
            <div className="mt-8 flex flex-wrap gap-3">
              <button
                className="btn-primary px-6 py-2.5"
                type="button"
                onClick={() => setSent(false)}
              >
                Inserisci un'altra email
              </button>
              <Link className="btn-ghost px-6 py-2.5" to="/">
                Torna alla home
              </Link>
            </div>
          </div>
        </div>
      </section>
    );
  }

  return (
    <section className="auth-page" data-reveal="fade-up">
      <div className="container-shell w-full">
        <div className="auth-shell mx-auto grid max-w-5xl md:grid-cols-2">
          <div className="auth-panel p-8 md:p-10">
            {!annualPreview && <p className="section-title">Area riservata</p>}
            <h1 className="auth-title text-3xl font-semibold tracking-tight">
              {annualPreview ? (mode === "password" ? "Bentornato." : "Accedi senza password") : "Accedi al portale soci"}
            </h1>
            <p className="auth-copy login-description mt-4 text-sm leading-7">
              {annualPreview
                ? (mode === "password" ? "Accedi alla tua area riservata." : "Ricevi un link di accesso al tuo indirizzo email.")
                : "Inserisci le credenziali oppure richiedi un link di accesso via email."}
            </p>

            {error ? (
              <div className="auth-alert mt-6 px-4 py-3 text-sm">
                <p id="login-error" role="alert">{error}</p>
                {passwordRejected && (
                  <>
                    <p className="mt-1">Se non ricordi la password, puoi accedere con un link via email.</p>
                    <button className="auth-link inline-flex min-h-11 items-center font-semibold" type="button" onClick={changeMode}>
                      Usa link via email
                    </button>
                  </>
                )}
              </div>
            ) : null}

            {joinNotice === "confirm" && <p className="mt-4 text-sm" role="status">Controlla la tua email per collegare l’iscrizione al tuo account.</p>}
            {joinNotice === "pending" && <p className="mt-4 text-sm" role="status">Email confermata. Potrai accedere appena l’associazione approverà l’iscrizione.</p>}
            <form className="login-form mt-7 space-y-4" onSubmit={handleSubmit} aria-describedby={error ? "login-error" : undefined}>
              <div>
                <label htmlFor="login-email" className="auth-label text-sm font-semibold">
                  Email
                </label>
                <input
                  id="login-email"
                  className="auth-input theme-input mt-2 w-full rounded-xl px-4 py-3 text-base"
                  type="email"
                  autoComplete="email"
                  placeholder="nome@esempio.it"
                  value={email}
                  onChange={(event) => setEmail(event.target.value)}
                  required
                />
              </div>

              {mode === "password" ? (
                <div>
                  <label htmlFor="login-password" className="auth-label text-sm font-semibold">
                    Password
                  </label>
                  <input
                    id="login-password"
                    className="auth-input theme-input mt-2 w-full rounded-xl px-4 py-3 text-base"
                    type="password"
                    autoComplete="current-password"
                    placeholder="La tua password"
                    value={password}
                    aria-invalid={passwordRejected}
                    onChange={(event) => setPassword(event.target.value)}
                    required
                  />
                </div>
              ) : null}

              <button
                className="btn-primary mt-2 w-full py-3 text-base"
                type="submit"
                disabled={!canSubmit}
                data-component="login-submit"
                aria-busy={submitting}
              >
                {submitting
                  ? "Accesso in corso..."
                  : mode === "password"
                    ? "Accedi"
                    : "Ricevi link di accesso"}
              </button>
            </form>

            <div className="login-secondary mt-4 flex flex-wrap items-center justify-between gap-3 text-xs">
              {!passwordRejected && <button
                className="auth-link inline-flex min-h-11 items-center text-sm font-semibold"
                type="button"
                onClick={changeMode}
                disabled={submitting}
              >
                {annualPreview && mode === "password" ? "Accedi senza password" : mode === "password" ? "Usa link via email" : "Usa password"}
              </button>}
              {mode === "password" ? (
                <button
                  className="auth-link auth-link--accent inline-flex min-h-11 items-center text-sm font-semibold"
                  type="button"
                  onClick={() => {
                    const query = email.trim()
                      ? `?email=${encodeURIComponent(email.trim())}`
                      : "";
                    navigate(`/recupera-password${query}`);
                  }}
                >
                  Password dimenticata?
                </button>
              ) : null}
            </div>

            {annualPreview ? <details className="annual-auth__admin-links">
              <summary>Accesso amministratori</summary>
              <nav aria-label="Accessi amministrativi">
                <Link className="auth-link" to="/org-admin/login">Admin Associazione</Link>
                <Link className="auth-link" to="/super-admin/login">Super Admin</Link>
              </nav>
            </details> : <div className="auth-divider auth-copy mt-6 border-t pt-4 text-xs">
              Accessi amministrativi:{" "}
              <Link className="auth-link font-semibold" to="/super-admin/login">
                Super Admin
              </Link>{" "}
              ·{" "}
              <Link className="auth-link font-semibold" to="/org-admin/login">
                Admin Associazione
              </Link>
            </div>}
          </div>

          {!annualPreview && <div className="auth-media hidden min-h-[24rem] md:block">
            <img
              src={`${import.meta.env.BASE_URL}studio-commercialista_800x504.jpg`}
              alt=""
              className="auth-media__image"
              aria-hidden="true"
            />
            <div className="auth-media__overlay" />
            <div className="auth-media__content flex h-full flex-col justify-end p-10">
              <p className="auth-media__eyebrow text-sm font-semibold">ASSONAM</p>
              <p className="mt-3 text-2xl font-semibold leading-tight text-white">
                Accesso protetto per soci e flussi associativi.
              </p>
              <p className="auth-media__copy mt-4 max-w-sm text-sm leading-7">
                Stato pratica, documenti e tessera disponibili in un ambiente unico.
              </p>
            </div>
          </div>}
        </div>
      </div>
    </section>
  );
};

export default Login;
