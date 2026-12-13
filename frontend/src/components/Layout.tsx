import { Suspense, useEffect, useMemo, useRef, useState, type CSSProperties } from "react";
import { Link, Outlet, useLocation } from "react-router-dom";
import { AnimatePresence, motion } from "framer-motion";
import MotionProvider from "./motion/MotionProvider";
import { pageVariants } from "./motion/motionPresets";
import { usePublicMotion } from "./public/usePublicMotion";
import InstallAppPrompt from "./public/InstallAppPrompt";
import ThemeToggle from "./theme/ThemeToggle";
import { fetchWhoAmI, type WhoAmIResponse } from "../lib/api";
import { AFFILIATION_TERMS_PATH } from "../lib/affiliationTerms";
import { isAnnualAuthPreviewPath, useAnnualPlatformPreviewEnabled } from "../lib/annualPlatformPreview";
import { useStatePlatformCapabilities } from "../hooks/useStatePlatformCapabilities";
import { AnnualAuthLayout } from "./auth/AnnualAuthLayout";
import { annualPaletteTokens, platformEdition } from "../themes/annualEdition";
import "../themes/annualPlatform.css";
import "./PublicHeader.css";

const BRAND_NAME = "ASSO.N.A.M.";
const BRAND_PAYOFF = "Associazione Nazionale Arti e Mestieri";

const matchesPublicSection = (pathname: string, route: string) =>
  pathname === route || pathname.startsWith(`${route}/`);

function PublicRoutePlaceholder() {
  return (
    <div className="container-shell space-y-4 py-12 md:py-16" role="status">
      <span className="sr-only">Apertura della pagina</span>
      <div className="h-9 w-3/5 max-w-md rounded-lg bg-[var(--theme-surface-muted)]" aria-hidden="true" />
      <div className="h-4 w-4/5 max-w-xl rounded-lg bg-[var(--theme-surface-muted)]" aria-hidden="true" />
      <div className="h-36 rounded-2xl bg-[var(--theme-surface-muted)]" aria-hidden="true" />
    </div>
  );
}

function PublicRouteContent({ animate, pathname }: { animate: boolean; pathname: string }) {
  usePublicMotion({ enabled: animate, key: pathname });
  return <Outlet />;
}

const Layout = () => {
  const [menuOpen, setMenuOpen] = useState(false);
  const [publicAuth, setPublicAuth] = useState<WhoAmIResponse>({ authenticated: false });
  const close = () => setMenuOpen(false);
  const location = useLocation();
  const { capabilities } = useStatePlatformCapabilities();
  const mobileMenuButtonRef = useRef<HTMLButtonElement>(null);

  const isDashboardRoute = useMemo(
    () =>
      (location.pathname.startsWith("/dashboard") &&
        location.pathname !== "/dashboard/documenti/correzione") ||
      location.pathname.startsWith("/org-admin") ||
      location.pathname.startsWith("/super-admin") ||
      location.pathname.startsWith("/admin"),
    [location.pathname]
  );
  const isStandaloneAuthRoute =
    location.pathname === "/org-admin/login" ||
    location.pathname === "/super-admin/login";
  const annualPreview = useAnnualPlatformPreviewEnabled();
  const isAuthRoute = isAnnualAuthPreviewPath(location.pathname);
  const annualAuthPreview = annualPreview && isAuthRoute;
  const isPublicFormRoute = location.pathname.startsWith("/forms/");
  const annualPlatformPreview = annualPreview && !isPublicFormRoute;
  const isMembershipSignupRoute =
    location.pathname.includes("/iscrizione") ||
    location.pathname.startsWith("/affiliazione");
  const showPublicChrome = !annualAuthPreview && !isDashboardRoute && !isStandaloneAuthRoute && !isPublicFormRoute;

  useEffect(() => {
    document.body.classList.toggle("dashboard-perf-mode", isDashboardRoute && !annualAuthPreview);
    return () => document.body.classList.remove("dashboard-perf-mode");
  }, [isDashboardRoute, annualAuthPreview]);

  useEffect(() => {
    setMenuOpen(false);
  }, [location.pathname]);

  useEffect(() => {
    if (!menuOpen) return;
    const desktopMenu = window.matchMedia("(min-width: 52rem)");
    const closeOnDesktop = () => {
      if (desktopMenu.matches) setMenuOpen(false);
    };
    const onKeyDown = (event: KeyboardEvent) => {
      if (event.key !== "Escape") return;
      setMenuOpen(false);
      mobileMenuButtonRef.current?.focus();
    };
    desktopMenu.addEventListener("change", closeOnDesktop);
    document.addEventListener("keydown", onKeyDown);
    return () => {
      desktopMenu.removeEventListener("change", closeOnDesktop);
      document.removeEventListener("keydown", onKeyDown);
    };
  }, [menuOpen]);

  useEffect(() => {
    if (isDashboardRoute) return;
    let active = true;

    fetchWhoAmI()
      .then((whoAmI) => {
        if (!active) return;
        setPublicAuth(whoAmI);
      })
      .catch(() => {
        if (!active) return;
        setPublicAuth({ authenticated: false });
      });

    return () => {
      active = false;
    };
  }, [isDashboardRoute, location.pathname]);

  const publicAccessTarget =
    publicAuth.authenticated && publicAuth.redirect_to
      ? publicAuth.redirect_to
      : "/login";
  const publicAccessLabel = publicAuth.authenticated ? "Dashboard" : "Area riservata";
  const publicAccessPages = [publicAccessTarget, "/login", "/area-riservata", "/recupera-password", "/completa-iscrizione"];
  const affiliationTarget = capabilities?.affiliazioneEnabled ? "/affiliazione" : "/affiliazione-info";
  const publicHeaderLinks = [
    { label: "Home", to: "/", routes: ["/"] },
    { label: "Per le associazioni", to: affiliationTarget, routes: ["/affiliazione", "/affiliazione-info", AFFILIATION_TERMS_PATH] },
    { label: "Per i soci", to: "/associazioni", routes: ["/associazioni", "/iscrizione"] },
    { label: "Contatti", to: "/contatti", routes: ["/contatti"] },
    { label: publicAccessLabel, to: publicAccessTarget, routes: publicAccessPages, access: true },
  ];
  const renderPublicHeaderLinks = () => publicHeaderLinks.map(({ label, to, routes, access }) => {
    const active = routes.some((route) => matchesPublicSection(location.pathname, route));

    return (
      <Link
        key={label}
        to={to}
        className={`public-header__link${access ? " public-header__link--access" : ""}`}
        aria-current={location.pathname === to ? "page" : active ? "location" : undefined}
        onClick={close}
      >
        {label}
      </Link>
    );
  });

  if (annualAuthPreview) {
    return (
      <main>
        <AnnualAuthLayout wide={location.pathname.replace(/\/+$/, "").toLowerCase() === "/completa-iscrizione"}>
          <Suspense fallback={<PublicRoutePlaceholder />}>
            <Outlet />
          </Suspense>
        </AnnualAuthLayout>
      </main>
    );
  }

  return (
    <MotionProvider>
      <div
        className={`relative min-h-screen text-neutral-800${
            isDashboardRoute || isPublicFormRoute ? "" : " public-shell"
        } ${isDashboardRoute ? "app-shell" : ""}${annualPlatformPreview ? " annual-platform" : ""}`}
        data-annual-platform={annualPlatformPreview ? platformEdition.year : undefined}
        style={annualPlatformPreview ? annualPaletteTokens(platformEdition.palette) as CSSProperties : undefined}
      >
        {isDashboardRoute ? (
          <div
            className="h-0.5 bg-brand"
            aria-hidden="true"
          />
        ) : showPublicChrome ? (
          <header className="public-header public-header--compact">
            <div className="container-shell public-header__row">
              <Link className="public-header__brand" to="/" aria-label={`${BRAND_NAME} · Home`} onClick={close}>
                <img
                  className="public-header__mark"
                  src={`${import.meta.env.BASE_URL}assonam-hero-mark.svg`}
                  width={980}
                  height={764}
                  alt=""
                />
                <span className="public-header__identity">
                  <span className="public-header__wordmark">{BRAND_NAME}</span>
                  <span className="public-header__payoff">{BRAND_PAYOFF}</span>
                </span>
              </Link>

              <nav className="public-header__desktop" aria-label="Navigazione principale">
                {renderPublicHeaderLinks()}
              </nav>

              <div className="public-header__controls">
                <ThemeToggle />
                <button
                  ref={mobileMenuButtonRef}
                  className={`public-menu-toggle${menuOpen ? " is-open" : ""}`}
                  type="button"
                  aria-expanded={menuOpen}
                  aria-controls="mobile-nav-public"
                  aria-label={menuOpen ? "Chiudi menu" : "Apri menu"}
                  onClick={() => setMenuOpen((open) => !open)}
                >
                  <span className="public-menu-toggle__icon" aria-hidden="true">
                    <span className="public-menu-toggle__line public-menu-toggle__line--top" />
                    <span className="public-menu-toggle__line public-menu-toggle__line--middle" />
                    <span className="public-menu-toggle__line public-menu-toggle__line--bottom" />
                  </span>
                </button>
              </div>
            </div>

            <nav
              id="mobile-nav-public"
              className="public-header__mobile"
              aria-label="Navigazione principale mobile"
              hidden={!menuOpen}
            >
              <div className="container-shell public-header__mobile-links">
                {renderPublicHeaderLinks()}
              </div>
            </nav>
          </header>
        ) : null}

        {isStandaloneAuthRoute ? (
          <div className="fixed right-4 top-4 z-50">
            <ThemeToggle />
          </div>
        ) : null}

        <main
          className={
            isDashboardRoute ? "" : isStandaloneAuthRoute ? "auth-route-main" : "public-main"
          }
        >
          {showPublicChrome && !isMembershipSignupRoute ? <InstallAppPrompt hidden={menuOpen} /> : null}
          {isDashboardRoute ? (
            <Outlet />
          ) : (
            <AnimatePresence mode="wait">
              <motion.div
                key={location.pathname}
                variants={pageVariants}
                initial={isAuthRoute ? false : "initial"}
                animate="animate"
                exit="exit"
              >
                <Suspense fallback={<PublicRoutePlaceholder />}>
                  <PublicRouteContent animate={showPublicChrome && !isAuthRoute} pathname={location.pathname} />
                </Suspense>
              </motion.div>
            </AnimatePresence>
          )}
        </main>

        {isDashboardRoute ? (
          <footer className="border-t border-[var(--theme-border)] bg-[var(--theme-surface-solid)] py-8">
            <div className="container-shell flex flex-col gap-4 md:flex-row md:items-center md:justify-between">
              <div>
                <p className="text-sm font-semibold text-neutral-700">{BRAND_NAME}</p>
                <p className="text-xs text-neutral-400">
                  {BRAND_PAYOFF} · © {new Date().getFullYear()}{" "}
                  Tutti i diritti riservati.
                </p>
              </div>
              <div className="flex gap-4 text-xs text-neutral-400">
                <Link className="transition hover:text-neutral-600" to="/contatti">
                  Contatti
                </Link>
                <span className="text-neutral-200">·</span>
                <Link className="transition hover:text-neutral-600" to="/privacy">
                  Privacy
                </Link>
              </div>
            </div>
          </footer>
        ) : showPublicChrome ? (
          <footer className="public-footer">
            <div className="container-shell public-footer-grid">
              <div>
                <p className="public-footer-brand">{BRAND_NAME}</p>
                <p className="public-footer-copy">
                  {BRAND_PAYOFF} · © {new Date().getFullYear()} Tutti i
                  diritti riservati.
                </p>
              </div>
              <div className="public-footer-links">
                <Link to="/affiliazione">Affiliazione</Link>
                <Link to="/associazioni">Associazioni</Link>
                <Link to={AFFILIATION_TERMS_PATH}>Condizioni di affiliazione</Link>
                <Link to="/contatti">Contatti</Link>
                <Link to="/privacy">Privacy</Link>
              </div>
              <div className="public-footer-side">
                <p>Via Sambucuccio d'Alando, 10 · Roma</p>
                <a href="mailto:asso.nam@email.it">asso.nam@email.it</a>
              </div>
            </div>
          </footer>
        ) : null}
      </div>
    </MotionProvider>
  );
};

export default Layout;

