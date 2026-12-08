import { useId, useState, type CSSProperties } from "react";
import type { OrgAdminCardStyle } from "../../../../../lib/api";
import { AnnualApplePreview, AnnualDigitalCard, AnnualGooglePreview } from "./AnnualCardSurfaces";
import { buildAnnualPreviewVerificationUrl } from "./AnnualPreviewQr";
import { annualCardThemes } from "./annualCardThemes";
import { annualPaletteTokens } from "../../../../../themes/annualEdition";
import "../../../../../themes/annualTypography.css";
import "./AnnualCardDesignLab.css";

type Props = {
  orgName?: string | null;
  logoUrl?: string | null;
  style: OrgAdminCardStyle;
};

export default function AnnualCardDesignLab({ orgName, logoUrl, style }: Props) {
  const id = useId();
  const [themeId, setThemeId] = useState(annualCardThemes[annualCardThemes.length - 1].id);
  const [selectedId, setSelectedId] = useState("");
  const [appleLayout, setAppleLayout] = useState<"poster" | "generic">("poster");
  const [useAssociation, setUseAssociation] = useState(false);
  const theme = annualCardThemes.find(item => item.id === themeId) ?? annualCardThemes[0];
  const variants = selectedId ? theme.variants.filter(variant => variant.id === selectedId) : theme.variants;
  const palette = annualPaletteTokens(theme.palette) as CSSProperties;
  const data = useAssociation ? {
    ...theme.demo,
    associationName: orgName?.trim() || theme.demo.associationName,
    associationLogo: logoUrl || undefined,
  } : theme.demo;
  const brandStyle = useAssociation ? style : undefined;
  const verificationUrl = buildAnnualPreviewVerificationUrl(window.location.origin);

  return <section className="annual-lab" aria-labelledby={`${id}-title`} style={palette} data-annual-theme={theme.id}>
    <header className="annual-lab__header">
      <p className="annual-lab__kicker">Edizione {theme.year} <span>Anteprima sperimentale</span></p>
      <h2 id={`${id}-title`}>{theme.name}</h2>
      <p className="annual-lab__claim">{theme.claim}</p>
      <p className="sr-only">{theme.artwork.description}</p>
    </header>
    <div className="annual-lab__controls">
      {annualCardThemes.length > 1 && <label>Edizione
        <select value={themeId} onChange={event => { setThemeId(event.target.value); setSelectedId(""); }}>
          {annualCardThemes.map(item => <option key={item.id} value={item.id}>{item.name} {item.year}</option>)}
        </select>
      </label>}
      <label>Variante
        <select value={selectedId} onChange={event => setSelectedId(event.target.value)}>
          <option value="">Confronta tutte</option>
          {theme.variants.map(item => <option key={item.id} value={item.id}>{item.title ?? `${theme.name} ${item.name}`}</option>)}
        </select>
      </label>
      <label>Layout Apple Wallet
        <select value={appleLayout} onChange={event => setAppleLayout(event.target.value === "generic" ? "generic" : "poster")}>
          <option value="poster">Poster · iOS 27+</option>
          <option value="generic">Generico · iOS 26 e precedenti</option>
        </select>
      </label>
      <label className="annual-lab__toggle">
        <input type="checkbox" checked={useAssociation} onChange={event => setUseAssociation(event.target.checked)} />
        Usa il branding dell’associazione
      </label>
    </div>
    <p className="annual-lab__hint">Anteprime web con dati dimostrativi. I Wallet impaginano i campi sul dispositivo. Il QR apre la verifica di una tessera non attiva.</p>
    <div className="annual-lab__comparison">
      {variants.map(variant => {
        const props = { theme, variant, data, brandStyle, verificationUrl };
        return <article className="annual-lab__variant" aria-labelledby={`${id}-${variant.id}`} data-annual-variant={variant.id} key={variant.id}>
          <div className="annual-lab__variant-title">
            <h3 id={`${id}-${variant.id}`}>{variant.title ?? `${theme.name} ${variant.name}`}</h3>
            <p>{variant.description}</p>
          </div>
          <div className="annual-lab__surfaces">
            <figure className="annual-lab__surface" data-surface="digital">
              <AnnualDigitalCard {...props} />
              <figcaption>Tessera digitale</figcaption>
            </figure>
            <figure className="annual-lab__surface" data-surface="apple">
              <AnnualApplePreview {...props} layout={appleLayout} />
              <figcaption>Apple Wallet</figcaption>
            </figure>
            <figure className="annual-lab__surface" data-surface="google">
              <AnnualGooglePreview {...props} />
              <figcaption>Google Wallet</figcaption>
            </figure>
          </div>
        </article>;
      })}
    </div>
  </section>;
}
