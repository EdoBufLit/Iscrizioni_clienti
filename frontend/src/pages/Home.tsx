import { useCallback, useEffect, useRef, useState } from "react";
import { Link } from "react-router-dom";
import PublicFaqAccordion, {
  type PublicFaqItem,
} from "../components/public/PublicFaqAccordion";
import { trackUiEvent } from "../lib/tracking";
import { applySeo } from "../lib/seo";
import { fetchPlatformStats, type PlatformStats } from "../lib/api";
import MemberCardPreview from "../components/cards/MemberCardPreview";
import { CONNESSIONI_2027 } from "../lib/cardIdentity";
import PublicPlatformDemo from "../components/public/PublicPlatformDemo";
import { useStatePlatformCapabilities } from "../hooks/useStatePlatformCapabilities";
import { connessioni2027, hasAnnualEditionStarted } from "../themes/annualEdition";
import "./Home.css";

const EMPTY_PLATFORM_STATS: PlatformStats = {
  organizations: 0,
  members: 0,
  cities: 0,
};

const AFFILIATION_STEPS = [
  {
    title: "Dati Associazione",
    description:
      "Inserisci i riferimenti dell'associazione e conferma i contatti amministrativi principali.",
  },
  {
    title: "Documenti e Cariche",
    description:
      "Carica la documentazione richiesta e indica presidente, segreteria e responsabili operativi.",
  },
  {
    title: "Pagamento e invio",
    description:
      "Seleziona il metodo di pagamento disponibile, conferma i dati e invia la richiesta ad ASSONAM.",
  },
] as const;

const FAQ_ITEMS: PublicFaqItem[] = [
  {
    question: "Quanto tempo serve?",
    answer:
      "La compilazione completa richiede in media 10 minuti se hai già i documenti pronti.",
  },
  {
    question: "Quali documenti servono?",
    answer:
      "Ti chiederemo i documenti associativi principali e i riferimenti delle cariche in corso.",
  },
  {
    question: "Posso pagare con bonifico o contanti?",
    answer:
      "Il pagamento viene gestito nel wizard secondo i metodi disponibili per la tua procedura.",
  },
  {
    question: "Quando viene attivato l'account?",
    answer:
      "L'attivazione avviene dopo la verifica amministrativa dei documenti inviati.",
  },
  {
    question: "Cosa succede dopo l'invio?",
    answer:
      "Ricevi una conferma immediata e potrai seguire lo stato della richiesta fino alla validazione finale.",
  },
];

const Home = () => {
  const annualEditionStarted = hasAnnualEditionStarted();
  const { capabilities, loading: capabilitiesLoading } = useStatePlatformCapabilities();
  const [isDemoModalOpen, setIsDemoModalOpen] = useState(false);
  const closeDemo = useCallback(() => setIsDemoModalOpen(false), []);
  const [platformStats, setPlatformStats] = useState<PlatformStats>(EMPTY_PLATFORM_STATS);
  const [platformStatsLoaded, setPlatformStatsLoaded] = useState(false);
  const [animatedStats, setAnimatedStats] = useState<PlatformStats>(EMPTY_PLATFORM_STATS);
  const [shouldAnimateStats, setShouldAnimateStats] = useState(false);
  const socialProofRef = useRef<HTMLElement>(null);
  const hasAnimatedStatsRef = useRef(false);
  const affiliazioneEnabled = capabilities?.affiliazioneEnabled === true;
  const showAffiliazioneCta = !capabilitiesLoading && affiliazioneEnabled;

  useEffect(() => {
    applySeo({
      title: "ASSO.N.A.M.",
      description:
        "Piattaforma ASSONAM per affiliazione associazioni, iscrizioni soci e gestione area riservata.",
      canonicalPath: "/",
      structuredData: [
        {
          "@context": "https://schema.org",
          "@type": "Organization",
          name: "ASSO.N.A.M. - Associazione Nazionale Arti e Mestieri",
          url: "https://assonam.it",
          logo: "https://assonam.it/logo.jpg",
          address: {
            "@type": "PostalAddress",
            streetAddress: "Via Sambucuccio d'Alando, 10",
            addressLocality: "Roma",
            postalCode: "00162",
            addressRegion: "RM",
            addressCountry: "IT",
          },
          telephone: "+390639724643",
          email: "asso.nam@email.it",
        },
      ],
    });
  }, []);

  useEffect(() => {
    let cancelled = false;
    fetchPlatformStats().then(stats => {
      if (!cancelled) { setPlatformStats(stats); setPlatformStatsLoaded(true); }
    }).catch(() => { /* Unavailable statistics stay undisplayed. */ });
    return () => { cancelled = true; };
  }, []);

  useEffect(() => {
    if (typeof window === "undefined") return;
    if (!socialProofRef.current) return;

    if (!("IntersectionObserver" in window)) {
      setShouldAnimateStats(true);
      return;
    }

    const observer = new IntersectionObserver(
      (entries) => {
        if (!entries.some((entry) => entry.isIntersecting)) return;
        setShouldAnimateStats(true);
        observer.disconnect();
      },
      { threshold: 0.2, rootMargin: "0px 0px -10% 0px" },
    );
    observer.observe(socialProofRef.current);
    return () => observer.disconnect();
  }, []);

  useEffect(() => {
    if (!platformStatsLoaded) return;
    if (!shouldAnimateStats || hasAnimatedStatsRef.current) return;

    if (
      typeof window !== "undefined" &&
      window.matchMedia?.("(prefers-reduced-motion: reduce)").matches
    ) {
      hasAnimatedStatsRef.current = true;
      setAnimatedStats(platformStats);
      return;
    }

    hasAnimatedStatsRef.current = true;
    const durationMs = 1000;
    let raf = 0;
    let startAt = 0;

    const tick = (now: number) => {
      if (!startAt) startAt = now;
      const progress = Math.min((now - startAt) / durationMs, 1);
      const eased = 1 - Math.pow(1 - progress, 3);
      setAnimatedStats({
        organizations: Math.round(platformStats.organizations * eased),
        members: Math.round(platformStats.members * eased),
        cities: Math.round(platformStats.cities * eased),
      });
      if (progress < 1) {
        raf = window.requestAnimationFrame(tick);
      }
    };

    raf = window.requestAnimationFrame(tick);
    return () => window.cancelAnimationFrame(raf);
  }, [platformStats, platformStatsLoaded, shouldAnimateStats]);

  const handleAffiliaHeroClick = (source: string) => {
    trackUiEvent("click_affiliazione_cta_hero", { source });
  };

  const platformStatCards = [
    { key: "organizations", label: "Associazioni affiliate", value: animatedStats.organizations },
    { key: "members", label: "Soci registrati", value: animatedStats.members },
    { key: "cities", label: "Città attive", value: animatedStats.cities },
  ] as const;
  return (
    <div className="public-home text-slate-900">
      <section className="home-hero" id="top" aria-labelledby="home-hero-title">
        <img
          className="home-hero__mark"
          src={`${import.meta.env.BASE_URL}assonam-hero-mark.svg`}
          width={980}
          height={764}
          alt=""
        />
        <div className="container-shell home-hero__content">
          <div className="home-hero__intro">
            <p className="home-hero__eyebrow">ASSO.N.A.M. · Piattaforma per associazioni e soci</p>
            <h1 id="home-hero-title">
              La piattaforma digitale per <span>associazioni e soci</span>
            </h1>
            <p className="home-hero__summary">
              Tessere, iscrizioni, gestione soci e affiliazione, in un unico spazio.
            </p>
          </div>

          <div className="home-hero__paths">
            <Link
              className="home-hero__path home-hero__path--affiliation"
              to={showAffiliazioneCta ? "/affiliazione" : "/affiliazione-info"}
              aria-labelledby="home-hero-affiliation-action"
              onClick={showAffiliazioneCta ? () => handleAffiliaHeroClick("hero_card") : undefined}
            >
              <p className="home-hero__path-label">Sono un’associazione</p>
              <h2>Affilia la tua associazione</h2>
              <p className="home-hero__path-copy">
                {showAffiliazioneCta
                  ? "Circa 10 minuti, con i documenti pronti e la quota di affiliazione."
                  : "Scopri come funziona l’affiliazione e quali documenti servono."}
              </p>
              <span className="home-hero__action" id="home-hero-affiliation-action">
                {showAffiliazioneCta ? "Inizia l’affiliazione" : "Scopri l’affiliazione"}
                <span aria-hidden="true">→</span>
              </span>
            </Link>
            <Link className="home-hero__path" to="/associazioni" aria-labelledby="home-hero-member-action">
              <p className="home-hero__path-label">Sono un socio</p>
              <h2>Iscriviti alla tua associazione</h2>
              <p className="home-hero__path-copy">
                {platformStatsLoaded && platformStats.organizations > 1
                  ? `Trovala tra le ${platformStats.organizations.toLocaleString("it-IT")} affiliate e ricevi la tessera digitale.`
                  : "Trova la tua associazione e ricevi la tessera digitale."}
              </p>
              <span className="home-hero__action" id="home-hero-member-action">
                Cerca la tua associazione <span aria-hidden="true">→</span>
              </span>
            </Link>
          </div>
        </div>
      </section>

      {/* STATS SECTION */}
      <section
        className="py-16 border-y border-slate-200"
        data-reveal="fade-up"
        id="platform-social-proof"
        ref={socialProofRef}
      >
        <div className="container-shell">
          <div className="flex flex-col items-center text-center">
            <p className="text-sm font-semibold text-brand mb-3">La nostra rete</p>
            <h2 className="text-3xl md:text-4xl font-bold text-slate-900 mb-4">Associazioni e soci in tutta Italia</h2>
            <p className="text-lg text-slate-600 max-w-2xl mb-10">
              Unisciti alla rete ASSONAM e gestisci online le iscrizioni e le tessere dei tuoi soci.
            </p>
            <div className="w-full grid grid-cols-1 md:grid-cols-3 gap-8">
              {platformStatCards.map((card) => (
                <article key={card.key} className="flex flex-col items-center">
                  <p className="text-4xl md:text-5xl font-bold text-brand mb-2 tabular-nums">
                    {platformStatsLoaded ? card.value.toLocaleString("it-IT") : "—"}
                  </p>
                  <p className="text-base text-slate-600">{card.label}</p>
                </article>
              ))}
            </div>
          </div>
        </div>
      </section>

      {/* DIGITAL CARD SECTION */}
      <section className="py-16 md:py-20" data-reveal="fade-up" id="membership-demo">
        <div className="container-shell">
          <div className="grid lg:grid-cols-2 gap-16 items-center">
            
            {/* Left Copy */}
            <div>
              <p className="text-sm font-semibold text-brand mb-3">Tessera digitale</p>
              <h2 className="text-3xl md:text-4xl font-bold text-slate-900 mb-6 leading-tight">
                La tua tessera digitale,<br/>sempre in tasca.
              </h2>
              <p className="text-lg text-slate-600 mb-10 leading-relaxed">
                Le associazioni affiliate emettono tessere digitali con QR di verifica, disponibili nell'area socio e su Google Wallet.
              </p>
              
              <ul className="space-y-8">
                <li className="flex gap-5">
                  <span className="flex-shrink-0 flex items-center justify-center w-10 h-10 rounded-lg bg-brand/10 text-brand font-semibold">1</span>
                  <div>
                    <h3 className="font-semibold text-lg text-slate-900">Google Wallet</h3>
                    <p className="text-slate-500 mt-1.5 leading-relaxed">Aggiungi la tessera a Google Wallet dalla tua area socio e portala sempre con te.</p>
                  </div>
                </li>
                <li className="flex gap-5">
                  <span className="flex-shrink-0 flex items-center justify-center w-10 h-10 rounded-lg bg-brand/10 text-brand font-semibold">2</span>
                  <div>
                    <h3 className="font-semibold text-lg text-slate-900">Verifica QR</h3>
                    <p className="text-slate-500 mt-1.5 leading-relaxed">Ogni tessera include un QR code univoco per la verifica istantanea dello stato del socio.</p>
                  </div>
                </li>
                <li className="flex gap-5">
                  <span className="flex-shrink-0 flex items-center justify-center w-10 h-10 rounded-lg bg-brand/10 text-brand font-semibold">3</span>
                  <div>
                    <h3 className="font-semibold text-lg text-slate-900">Rinnovi e scadenze</h3>
                    <p className="text-slate-500 mt-1.5 leading-relaxed">Rinnovi e scadenze si aggiornano automaticamente su Google Wallet.</p>
                  </div>
                </li>
              </ul>
              
              <div className="mt-10 flex flex-wrap gap-4">
                <button
                  type="button"
                  className="btn-primary px-8"
                  aria-haspopup="dialog"
                  onClick={() => setIsDemoModalOpen(true)}
                >
                  Vedi una demo
                </button>
              </div>
            </div>

            {/* Right Card */}
            <div className="relative flex justify-center lg:justify-end">
              <div className="w-full max-w-[28rem] relative z-10">
                <MemberCardPreview
                  demo
                  cardData={{
                    firstName: "Mario",
                    lastName: "Rossi",
                    fullName: "Mario Rossi",
                    organizationName: "Golden Age Fitness",
                    cardNumber: annualEditionStarted ? "001234" : "GA-00123",
                    cardStatus: "active",
                    cardYear: annualEditionStarted ? connessioni2027.year : new Date().getFullYear(),
                    cardDesignVariant: annualEditionStarted ? CONNESSIONI_2027 : undefined,
                    verificationUrl: null,
                  }}
                />
              </div>
            </div>

          </div>
        </div>
      </section>

      {/* HOW IT WORKS WIZARD */}
      <section className="py-16 md:py-20 border-y border-slate-200" data-reveal="fade-up" id="affiliazione-passaggi">
        <div className="container-shell text-center">
          <p className="text-sm font-semibold text-brand mb-3">Come funziona</p>
          <h2 className="text-3xl md:text-4xl font-bold text-slate-900 mb-6">Affiliazione in 3 passaggi</h2>
          <p className="text-lg text-slate-600 max-w-2xl mx-auto mb-10">
            Compila il modulo online, allega i documenti e invia la richiesta.
          </p>

          <div className="grid md:grid-cols-3 gap-8" data-reveal="stagger">
            {AFFILIATION_STEPS.map((step, index) => (
              <article key={step.title} className="surface p-6 md:p-7 text-left" data-reveal-item>
                <div>
                  <span className="inline-flex items-center justify-center w-10 h-10 rounded-lg bg-brand/10 text-brand font-semibold text-lg mb-5">
                    {index + 1}
                  </span>
                  <h3 className="text-xl font-semibold text-slate-900 mb-3">{step.title}</h3>
                  <p className="text-slate-600 leading-relaxed">{step.description}</p>
                </div>
              </article>
            ))}
          </div>

          <div className="mt-16 flex flex-col sm:flex-row items-center justify-center gap-4">
            {affiliazioneEnabled ? (
              <Link
                className="btn-primary px-8"
                to="/affiliazione"
                onClick={() => handleAffiliaHeroClick("below_fold_section")}
              >
                Inizia affiliazione
              </Link>
            ) : (
              <Link className="btn-primary px-8" to="/contatti">
                Contatta ASSONAM
              </Link>
            )}
            <Link className="btn-secondary px-8" to="/affiliazione-info">
              Scopri i dettagli tecnici
            </Link>
          </div>
        </div>
      </section>

      {/* FAQ SECTION */}
      <section className="py-16 md:py-20" data-reveal="fade-up">
        <div className="container-shell max-w-4xl">
          <div className="text-center mb-12">
            <h2 className="text-3xl font-bold text-slate-900 mb-4">Domande frequenti</h2>
            <p className="text-slate-500 text-lg">Tutto quello che devi sapere prima di iniziare.</p>
          </div>
          <div>
            <PublicFaqAccordion items={FAQ_ITEMS} />
          </div>
          {showAffiliazioneCta && (
            <div className="home-affiliation-closeout">
              <Link
                className="home-affiliation-cta"
                to="/affiliazione"
                onClick={() => trackUiEvent("click_affiliazione_cta_home_end")}
              >
                Affilia la tua associazione
                <span className="home-affiliation-cta__arrow" aria-hidden="true">→</span>
              </Link>
            </div>
          )}
        </div>
      </section>

      {isDemoModalOpen && <PublicPlatformDemo affiliationEnabled={affiliazioneEnabled} onClose={closeDemo} />}
    </div>
  );

};

export default Home;
