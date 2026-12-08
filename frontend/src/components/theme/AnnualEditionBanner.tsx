import { useAnnualPlatformPreviewEnabled } from "../../lib/annualPlatformPreview";
import { platformEdition } from "../../themes/annualEdition";
import { platformArtwork } from "../../themes/annualArtwork";
import "../../themes/annualTypography.css";
import "./AnnualEditionBanner.css";

export function AnnualEditionBanner() {
  if (!useAnnualPlatformPreviewEnabled()) return null;
  const { name, year, claim } = platformEdition;

  return (
    <aside className="annual-edition-banner" aria-label={`${name} ${year}`}>
      <img src={platformArtwork("banner")} alt="" loading="lazy" decoding="async" />
      <div className="annual-edition-banner__copy">
        <p className="annual-edition-banner__title">{name} <span>{year}</span></p>
        <p className="annual-edition-banner__claim">{claim}</p>
      </div>
    </aside>
  );
}

export function AnnualEditionPattern({ className = "" }: { className?: string }) {
  if (!useAnnualPlatformPreviewEnabled()) return null;
  return <img className={`annual-edition-pattern ${className}`.trim()} src={platformArtwork("pattern")} alt="" loading="lazy" decoding="async" />;
}
