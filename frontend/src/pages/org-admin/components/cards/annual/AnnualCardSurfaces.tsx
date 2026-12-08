import type { CSSProperties } from "react";
import { ASSONAM_LOGO_SRC } from "../../../../../lib/brand";
import type { OrgAdminCardStyle } from "../../../../../lib/api";
import { AnnualPreviewQr } from "./AnnualPreviewQr";
import { walletArtworkSizes, type AnnualCardPreviewData, type AnnualCardTheme, type AnnualCardVariant } from "./annualCardThemes";

type SurfaceProps = {
  theme: AnnualCardTheme;
  variant: AnnualCardVariant;
  data: AnnualCardPreviewData;
  brandStyle?: OrgAdminCardStyle;
  verificationUrl: string;
};

type PanelColors = { background: string; foreground: string };

function luminance(hex: string) {
  const [red, green, blue] = [1, 3, 5].map(offset => {
    const channel = parseInt(hex.slice(offset, offset + 2), 16) / 255;
    return channel <= 0.04045 ? channel / 12.92 : ((channel + 0.055) / 1.055) ** 2.4;
  });
  return red * 0.2126 + green * 0.7152 + blue * 0.0722;
}

function panelColors(theme: AnnualCardTheme, dark: boolean, style?: OrgAdminCardStyle): PanelColors {
  const { ivory, night } = theme.palette;
  const background = style?.primary_color ?? (dark ? night : ivory);
  const foreground = style?.text_color ?? (dark ? ivory : night);
  const values = [luminance(background), luminance(foreground)];
  if ((Math.max(...values) + 0.05) / (Math.min(...values) + 0.05) >= 4.5) {
    return { background, foreground };
  }
  return { background, foreground: luminance(background) > 0.179 ? "#000000" : "#ffffff" };
}

function panelVariables(colors: PanelColors, accent?: string): CSSProperties {
  return {
    "--annual-panel": colors.background,
    "--annual-ink": colors.foreground,
    "--annual-plate-accent": accent ?? colors.foreground,
  } as CSSProperties;
}

function Artwork({ theme, frame }: { theme: AnnualCardTheme; frame: { focus: string; fit?: "cover" | "contain" } }) {
  return <img className="annual-artwork" src={theme.artwork.src} alt="" decoding="async"
    style={{ objectPosition: frame.focus, objectFit: frame.fit ?? "cover" }} />;
}

function SurfaceEdge({ shape }: { shape: AnnualCardVariant["card"]["shape"] }) {
  if (shape !== "diagonal" && shape !== "organic") return null;
  const path = shape === "diagonal"
    ? "M0 37 L 100 0 V 42 H 0 Z"
    : "M0 25 C 21 3 35 1 54 18 C 70 33 83 36 100 9 V 42 H 0 Z";
  return <svg className="annual-surface-edge" viewBox="0 0 100 42" preserveAspectRatio="none" aria-hidden="true"><path d={path} fill="currentColor" /></svg>;
}

function OfficialMark() {
  return <span className="annual-official-mark"><img src={ASSONAM_LOGO_SRC} alt="ASSO.N.A.M." /></span>;
}

function EmbossedOfficialMark({ wordmark = true }: { wordmark?: boolean }) {
  return <div className="annual-card__watermark" role="img" aria-label="ASSO.N.A.M.">
    <span className="annual-card__relief" aria-hidden="true"
      style={{ "--annual-relief-mask": `url("${ASSONAM_LOGO_SRC}")` } as CSSProperties}>
      <span className="annual-card__relief-face" />
    </span>
    {wordmark && <span aria-hidden="true">ASSO.N.A.M.</span>}
  </div>;
}

function Edition({ theme }: { theme: AnnualCardTheme }) {
  return <span className="annual-edition-label">{theme.name} {theme.year}</span>;
}

function AssociationLogo({ data, style, allowWatermark = true }: { data: AnnualCardPreviewData; style?: OrgAdminCardStyle; allowWatermark?: boolean }) {
  if (!data.associationLogo || style?.logo_mode === "none") return null;
  const watermark = allowWatermark && (style?.logo_mode === "watermark" || style?.logo_mode === "both");
  return <>
    {watermark && <img className="annual-association-watermark" src={data.associationLogo} alt=""
      data-position={style.logo_position} style={{ opacity: Math.min(style.logo_opacity, 0.15) }} />}
    {style?.logo_mode !== "watermark" && <img className="annual-association-logo" src={data.associationLogo} alt="Logo dell’associazione" />}
  </>;
}

export function AnnualDigitalCard({ theme, variant, data, brandStyle }: SurfaceProps) {
  const immersive = variant.card.shape === "immersive";
  const colors = panelColors(theme, immersive || Boolean(variant.card.darkPanel), immersive ? undefined : brandStyle);
  return <div className="annual-card" data-shape={variant.card.shape} style={panelVariables(colors, brandStyle?.accent_color)}>
    <Artwork theme={theme} frame={variant.card} />
    {!immersive && <EmbossedOfficialMark />}
    <div className="annual-card__masthead">{immersive && <OfficialMark />}<Edition theme={theme} /></div>
    <div className={immersive ? "annual-card__inscription" : "annual-card__panel"}>
      <SurfaceEdge shape={variant.card.shape} />
      <AssociationLogo data={data} style={brandStyle} allowWatermark={!immersive} />
      <div className="annual-card__identity">
        <p className="annual-card__member" data-long={data.memberName.length > 28}>{data.memberName}</p>
        <p className="annual-card__association">{data.associationName}</p>
      </div>
      <dl className="annual-card__number"><dt>N. tessera</dt><dd>{data.cardNumber}</dd></dl>
    </div>
  </div>;
}

function WalletDetails({ theme, data }: { theme: AnnualCardTheme; data: AnnualCardPreviewData }) {
  return <dl className="annual-wallet__fields">
    <div><dt>N. tessera</dt><dd>{data.cardNumber}</dd></div>
    <div><dt>Anno</dt><dd>{theme.year}</dd></div>
    {data.membershipType && <div><dt>Tipo</dt><dd>{data.membershipType}</dd></div>}
    {data.validUntil && <div><dt>Scadenza</dt><dd>{data.validUntil}</dd></div>}
  </dl>;
}

export function AnnualApplePreview({ theme, variant, data, verificationUrl, brandStyle, layout }: SurfaceProps & { layout: "poster" | "generic" }) {
  const poster = layout === "poster";
  const frame = variant.apple.poster;
  const overlay = poster && frame.overlayFields;
  const immersive = frame.shape === "immersive";
  const colors = panelColors(theme, immersive || Boolean(frame.darkPanel), immersive ? undefined : brandStyle);
  const size = poster ? walletArtworkSizes.applePoster : walletArtworkSizes.appleThumbnail;
  return <div className="annual-wallet annual-apple" data-layout={layout} data-shape={poster ? frame.shape : undefined}
    data-overlay={overlay || undefined} style={panelVariables(colors)}>
    {poster && <div className="annual-apple__art" data-native-asset={size.name} style={{ aspectRatio: `${size.width} / ${size.height}` }}>
      <Artwork theme={theme} frame={frame} />
      {overlay && !immersive && <EmbossedOfficialMark wordmark={false} />}
    </div>}
    <div className="annual-wallet__masthead">{(!overlay || immersive) && <OfficialMark />}<Edition theme={theme} /></div>
    <div className="annual-apple__data">
      {poster ? <SurfaceEdge shape={frame.shape} /> : <div className="annual-apple__thumbnail" data-native-asset={size.name}
        style={{ aspectRatio: `${size.width} / ${size.height}` }}><Artwork theme={theme} frame={variant.apple.thumbnail} /></div>}
      <div className="annual-wallet__identity">
        <span className="annual-wallet__label">Socio</span>
        <p className="annual-wallet__member">{data.memberName}</p>
        <p className="annual-wallet__association">{data.associationName}</p>
      </div>
      <WalletDetails theme={theme} data={data} />
      <AnnualPreviewQr verificationUrl={verificationUrl} cardNumber={data.cardNumber} />
    </div>
  </div>;
}

export function AnnualGooglePreview({ theme, variant, data, verificationUrl, brandStyle }: SurfaceProps) {
  const { hero, conciseFields, darkBackground } = variant.google;
  const immersive = hero.shape === "immersive";
  const colors = panelColors(theme, immersive || Boolean(darkBackground), immersive ? undefined : brandStyle);
  const { width, height, name } = walletArtworkSizes.googleHero;
  return <div className="annual-wallet annual-google" data-shape={hero.shape} data-concise={conciseFields || undefined} style={panelVariables(colors)}>
    <div className="annual-wallet__masthead"><OfficialMark /><Edition theme={theme} /></div>
    <div className="annual-google__data">
      <p className="annual-wallet__association">{data.associationName}</p>
      <p className="annual-wallet__member">{data.memberName}</p>
      <AnnualPreviewQr verificationUrl={verificationUrl} cardNumber={data.cardNumber}
        caption={conciseFields ? `${data.cardNumber} · ${theme.year}` : undefined} />
      {conciseFields ? <p className="annual-google__note">{[data.membershipType, data.validUntil].filter(Boolean).join(" · ")}</p>
        : <WalletDetails theme={theme} data={data} />}
    </div>
    <div className="annual-google__hero" data-native-asset={name} style={{ aspectRatio: `${width} / ${height}` }}>
      <div className="annual-google__art"><Artwork theme={theme} frame={hero} /><SurfaceEdge shape={hero.shape} /></div>
    </div>
  </div>;
}
