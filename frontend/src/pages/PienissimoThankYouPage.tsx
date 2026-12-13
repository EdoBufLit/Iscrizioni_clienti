import { FormEvent, useEffect, useMemo, useState } from "react";
import { Link, useLocation, useParams, useSearchParams } from "react-router-dom";
import AppleWalletButton from "../components/cards/AppleWalletButton";
import { EmailDomainReview, useEmailDomainReview } from "../components/ui/EmailDomainReview";
import {
  fetchPublicOrganizationInfo,
  ingestPienissimoMember,
  type PienissimoIngestResponse,
} from "../lib/api";
import { applySeo } from "../lib/seo";
import "./PienissimoThankYouPage.css";

type SubmitStatus = "idle" | "loading" | "success" | "error";

const EMAIL_REGEX = /^[^\s@]+@[^\s@]+\.[^\s@]+$/;

const PienissimoThankYouPage = () => {
  const { orgSlug } = useParams<{ orgSlug: string }>();
  const [searchParams] = useSearchParams();
  const { hash } = useLocation();

  const [email, setEmail] = useState("");
  const emailReview = useEmailDomainReview(email, "pienissimo-email");
  const [firstName, setFirstName] = useState("");
  const [lastName, setLastName] = useState("");
  const [status, setStatus] = useState<SubmitStatus>("idle");
  const [errorMessage, setErrorMessage] = useState("");
  const [emailError, setEmailError] = useState("");
  const [clubDisplayName, setClubDisplayName] = useState("Associazione");
  const [cardLogoUrl, setCardLogoUrl] = useState<string | null>(null);
  const [walletEnabled, setWalletEnabled] = useState(false);
  const [successData, setSuccessData] = useState<PienissimoIngestResponse | null>(null);

  useEffect(() => {
    applySeo({
      title: "Conferma tessera digitale",
      description: "Conferma i tuoi dati per ricevere e scaricare la tessera associativa.",
      canonicalPath: window.location.pathname,
      noindex: true,
    });
  }, []);

  useEffect(() => {
    let active = true;
    if (!orgSlug) return () => { active = false; };

    fetchPublicOrganizationInfo(orgSlug)
      .then((payload) => {
        if (!active) return;
        setClubDisplayName(payload.club_display_name || payload.name || "Associazione");
        setCardLogoUrl(payload.card_logo_url ?? null);
        setWalletEnabled(Boolean(payload.wallet_enabled));
      })
      .catch(() => {
        if (!active) return;
        setClubDisplayName("Associazione");
        setCardLogoUrl(null);
        setWalletEnabled(false);
      });

    return () => { active = false; };
  }, [orgSlug]);

  const normalizedEmail = useMemo(() => email.trim().toLowerCase(), [email]);
  const queryCardToken = useMemo(() => {
    const raw = (searchParams.get("card_token") ?? "").trim();
    return raw || null;
  }, [searchParams]);
  const queryStatus = useMemo(
    () => (searchParams.get("status") ?? "").trim().toLowerCase(),
    [searchParams],
  );
  const queryWalletEnabled = searchParams.get("wallet") === "1";
  const isEmailValid = EMAIL_REGEX.test(normalizedEmail);
  const isLoading = status === "loading";
  const isSuccess = status === "success" || Boolean(queryCardToken);
  const ingestStatus = successData?.status ?? (queryCardToken ? (queryStatus || "already_issued") : null);
  const isAlreadyIssued = ingestStatus === "already_issued" || ingestStatus === "active_card";
  const isGoldenAge = ["oasi-2", "golden-age-club"].includes((orgSlug || "").toLowerCase());

  const canSubmit = Boolean(orgSlug) && !isLoading && normalizedEmail.length > 0 && isEmailValid;
  const updateEmail = (value: string) => {
    setEmail(value);
    setEmailError("");
  };

  const handleSubmit = async (event: FormEvent) => {
    event.preventDefault();

    if (!orgSlug) {
      setStatus("error");
      setErrorMessage("Associazione non trovata nel link.");
      return;
    }
    if (!normalizedEmail || !isEmailValid) {
      setEmailError("Inserisci una email valida.");
      return;
    }
    if (!emailReview.requireConfirmation()) return;

    setStatus("loading");
    setErrorMessage("");
    setEmailError("");
    setSuccessData(null);

    const payload: {
      email: string;
      external_customer_id: string;
      first_name?: string;
      last_name?: string;
    } = {
      email: normalizedEmail,
      external_customer_id: `email:${normalizedEmail}`,
    };

    const cleanFirstName = firstName.trim();
    const cleanLastName = lastName.trim();
    if (cleanFirstName) payload.first_name = cleanFirstName;
    if (cleanLastName) payload.last_name = cleanLastName;

    try {
      const result = await ingestPienissimoMember(orgSlug, payload);
      setSuccessData(result);
      setWalletEnabled(Boolean(result.wallet_enabled));
      setStatus("success");
    } catch (error) {
      const message = error instanceof Error ? error.message : "Errore temporaneo. Riprova.";
      if (message.toLowerCase().includes("email valida")) {
        setStatus("error");
        setEmailError("Inserisci una email valida.");
        return;
      }
      setStatus("error");
      setErrorMessage(message);
    }
  };

  // Build URLs relative to the current origin to avoid HTTP/HTTPS mixed-content blocks.
  // The backend may return http:// absolute URLs even when the page is served over https://.
  const token = successData?.card_verification_token ?? queryCardToken;
  const downloadUrl =
    successData?.download_pdf_url ??
    (token ? `/api/cards/${token}/download.pdf` : successData?.card_download_url ?? null);
  const verifyUrl =
    successData?.verify_url ??
    (token ? `/api/cards/verify/${token}` : successData?.card_verification_url ?? null);
  const walletGoogleUrl =
    successData?.card_wallet_google_url ??
    (queryWalletEnabled ? "/wallet/google/add" : null);
  const appleWalletToken = new URLSearchParams(hash.slice(1)).get("apple_wallet_token");
  const appleWalletUrl = successData?.card_wallet_apple_url ??
    (appleWalletToken ? `/api/cards/${encodeURIComponent(appleWalletToken)}/wallet/apple` : null);
  const effectiveWalletEnabled = successData
    ? Boolean(successData.wallet_enabled)
    : (queryWalletEnabled || walletEnabled);

  return (
    <section className="pt-28 pb-16" data-reveal="fade-up">
      <div className="container-shell">
        <div className="surface-strong mx-auto max-w-[32rem] p-6 sm:p-8">

          {/* ── Branding header ── */}
          <div className="mb-6 flex flex-col items-center gap-3 sm:flex-row sm:items-center sm:gap-4">
            {cardLogoUrl && (
              <div
                className="inline-flex items-center justify-center"
                style={isGoldenAge ? undefined : {
                  background: "rgba(0,0,0,0.65)",
                  border: "1px solid rgba(255,255,255,0.12)",
                  borderRadius: 14,
                  padding: "10px 12px",
                  backdropFilter: "blur(8px)",
                  WebkitBackdropFilter: "blur(8px)",
                }}
              >
                <img
                  src={cardLogoUrl}
                  alt={`Logo ${clubDisplayName}`}
                  className={`object-contain${isGoldenAge ? " golden-age-confirmation-logo" : ""}`}
                  style={{
                    height: isGoldenAge ? "clamp(100px, 25vw, 140px)" : "clamp(48px, 10vw, 72px)",
                    maxWidth: "clamp(120px, 40vw, 230px)",
                    minWidth: 90,
                    minHeight: 40,
                  }}
                  loading="lazy"
                />
              </div>
            )}
            <div className="text-center sm:text-left">
              <h1 className="text-2xl font-bold leading-tight text-neutral-900 sm:text-3xl">
                {clubDisplayName}
              </h1>
              <p className="mt-1 text-sm text-neutral-500">Tessera associativa digitale</p>
            </div>
          </div>

          {isSuccess ? (
            /* ── Success state ── */
            <div className="space-y-4">
              <div className="rounded-xl border border-[#c6a04f]/30 bg-[#2d0015]/5 px-4 py-4" role="status">
                <p className="text-base font-semibold text-neutral-800">
                  {isAlreadyIssued
                    ? "Hai già una tessera attiva. Puoi scaricarla o verificarla qui."
                    : "Tessera pronta! Scaricala in PDF o verificala."}
                </p>
                <p className="mt-1 text-sm text-neutral-500">
                  {isAlreadyIssued
                    ? "Usa i pulsanti qui sotto per scaricare o verificare la tessera già emessa."
                    : "Ti abbiamo inviato un'email con la tessera. Se non la ricevi entro 5 minuti, controlla Spam/Promozioni."}
                </p>
              </div>

              {downloadUrl && (
                <a
                  className="btn-primary inline-flex min-h-11 w-full items-center justify-center py-3 text-sm"
                  href={downloadUrl}
                >
                  Scarica tessera (PDF)
                </a>
              )}

              {verifyUrl && (
                <a
                  className="inline-flex min-h-11 w-full items-center justify-center rounded-xl border border-neutral-300 bg-white px-4 py-3 text-sm font-semibold text-neutral-700 hover:bg-neutral-50"
                  href={verifyUrl}
                  target="_blank"
                  rel="noopener noreferrer"
                >
                  Verifica tessera
                </a>
              )}

              {/* Wallet links — only show if actually enabled */}
              {effectiveWalletEnabled && walletGoogleUrl && (
                <div>
                  {walletGoogleUrl && (
                    <a
                      className="btn-secondary inline-flex min-h-11 w-full items-center justify-center rounded-xl px-4 py-3 text-sm font-semibold"
                      href={walletGoogleUrl}
                      target="_blank"
                      rel="noopener noreferrer"
                    >
                      Aggiungi a Google Wallet
                    </a>
                  )}
                </div>
              )}
              <AppleWalletButton href={appleWalletUrl} />
            </div>
          ) : (
            /* ── Form ── */
            <form className="space-y-4" onSubmit={handleSubmit} noValidate>
              <p className="text-sm leading-7 text-neutral-600">
                Inserisci i tuoi dati per ricevere e scaricare la tessera associativa.
              </p>

              {errorMessage && (
                <div className="rounded-xl border border-red-200 bg-red-50 px-4 py-3 text-sm text-red-700" role="alert">
                  {errorMessage}
                </div>
              )}

              <div>
                <label htmlFor="pienissimo-email" className="text-sm font-semibold text-neutral-700">
                  Email
                </label>
                <input
                  id="pienissimo-email"
                  className="theme-input mt-2 w-full rounded-xl border px-4 py-2.5 text-sm"
                  type="email"
                  autoComplete="email"
                  required
                  value={email}
                  disabled={isLoading}
                  onChange={(event) => updateEmail(event.target.value)}
                  placeholder="nome@esempio.it"
                  aria-invalid={emailError ? "true" : "false"}
                  aria-describedby={[emailError ? "pienissimo-email-error" : undefined, emailReview.descriptionId].filter(Boolean).join(" ") || undefined}
                />
                {emailError && <p id="pienissimo-email-error" className="mt-1 text-xs text-red-600">{emailError}</p>}
                <EmailDomainReview review={emailReview} onChange={updateEmail} />
              </div>

              <div>
                <label htmlFor="pienissimo-first-name" className="text-sm font-semibold text-neutral-700">
                  Nome <span className="font-normal text-neutral-500">(opzionale)</span>
                </label>
                <input
                  id="pienissimo-first-name"
                  className="theme-input mt-2 w-full rounded-xl border px-4 py-2.5 text-sm"
                  type="text"
                  autoComplete="given-name"
                  value={firstName}
                  disabled={isLoading}
                  onChange={(event) => setFirstName(event.target.value)}
                />
              </div>

              <div>
                <label htmlFor="pienissimo-last-name" className="text-sm font-semibold text-neutral-700">
                  Cognome <span className="font-normal text-neutral-500">(opzionale)</span>
                </label>
                <input
                  id="pienissimo-last-name"
                  className="theme-input mt-2 w-full rounded-xl border px-4 py-2.5 text-sm"
                  type="text"
                  autoComplete="family-name"
                  value={lastName}
                  disabled={isLoading}
                  onChange={(event) => setLastName(event.target.value)}
                />
              </div>

              <button
                className="btn-primary mt-2 w-full py-3 text-sm"
                type="submit"
                disabled={!canSubmit}
                aria-busy={isLoading}
              >
                {isLoading ? (
                  <span className="inline-flex items-center gap-2">
                    <span className="h-4 w-4 animate-spin rounded-full border-2 border-white/30 border-t-white" aria-hidden="true" />
                    Elaborazione...
                  </span>
                ) : (
                  "Ricevi e scarica la tessera"
                )}
              </button>
            </form>
          )}

          <p className="mt-5 text-xs leading-6 text-neutral-500">
            Se non ricevi l&#39;email entro 5 minuti, controlla Spam o Promozioni.
          </p>
          <p className="mt-2 text-sm">
            <Link className="font-semibold text-brand hover:text-brand-dark" to="/contatti">
              Contatta l&#39;associazione
            </Link>
          </p>
        </div>
      </div>
    </section>
  );
};

export default PienissimoThankYouPage;
