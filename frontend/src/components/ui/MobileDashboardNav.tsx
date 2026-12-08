import { prefetchDashboardRoute } from "../../lib/apiPrefetch";
import { type ReactNode, useEffect, useId, useMemo, useRef, useState } from "react";
import { Link, useLocation } from "react-router-dom";

type IconName =
  | "home"
  | "user"
  | "docs"
  | "logout"
  | "users"
  | "cards"
  | "scan"
  | "more"
  | "building"
  | "chart"
  | "shield"
  | "book"
  | "globe";

type MobileDashboardNavItem = {
  key: string;
  label: string;
  icon: IconName;
  to?: string;
  onSelect?: () => void | Promise<void>;
  activeMatch?: string[];
  exact?: boolean;
  tone?: "default" | "danger";
  locked?: boolean;
  lockPulse?: number;
};

type MobileDashboardNavProps = {
  items: MobileDashboardNavItem[];
  moreItems?: MobileDashboardNavItem[];
  moreLabel?: string;
  moreTitle?: string;
  moreContent?: ReactNode;
  desktopBreakpoint?: "md" | "lg";
};

const iconClassName = "h-[1.15rem] w-[1.15rem]";

const matchesPath = (pathname: string, item: MobileDashboardNavItem) => {
  if (item.locked) return false;
  const matchers = item.activeMatch?.length ? item.activeMatch : item.to ? [item.to] : [];
  if (matchers.length === 0) return false;
  return matchers.some((matcher) => {
    if (!matcher) return false;
    if (item.exact) return pathname === matcher;
    return pathname === matcher || pathname.startsWith(`${matcher}/`);
  });
};

export function ModuleLockIcon({ pulse, className = "" }: { pulse?: number; className?: string }) {
  return (
    <svg key={pulse} className={`module-lock-icon ${className}`} data-pulse={pulse ? true : undefined}
      width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="1.8"
      strokeLinecap="round" strokeLinejoin="round" aria-hidden="true" focusable="false">
      <rect x="5.5" y="10.5" width="13" height="9.5" rx="2" />
      <path d="M8.5 10.5V7.2a3.5 3.5 0 0 1 7 0v3.3M12 14.5v1.5" />
    </svg>
  );
}

const NavIcon = ({ icon }: { icon: IconName }) => {
  switch (icon) {
    case "user":
      return (
        <svg className={iconClassName} viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth={1.8}>
          <path strokeLinecap="round" strokeLinejoin="round" d="M15.75 6a3.75 3.75 0 1 1-7.5 0 3.75 3.75 0 0 1 7.5 0ZM4.501 20.118a7.5 7.5 0 0 1 14.998 0A17.933 17.933 0 0 1 12 21.75c-2.676 0-5.216-.584-7.499-1.632Z" />
        </svg>
      );
    case "docs":
      return (
        <svg className={iconClassName} viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth={1.8}>
          <path strokeLinecap="round" strokeLinejoin="round" d="M19.5 14.25v-2.625a3.375 3.375 0 0 0-3.375-3.375h-1.5A1.125 1.125 0 0 1 13.5 7.125v-1.5a3.375 3.375 0 0 0-3.375-3.375H8.25m2.25 0H5.625c-.621 0-1.125.504-1.125 1.125v17.25c0 .621.504 1.125 1.125 1.125h12.75c.621 0 1.125-.504 1.125-1.125V11.25a9 9 0 0 0-9-9Z" />
        </svg>
      );
    case "logout":
      return (
        <svg className={iconClassName} viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth={1.8}>
          <path strokeLinecap="round" strokeLinejoin="round" d="M15.75 9V5.25A2.25 2.25 0 0 0 13.5 3h-6A2.25 2.25 0 0 0 5.25 5.25v13.5A2.25 2.25 0 0 0 7.5 21h6a2.25 2.25 0 0 0 2.25-2.25V15m-3 0 3-3m0 0-3-3m3 3H9" />
        </svg>
      );
    case "users":
      return (
        <svg className={iconClassName} viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth={1.8}>
          <path strokeLinecap="round" strokeLinejoin="round" d="M18 18.72a8.965 8.965 0 0 0 3-1.272A8.97 8.97 0 0 0 18 15.75M15 6.75a3 3 0 1 1-6 0 3 3 0 0 1 6 0Zm6 11.25a8.966 8.966 0 0 1-18 0A8.966 8.966 0 0 1 12 9a8.966 8.966 0 0 1 9 9Z" />
        </svg>
      );
    case "cards":
      return (
        <svg className={iconClassName} viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth={1.8}>
          <path strokeLinecap="round" strokeLinejoin="round" d="M3.75 9h16.5M6 15h2.25m2.25 0h3.75m-8.625 4.125h12.75A2.625 2.625 0 0 0 21 16.5v-9A2.625 2.625 0 0 0 18.375 4.875H5.625A2.625 2.625 0 0 0 3 7.5v9a2.625 2.625 0 0 0 2.625 2.625Z" />
        </svg>
      );
    case "scan":
      return (
        <svg className={iconClassName} viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth={1.8}>
          <path strokeLinecap="round" strokeLinejoin="round" d="M4 8V4h4M16 4h4v4M20 16v4h-4M8 20H4v-4M8 8h3v3H8V8Zm5 0h3v3h-3V8Zm-5 5h3v3H8v-3Zm6 0h2v2h-2v-2Z" />
        </svg>
      );
    case "more":
      return (
        <svg className={iconClassName} viewBox="0 0 24 24" fill="currentColor">
          <circle cx="5" cy="12" r="1.9" />
          <circle cx="12" cy="12" r="1.9" />
          <circle cx="19" cy="12" r="1.9" />
        </svg>
      );
    case "building":
      return (
        <svg className={iconClassName} viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth={1.8}>
          <path strokeLinecap="round" strokeLinejoin="round" d="M3.75 21h16.5M5.25 21V6.75A1.5 1.5 0 0 1 6.75 5.25h10.5a1.5 1.5 0 0 1 1.5 1.5V21M9 9h.008v.008H9V9Zm0 3h.008v.008H9V12Zm0 3h.008v.008H9V15Zm6-6h.008v.008H15V9Zm0 3h.008v.008H15V12Zm0 3h.008v.008H15V15Z" />
        </svg>
      );
    case "chart":
      return (
        <svg className={iconClassName} viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth={1.8}>
          <path strokeLinecap="round" strokeLinejoin="round" d="M3 3v18h18M7.5 15.75V12m4.5 3.75V8.25m4.5 7.5V5.25" />
        </svg>
      );
    case "shield":
      return (
        <svg className={iconClassName} viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth={1.8}>
          <path strokeLinecap="round" strokeLinejoin="round" d="M12 3l7.5 3v5.25c0 4.338-3.015 8.218-7.5 9.75-4.485-1.532-7.5-5.412-7.5-9.75V6L12 3Z" />
        </svg>
      );
    case "book":
      return (
        <svg className={iconClassName} viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth={1.8}>
          <path strokeLinecap="round" strokeLinejoin="round" d="M12 6.75v10.5m0-10.5c-1.932-1.45-4.526-2.25-7.125-2.25A1.875 1.875 0 0 0 3 6.375v11.25c0 .621.504 1.125 1.125 1.125 2.6 0 5.193.8 7.125 2.25m0-14.25c1.932-1.45 4.525-2.25 7.125-2.25A1.875 1.875 0 0 1 21 6.375v11.25c0 .621-.504 1.125-1.125 1.125-2.6 0-5.193.8-7.125 2.25" />
        </svg>
      );
    case "globe":
      return (
        <svg className={iconClassName} viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth={1.8}>
          <path strokeLinecap="round" strokeLinejoin="round" d="M12 21a9 9 0 1 0 0-18 9 9 0 0 0 0 18Zm0 0c2.485 0 4.5-4.03 4.5-9S14.485 3 12 3m0 18c-2.485 0-4.5-4.03-4.5-9S9.515 3 12 3m-8.25 9h16.5" />
        </svg>
      );
    case "home":
    default:
      return (
        <svg className={iconClassName} viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth={1.8}>
          <path strokeLinecap="round" strokeLinejoin="round" d="M2.25 12 11.204 3.045a1.125 1.125 0 0 1 1.592 0L21.75 12M4.5 9.75v10.125c0 .621.504 1.125 1.125 1.125H9.75v-4.875c0-.621.504-1.125 1.125-1.125h2.25c.621 0 1.125.504 1.125 1.125V21h4.125c.621 0 1.125-.504 1.125-1.125V9.75" />
        </svg>
      );
  }
};

const MobileDashboardNav = ({
  items,
  moreItems = [],
  moreLabel = "Altro",
  moreTitle = "Altre azioni",
  moreContent,
  desktopBreakpoint = "md",
}: MobileDashboardNavProps) => {
  const location = useLocation();
  const [sheetOpen, setSheetOpen] = useState(false);
  const sheetTitleId = useId();
  const sheetId = `${sheetTitleId}-sheet`;
  const sheetPanelRef = useRef<HTMLDivElement | null>(null);
  const previousFocusRef = useRef<HTMLElement | null>(null);
  const responsiveVisibilityClass = desktopBreakpoint === "lg" ? "lg:hidden" : "md:hidden";

  const hasMore = moreItems.length > 0;
  const moreActive = useMemo(
    () => moreItems.some((item) => matchesPath(location.pathname, item)),
    [location.pathname, moreItems],
  );

  useEffect(() => {
    setSheetOpen(false);
  }, [location.pathname]);

  useEffect(() => {
    if (!sheetOpen) return;
    previousFocusRef.current =
      document.activeElement instanceof HTMLElement ? document.activeElement : null;
    const previousOverflow = document.body.style.overflow;
    document.body.style.overflow = "hidden";
    window.requestAnimationFrame(() => {
      const panel = sheetPanelRef.current;
      const firstFocusable = panel?.querySelector<HTMLElement>(
        'a[href], button:not([disabled]), [tabindex]:not([tabindex="-1"])',
      );
      (firstFocusable ?? panel)?.focus();
    });
    const onKeyDown = (event: KeyboardEvent) => {
      if (event.key === "Escape") {
        setSheetOpen(false);
        return;
      }
      if (event.key !== "Tab") return;
      const panel = sheetPanelRef.current;
      if (!panel) return;
      const nodes = Array.from(
        panel.querySelectorAll<HTMLElement>(
          'a[href], button:not([disabled]), [tabindex]:not([tabindex="-1"])',
        ),
      );
      if (nodes.length === 0) return;
      const first = nodes[0];
      const last = nodes[nodes.length - 1];
      if (event.shiftKey && document.activeElement === first) {
        event.preventDefault();
        last.focus();
      } else if (!event.shiftKey && document.activeElement === last) {
        event.preventDefault();
        first.focus();
      }
    };
    document.addEventListener("keydown", onKeyDown);
    return () => {
      document.body.style.overflow = previousOverflow;
      document.removeEventListener("keydown", onKeyDown);
      previousFocusRef.current?.focus();
      previousFocusRef.current = null;
    };
  }, [sheetOpen]);

  const renderAction = (item: MobileDashboardNavItem, mode: "bar" | "sheet") => {
    const isActive = matchesPath(location.pathname, item);
    const danger = item.tone === "danger";
    const baseClass =
      mode === "bar"
        ? `mobile-dashboard-nav__item ${isActive ? "mobile-dashboard-nav__item--active" : ""} ${danger ? "mobile-dashboard-nav__item--danger" : ""}`
        : `mobile-dashboard-sheet__action ${danger ? "mobile-dashboard-sheet__action--danger" : ""}`;
    const content = (
      <>
        <span className={mode === "bar" ? "mobile-dashboard-nav__icon" : "mobile-dashboard-sheet__icon"}>
          {item.locked && mode === "bar" ? <ModuleLockIcon pulse={item.lockPulse} /> : <NavIcon icon={item.icon} />}
        </span>
        <span className={mode === "bar" ? "mobile-dashboard-nav__label" : "mobile-dashboard-sheet__label"}>
          {item.label}
        </span>
        {item.locked && mode === "sheet" && <ModuleLockIcon pulse={item.lockPulse} className="mobile-module-lock" />}
      </>
    );

    if (item.to && !item.locked) {
      return (
        <Link
          key={item.key}
          to={item.to}
          onMouseEnter={() => prefetchDashboardRoute(item.to!)}
          onFocus={() => prefetchDashboardRoute(item.to!)}
          onTouchStart={() => prefetchDashboardRoute(item.to!)}
          className={baseClass}
          aria-current={isActive ? "page" : undefined}
          onClick={mode === "sheet" ? () => setSheetOpen(false) : undefined}
        >
          {content}
        </Link>
      );
    }

    return (
      <button
        key={item.key}
        type="button"
        aria-label={item.locked ? `${item.label}, modulo non attivo` : undefined}
        onClick={() => {
          setSheetOpen(false);
          void item.onSelect?.();
        }}
        className={baseClass}
      >
        {content}
      </button>
    );
  };

  return (
    <>
      <nav
        className={`mobile-dashboard-nav ${responsiveVisibilityClass}`}
        aria-label="Navigazione dashboard mobile"
      >
        <div className="mobile-dashboard-nav__shell">
          {items.map((item) => renderAction(item, "bar"))}
          {hasMore && (
            <button
              type="button"
              onClick={() => setSheetOpen(true)}
              className={`mobile-dashboard-nav__item ${sheetOpen || moreActive ? "mobile-dashboard-nav__item--active" : ""}`}
              aria-expanded={sheetOpen}
              aria-controls={sheetId}
            >
              <span className="mobile-dashboard-nav__icon">
                <NavIcon icon="more" />
              </span>
              <span className="mobile-dashboard-nav__label">{moreLabel}</span>
            </button>
          )}
        </div>
      </nav>

      {hasMore && sheetOpen && (
        <div
          className={`mobile-dashboard-sheet ${responsiveVisibilityClass}`}
          id={sheetId}
          role="dialog"
          aria-modal="true"
          aria-labelledby={sheetTitleId}
        >
          <button
            type="button"
            className="mobile-dashboard-sheet__backdrop"
            aria-label="Chiudi menu"
            onClick={() => setSheetOpen(false)}
          />
          <div ref={sheetPanelRef} className="mobile-dashboard-sheet__panel" tabIndex={-1}>
            <div className="mobile-dashboard-sheet__handle" />
            <div className="mobile-dashboard-sheet__header">
              <div>
                <p className="mobile-dashboard-sheet__eyebrow">Dashboard mobile</p>
                <h3 id={sheetTitleId} className="mobile-dashboard-sheet__title">{moreTitle}</h3>
              </div>
              <button
                type="button"
                onClick={() => setSheetOpen(false)}
                className="mobile-dashboard-sheet__close"
                aria-label="Chiudi menu"
              >
                <svg className="h-4 w-4" viewBox="0 0 20 20" fill="none" stroke="currentColor" strokeWidth={1.8}>
                  <path strokeLinecap="round" d="M5 5L15 15" />
                  <path strokeLinecap="round" d="M15 5L5 15" />
                </svg>
              </button>
            </div>
            <div className="mobile-dashboard-sheet__scroll">
              <div className="mobile-dashboard-sheet__grid">
                {moreItems.map((item) => renderAction(item, "sheet"))}
              </div>
              {moreContent ? <div className="mobile-dashboard-sheet__extra">{moreContent}</div> : null}
            </div>
          </div>
        </div>
      )}
    </>
  );
};

export type { MobileDashboardNavItem };
export default MobileDashboardNav;
