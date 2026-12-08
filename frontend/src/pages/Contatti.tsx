import { useEffect } from "react";
import { Link } from "react-router-dom";
import { applySeo } from "../lib/seo";
import "./Contatti.css";

const EMAIL = "asso.nam@email.it";
const PHONE = "+39 06 3972 4643";

const Contatti = () => {
  useEffect(() => {
    applySeo({
      title: "Contatti",
      description: "Contatta la segreteria di ASSO.N.A.M. a Roma per iscrizioni, affiliazioni e pratiche in corso.",
      canonicalPath: "/contatti",
      structuredData: {
        "@context": "https://schema.org",
        "@type": "ContactPage",
        name: "Contatti ASSO.N.A.M.",
        url: "https://assonam.it/contatti",
      },
    });
  }, []);

  return (
    <section className="container-shell public-contacts" aria-labelledby="public-contacts-title">
      <header className="public-contacts__intro">
        <p>Contatti</p>
        <h1 id="public-contacts-title">Parla con la segreteria</h1>
        <p>Per servizi, iscrizioni o pratiche in corso. Rispondiamo in ordine di arrivo.</p>
      </header>

      <div className="public-contacts__grid">
        <article className="public-contacts__card public-contacts__card--primary">
          <h2>Scrivici</h2>
          <a className="public-contacts__value" href={`mailto:${EMAIL}`}>{EMAIL}</a>
          <p>Per richieste operative e informazioni sui servizi.</p>
        </article>
        <article className="public-contacts__card">
          <h2>Chiamaci</h2>
          <a className="public-contacts__value" href={`tel:${PHONE.replace(/\s/g, "")}`}>{PHONE}</a>
          <p>Negli orari di apertura della segreteria.</p>
        </article>
        <article className="public-contacts__card">
          <h2>Sede operativa</h2>
          <address className="public-contacts__value">Via Sambucuccio d’Alando, 10 – 00162 Roma (RM)</address>
          <p>Ricevimento solo su appuntamento.</p>
        </article>
        <article className="public-contacts__card">
          <h2>Orari</h2>
          <p className="public-contacts__value">Lunedì–venerdì, 9:00–13:00 / 14:30–18:00</p>
          <p>Chiuso nei festivi nazionali.</p>
        </article>
      </div>

      <div className="public-contacts__enrollment">
        <div>
          <h2>Vuoi iscriverti come socio?</h2>
          <p>Cerca la tua associazione e completa l’iscrizione online.</p>
        </div>
        <Link className="public-contacts__action" to="/associazioni">Trova la tua associazione</Link>
      </div>
    </section>
  );
};

export default Contatti;
