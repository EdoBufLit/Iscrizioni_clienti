import { useEffect } from "react";
import { Link } from "react-router-dom";
import { AFFILIATION_TERMS_PATH, AFFILIATION_TERMS_VERSION } from "../lib/affiliationTerms";
import { applySeo } from "../lib/seo";

const termsTitle = "Condizioni d’uso per l’affiliazione";
const termsDate = new Intl.DateTimeFormat("it-IT", {
  dateStyle: "long",
  timeZone: "UTC",
}).format(new Date(AFFILIATION_TERMS_VERSION));

export default function CondizioniAffiliazione() {
  useEffect(() => {
    applySeo({
      title: termsTitle,
      description: "Quota annuale per il tesseramento digitale e condizioni del Modulo Comunicazioni facoltativo.",
      canonicalPath: AFFILIATION_TERMS_PATH,
    });
  }, []);

  return (
    <div className="container-shell py-12 sm:py-16">
      <article className="surface-strong mx-auto max-w-3xl space-y-8 rounded-3xl px-6 py-8 sm:px-10 sm:py-12">
        <header className="space-y-3">
          <h1 className="text-3xl font-bold tracking-tight text-[var(--theme-text)] sm:text-4xl">{termsTitle}</h1>
          <p className="text-sm text-[var(--theme-text-muted)]">
            Versione del <time dateTime={AFFILIATION_TERMS_VERSION}>{termsDate}</time>
          </p>
        </header>

        <section className="space-y-3 leading-relaxed text-[var(--theme-text)]" aria-labelledby="condizioni-tesseramento">
          <h2 id="condizioni-tesseramento" className="text-xl font-semibold">Quota annuale e tesseramento digitale</h2>
          <p>
            La quota annuale corrente è di <strong>300 € all’anno</strong> e comprende esclusivamente
            l’accesso alla piattaforma ASSONAM per il tesseramento digitale.
          </p>
          <p>
            L’importo applicabile è quello indicato nel riepilogo della pratica. Le richieste già inviate
            o con pagamento online già avviato mantengono l’importo riportato nel loro riepilogo.
          </p>
        </section>

        <section className="space-y-3 leading-relaxed text-[var(--theme-text)]" aria-labelledby="condizioni-comunicazioni">
          <h2 id="condizioni-comunicazioni" className="text-xl font-semibold">Modulo Comunicazioni</h2>
          <p>
            Il Modulo Comunicazioni è un servizio facoltativo a pagamento, da richiedere separatamente.
            ASSONAM concorda il prezzo e le condizioni con l’associazione e attiva il modulo dopo la sua conferma.
          </p>
          <p>
            Il modulo offre strumenti per campagne email, moduli, sondaggi e comunicazioni via WhatsApp.
            Le notifiche di servizio sulla pratica di affiliazione e sul tesseramento sono inviate nell’ambito
            dei rispettivi flussi.
          </p>
        </section>

        <Link className="btn-ghost inline-flex" to="/affiliazione-info">Informazioni sull’affiliazione</Link>
      </article>
    </div>
  );
}
