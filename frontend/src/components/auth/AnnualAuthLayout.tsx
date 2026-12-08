import type { CSSProperties, ReactNode } from "react";
import { Link } from "react-router-dom";
import ThemeToggle from "../theme/ThemeToggle";
import { annualPaletteTokens, platformEdition } from "../../themes/annualEdition";
import { platformArtwork } from "../../themes/annualArtwork";
import "../../themes/annualTypography.css";
import "./AnnualAuthLayout.css";

export function AnnualAuthLayout({ children, wide = false }: { children: ReactNode; wide?: boolean }) {
  const { name, year, claim, palette, loginFocus } = platformEdition;
  const style = {
    ...annualPaletteTokens(palette),
    "--annual-login-focus": loginFocus.desktop,
    "--annual-login-focus-mobile": loginFocus.mobile,
  } as CSSProperties;

  return (
    <div className="annual-auth" data-annual-edition={year} data-wide={wide || undefined} style={style}>
      <header className="annual-auth__header">
        <div className="annual-auth__inner annual-auth__brand-row">
          <Link className="annual-auth__brand" to="/" aria-label="ASSO.N.A.M. · Home">
            <img src={`${import.meta.env.BASE_URL}assonam-logo.svg`} alt="" width={33} height={33} />
            <span>ASSO.N.A.M.</span>
          </Link>
          <ThemeToggle />
        </div>
      </header>
      <div className="annual-auth__flow">
        <div className="annual-auth__inner">{children}</div>
      </div>
      <aside className="annual-auth__art" aria-label={`Edizione ${year}`}>
        <picture>
          <source media="(max-width: 760px)" srcSet={platformArtwork("loginMobile")} />
          <img src={platformArtwork("login")} alt="" width={896} height={1344} decoding="async" {...{ fetchpriority: "high" }} />
        </picture>
        <div className="annual-auth__art-copy">
          <p className="annual-auth__edition">Edizione {year}</p>
          <p className="annual-auth__edition-name">{name}.</p>
          <p className="annual-auth__claim">{claim}</p>
        </div>
      </aside>
    </div>
  );
}
