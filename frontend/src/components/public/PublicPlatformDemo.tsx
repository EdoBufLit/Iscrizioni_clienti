import { useId, useRef, useState, type KeyboardEvent, type TouchEvent } from "react";
import { Link } from "react-router-dom";
import ModalShell from "../ui/ModalShell";
import "./PublicPlatformDemo.css";

const steps = [
  {
    label: "Org Admin",
    title: "La tua associazione, a colpo d’occhio",
    description: "Nella tua area riservata vedi i soci attivi, le tessere disponibili e l’andamento del tesseramento.",
    image: "org-admin.jpg",
    alt: "Panoramica Org Admin con il grafico delle tessere emesse e i conteggi di un’associazione dimostrativa",
    format: "dashboard",
    width: 1040,
    height: 570,
  },
  {
    label: "Iscrizione",
    title: "Il socio si iscrive da solo, dal telefono",
    description: "Apre il link dell’associazione, compila il modulo e invia la richiesta.",
    image: "iscrizione-mobile.jpg",
    alt: "Modulo di iscrizione online con i campi per i dati del socio",
    format: "phone",
    width: 392,
    height: 620,
  },
  {
    label: "Tessera digitale",
    title: "La tessera è sempre a portata di mano",
    description: "Il socio apre la tessera dalla sua area riservata, mostra il QR o la aggiunge al Wallet.",
    image: "tessera-socio.jpg",
    alt: "Area socio con una tessera digitale dimostrativa e il comando Mostra QR",
    format: "member",
    width: 1040,
    height: 570,
  },
] as const;

const wrapIndex = (index: number) => (index + steps.length) % steps.length;

export default function PublicPlatformDemo({ affiliationEnabled, onClose }: {
  affiliationEnabled: boolean;
  onClose: () => void;
}) {
  const [active, setActive] = useState(0);
  const id = useId();
  const tabs = useRef<Array<HTMLButtonElement | null>>([]);
  const touchStart = useRef<{ id: number; x: number; y: number } | null>(null);

  function move(direction: number) {
    setActive((index) => wrapIndex(index + direction));
  }

  function selectByKeyboard(event: KeyboardEvent<HTMLButtonElement>, index: number) {
    const destinations = {
      ArrowLeft: wrapIndex(index - 1),
      ArrowRight: wrapIndex(index + 1),
      Home: 0,
      End: steps.length - 1,
    };
    const next = destinations[event.key as keyof typeof destinations];
    if (typeof next !== "number") return;
    event.preventDefault();
    setActive(next);
    tabs.current[next]?.focus();
  }

  function startSwipe(event: TouchEvent) {
    const touch = event.touches.length === 1 ? event.touches[0] : null;
    touchStart.current = touch ? { id: touch.identifier, x: touch.clientX, y: touch.clientY } : null;
  }

  function finishSwipe(event: TouchEvent) {
    const start = touchStart.current;
    touchStart.current = null;
    const touch = event.changedTouches[0];
    if (!start || !touch || touch.identifier !== start.id) return;
    const dx = touch.clientX - start.x;
    const dy = touch.clientY - start.y;
    if (Math.abs(dx) >= 48 && Math.abs(dx) > Math.abs(dy) * 1.4) move(dx < 0 ? 1 : -1);
  }

  return (
    <ModalShell
      open
      title={`Demo del gestionale · ${active + 1} di ${steps.length}`}
      onClose={onClose}
      sizeClassName="max-w-5xl"
      zIndexClassName="z-[100]"
      contentClassName="public-platform-demo"
      beforeHeader={
        <div role="tablist" aria-label="Schermate della demo" className="public-demo-tabs">
          {steps.map(({ label }, index) => (
            <button
              type="button"
              role="tab"
              key={label}
              id={`${id}-tab-${index}`}
              aria-controls={`${id}-panel-${index}`}
              aria-selected={active === index}
              data-completed={index < active}
              tabIndex={active === index ? 0 : -1}
              ref={(button) => { tabs.current[index] = button; }}
              onClick={() => setActive(index)}
              onKeyDown={(event) => selectByKeyboard(event, index)}
              title={label}
            >
              <span className="sr-only">{label}</span>
            </button>
          ))}
        </div>
      }
    >
      {steps.map((step, index) => {
        const image = `${import.meta.env.BASE_URL}demo/${step.image}`;
        return (
          <section
            key={step.label}
            role="tabpanel"
            id={`${id}-panel-${index}`}
            aria-labelledby={`${id}-tab-${index}`}
            hidden={active !== index}
            tabIndex={active === index ? 0 : -1}
          >
            {active === index && (
              <div className="public-demo-slide">
                <figure
                  className="public-demo-art"
                  data-format={step.format}
                  onTouchStart={startSwipe}
                  onTouchEnd={finishSwipe}
                  onTouchCancel={() => { touchStart.current = null; }}
                >
                  <div className="public-demo-frame">
                    <img src={image} alt={step.alt} className="public-demo-image" width={step.width} height={step.height} decoding="async" draggable={false} />
                  </div>
                  <a className="public-demo-icon public-demo-enlarge" href={image} target="_blank" rel="noopener noreferrer" aria-label="Ingrandisci schermata (nuova scheda)" title="Ingrandisci schermata">
                    <svg aria-hidden="true" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="1.7" strokeLinecap="round" strokeLinejoin="round">
                      <path d="M8.5 4H4v4.5M15.5 4H20v4.5M20 15.5V20h-4.5M4 15.5V20h4.5" />
                    </svg>
                  </a>
                </figure>
                <div className="public-demo-copy">
                  <p className="public-demo-label">{step.label}</p>
                  <h4>{step.title}</h4>
                  <p>{step.description}</p>
                </div>
              </div>
            )}
          </section>
        );
      })}

      <div className="public-demo-footer">
        <button type="button" className="public-demo-icon public-demo-prev" onClick={() => move(-1)} aria-label="Indietro" title="Indietro">
          <svg aria-hidden="true" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="1.7" strokeLinecap="round" strokeLinejoin="round">
            <path d="M20 12H4m0 0 7 7m-7-7 7-7" />
          </svg>
        </button>
        <Link className="public-demo-affiliation" to={affiliationEnabled ? "/affiliazione" : "/affiliazione-info"} onClick={onClose}>
          {affiliationEnabled ? "Affilia la tua associazione" : "Scopri l’affiliazione"}
        </Link>
        <button type="button" className="public-demo-icon public-demo-next" onClick={() => move(1)} aria-label="Avanti" title="Avanti">
          <svg aria-hidden="true" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="1.7" strokeLinecap="round" strokeLinejoin="round">
            <path d="M4 12h16m0 0-7-7m7 7-7 7" />
          </svg>
        </button>
      </div>
      <p className="public-demo-swipe-hint">Scorri di lato o usa le frecce</p>
      <span className="sr-only" aria-live="polite" aria-atomic="true">{active + 1} di {steps.length} · {steps[active].label}</span>
    </ModalShell>
  );
}
