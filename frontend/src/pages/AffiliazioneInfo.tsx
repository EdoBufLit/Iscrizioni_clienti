import { useEffect } from "react";
import { Link } from "react-router-dom";
import { AFFILIATION_DOCUMENTS } from "../lib/affiliationDocuments";
import { AFFILIATION_TERMS_PATH } from "../lib/affiliationTerms";
import { applySeo } from "../lib/seo";
import { publicUploadHint } from "../lib/uploadValidation";

const AffiliazioneInfo = () => {
  useEffect(() => {
    applySeo({
      title: "Informazioni Affiliazione",
      description:
        "Scopri documenti richiesti, passaggi e condizioni per avviare l'affiliazione della tua associazione ad ASSONAM.",
      canonicalPath: "/affiliazione-info",
    });
  }, []);

  return (
    <div className="space-y-16 py-16">
      <section data-reveal="fade-up">
        <div className="container-shell">
          <div className="surface-strong landing-panel">
            <p className="section-title">Affiliazione Club</p>
            <h1 className="section-heading">Attiva la tua associazione su ASSONAM</h1>
            <p className="section-subtitle">
              Procedura rapida, documenti verificati e onboarding operativo per segreteria e soci.
            </p>
            <div className="landing-inline-cta">
              <Link className="btn-primary" to="/affiliazione">
                Inizia Affiliazione
              </Link>
              <Link className="btn-ghost" to="/contatti">
                Parla con il team
              </Link>
            </div>
          </div>
        </div>
      </section>

      <section id="documenti" className="scroll-mt-24" aria-labelledby="affiliation-documents-heading">
        <div className="container-shell">
          <div className="surface-strong landing-panel">
            <h2 id="affiliation-documents-heading" className="section-heading">Documenti da preparare</h2>
            <p className="section-subtitle mt-3">
              Carica questi file al passaggio Documenti della richiesta di affiliazione. {publicUploadHint}.
            </p>
            <ul role="list" className="mt-5 grid gap-2 sm:grid-cols-2">
              {AFFILIATION_DOCUMENTS.map(({ type, label }) => (
                <li
                  key={type}
                  className="flex min-w-0 items-start gap-3 rounded-xl border border-[var(--theme-border)] bg-[var(--theme-surface-2)] px-4 py-3 font-semibold leading-snug text-[var(--theme-text)]"
                >
                  <span className="shrink-0 text-[var(--theme-brand)]" aria-hidden="true">✓</span>
                  <span className="min-w-0 break-words">{label}</span>
                </li>
              ))}
            </ul>
          </div>
        </div>
      </section>

      <section data-reveal="fade-up">
        <div className="container-shell">
          <div className="surface-strong landing-panel">
            <h2 className="section-heading">Quota annuale di affiliazione</h2>
            <p className="section-subtitle">
              La quota comprende esclusivamente l’uso della piattaforma per il tesseramento digitale.
              L’importo è indicato nel wizard di affiliazione.
            </p>
            <div className="landing-inline-cta">
              <Link className="btn-primary" to="/affiliazione">
                Vai al Wizard di Affiliazione
              </Link>
              <Link className="btn-ghost" to={AFFILIATION_TERMS_PATH}>
                Condizioni di affiliazione
              </Link>
            </div>
          </div>
        </div>
      </section>
    </div>
  );
};

export default AffiliazioneInfo;
