import { Suspense, useCallback, useEffect, useMemo, useRef, useState } from "react";
import { Link, NavLink, Outlet, useNavigate } from "react-router-dom";
import { useSessionRevalidation } from "../../hooks/useSessionRevalidation";
import { fetchMe, AuthError, type MemberProfile } from "../../lib/api";
import { applySeo } from "../../lib/seo";
import Skeleton from "../../components/ui/Skeleton";
import MobileDashboardNav, { type MobileDashboardNavItem } from "../../components/ui/MobileDashboardNav";
import { OnboardingTour, ReviewGuideButton } from "../../components/onboarding";
import ThemeToggle from "../../components/theme/ThemeToggle";
import MemberLogoutButton from "./MemberLogoutButton";
import MemberNotificationBell from "./MemberNotificationBell";
import "./MemberDashboard.css";
import { prefetchDashboardRoute } from "../../lib/apiPrefetch";
import { clearMemberSnapshot, readMemberSnapshot, saveMemberSnapshot } from "../../lib/memberSnapshot";
import { memberAccountStatus } from "../../lib/memberAccount";
import { memberCardLinkToken } from "../../lib/memberCards";

export type DashboardContext = {
  user: MemberProfile | null;
  loading: boolean;
  profileError: string | null;
  offline?: boolean;
  reloadProfile: () => Promise<void>;
};

const STATUS_MAP: Record<string, { label: string; color: string }> = {
  inactive: { label: "Tessera non attiva", color: "border-amber-200 bg-amber-50 text-amber-700" },
  active: {
    label: "Attiva",
    color: "border-success/30 bg-success-soft text-success",
  },
  pending_docs: {
    label: "In attesa documenti",
    color: "border-amber-200 bg-amber-50 text-amber-700",
  },
  pending_cards: {
    label: "In attesa tessera",
    color: "border-amber-200 bg-amber-50 text-amber-700",
  },
  pending_verification: {
    label: "In verifica",
    color: "border-blue-200 bg-blue-50 text-blue-700",
  },
  expired: {
    label: "Da rinnovare",
    color: "border-rose-200 bg-rose-50 text-rose-700",
  },
};

const NAV_ITEMS = [
  {
    label: "Riepilogo",
    to: "/dashboard",
    end: true,
    icon: "M2.25 12l8.954-8.955c.44-.439 1.152-.439 1.591 0L21.75 12M4.5 9.75v10.125c0 .621.504 1.125 1.125 1.125H9.75v-4.875c0-.621.504-1.125 1.125-1.125h2.25c.621 0 1.125.504 1.125 1.125V21h4.125c.621 0 1.125-.504 1.125-1.125V9.75M8.25 21h8.25",
  },
  {
    label: "Le mie tessere",
    to: "/dashboard/tessere",
    end: false,
    icon: "M3 8h18M5 4h14a2 2 0 0 1 2 2v12a2 2 0 0 1-2 2H5a2 2 0 0 1-2-2V6a2 2 0 0 1 2-2ZM6 13h4m-4 3h7",
  },
  {
    label: "Prenotazioni",
    to: "/dashboard/prenotazioni",
    end: false,
    icon: "M12 6.75v10.5m0-10.5c-1.932-1.45-4.526-2.25-7.125-2.25A1.875 1.875 0 0 0 3 6.375v11.25c0 .621.504 1.125 1.125 1.125 2.6 0 5.193.8 7.125 2.25m0-14.25c1.932-1.45 4.525-2.25 7.125-2.25A1.875 1.875 0 0 1 21 6.375v11.25c0 .621-.504 1.125-1.125 1.125-2.6 0-5.193.8-7.125 2.25",
  },
  {
    label: "Profilo",
    to: "/dashboard/profilo",
    end: false,
    icon: "M15.75 6a3.75 3.75 0 1 1-7.5 0 3.75 3.75 0 0 1 7.5 0ZM4.501 20.118a7.5 7.5 0 0 1 14.998 0A17.933 17.933 0 0 1 12 21.75c-2.676 0-5.216-.584-7.499-1.632Z",
  },
  {
    label: "Documenti",
    to: "/dashboard/documenti",
    end: false,
    icon: "M19.5 14.25v-2.625a3.375 3.375 0 0 0-3.375-3.375h-1.5A1.125 1.125 0 0 1 13.5 7.125v-1.5a3.375 3.375 0 0 0-3.375-3.375H8.25m2.25 0H5.625c-.621 0-1.125.504-1.125 1.125v17.25c0 .621.504 1.125 1.125 1.125h12.75c.621 0 1.125-.504 1.125-1.125V11.25a9 9 0 0 0-9-9Z",
  },
];

const sidebarLinkBase =
  "flex items-center gap-3 rounded-lg px-3.5 py-2.5 text-sm font-semibold transition-all duration-200 border border-transparent";
const sidebarLinkActive = `${sidebarLinkBase} border-[var(--theme-border)] bg-[var(--theme-brand-soft)] text-[var(--theme-brand)] shadow-sm`;
const sidebarLinkIdle = `${sidebarLinkBase} text-neutral-500 hover:bg-[var(--theme-hover)] hover:text-neutral-900`;

const linkClass = ({ isActive }: { isActive: boolean }) =>
  isActive ? sidebarLinkActive : sidebarLinkIdle;

const DashboardLayout = () => {
  const [user, setUser] = useState<MemberProfile | null>(() => navigator.onLine === false ? readMemberSnapshot()?.profile ?? null : null);
  const [loading, setLoading] = useState(() => navigator.onLine !== false || !readMemberSnapshot());
  const [offlineSavedAt, setOfflineSavedAt] = useState<number | null>(() => navigator.onLine === false ? readMemberSnapshot()?.savedAt ?? null : null);
  const [profileError, setProfileError] = useState<string | null>(null);
  const navigate = useNavigate();
  const navigateRef = useRef(navigate);
  navigateRef.current = navigate;
  const profileRequest = useRef(0);
  const profileLoading = useRef(false);
  const userRef = useRef(user);
  userRef.current = user;

  useEffect(() => {
    applySeo({
      title: "Area riservata",
      description: "Area riservata socio ASSO.N.A.M.",
      noindex: true,
    });
  }, []);

  const loadProfile = useCallback(async (initial = true) => {
    const requestId = ++profileRequest.current;
    profileLoading.current = true;
    if (initial) setProfileError(null);
    try {
      const profile = await fetchMe();
      if (requestId !== profileRequest.current) return;
      setUser(profile);
      saveMemberSnapshot(profile);
      setOfflineSavedAt(null);
      setProfileError(null);
      if (profile.account) {
        try {
          const hash = sessionStorage.getItem("member-card-link");
          if (hash && memberCardLinkToken(hash)) {
            sessionStorage.removeItem("member-card-link");
            navigateRef.current(`/dashboard/tessere${hash}`, { replace: true });
          }
        } catch { /* The original email link can be reopened after login. */ }
      }
    } catch (err) {
      if (requestId !== profileRequest.current) return;
      if (err instanceof AuthError) {
        clearMemberSnapshot();
        setUser(null);
        const { pathname, hash } = window.location;
        const hasCardLink = pathname === "/dashboard/tessere" && memberCardLinkToken(hash);
        if (hasCardLink) {
          try { sessionStorage.setItem("member-card-link", hash); }
          catch { /* The original email link can be reopened after login. */ }
        }
        navigateRef.current(hasCardLink ? "/login?personal=1" : "/login", { replace: true });
        return;
      }
      if (!initial && userRef.current) return;
      const cached = readMemberSnapshot();
      if (cached && (navigator.onLine === false || err instanceof TypeError)) {
        setUser(cached.profile);
        setOfflineSavedAt(cached.savedAt);
        setProfileError("Modalità offline: stai visualizzando l'ultima tessera sincronizzata.");
      } else {
        setUser(null);
        setProfileError(err instanceof Error ? err.message : "Errore nel caricamento profilo");
      }
    } finally {
      if (requestId === profileRequest.current) {
        profileLoading.current = false;
        setLoading(false);
      }
    }
  }, []);

  useEffect(() => {
    void loadProfile(true);
    return () => { profileRequest.current += 1; };
  }, [loadProfile]);

  useSessionRevalidation(() => {
    if (!profileLoading.current) void loadProfile(false);
  });

  const displayName = user ? `${user.first_name} ${user.last_name}` : null;
  const orgName = user?.organization?.club_display_name || user?.organization?.name || null;
  const statusInfo = user ? STATUS_MAP[memberAccountStatus(user)] ?? null : null;
  const mobileNavItems = useMemo(
    (): MobileDashboardNavItem[] => [
      { key: "home", label: "Riepilogo", to: "/dashboard", exact: true, icon: "home" as const },
      { key: "cards", label: "Tessere", to: "/dashboard/tessere", icon: "cards" as const },
      { key: "bookings", label: "Prenotazioni", to: "/dashboard/prenotazioni", activeMatch: ["/dashboard/prenotazioni"], icon: "book" as const },
      { key: "documents", label: "Documenti", to: "/dashboard/documenti", activeMatch: ["/dashboard/documenti"], icon: "docs" as const },
      { key: "profile", label: "Profilo", to: "/dashboard/profilo", activeMatch: ["/dashboard/profilo"], icon: "user" as const },
    ],
    [],
  );

  return (
    <div className="app-shell min-h-screen">
      {/* Header band */}
      <header className="app-header sticky top-0 z-50 transition-all">
        <div className="container-shell flex items-center justify-between h-16 md:h-20">
          <div className="flex min-w-0 flex-1 items-center gap-3 sm:gap-6">
            <div className="hidden shrink-0 sm:block">
              <Link to="/" className="flex items-center gap-3 transition-transform hover:scale-95 group">
                <img
                  src={`${import.meta.env.BASE_URL}assonam-logo.svg`}
                  alt="ASSONAM"
                  className="h-8 md:h-10 w-auto"
                />
                <span className="font-display font-bold text-xl tracking-tight text-neutral-900 hidden lg:block group-hover:text-brand transition-colors">
                  ASSONAM
                </span>
              </Link>
            </div>
            <div className="min-w-0 flex-1 border-l border-neutral-200/60 pl-6 ml-2 hidden sm:block">
              {loading ? (
                <div className="space-y-1.5">
                  <Skeleton className="h-4 w-40" />
                  <Skeleton className="h-3 w-48" />
                </div>
              ) : (
                <div className="flex flex-col justify-center h-full">
                  <div className="flex items-center gap-2.5">
                    <h1 className="truncate text-base font-bold tracking-tight text-neutral-900 leading-none">
                      {displayName ?? "Area riservata"}
                    </h1>
                    {statusInfo && (
                      <span
                        className={`inline-flex items-center rounded-full border px-2 py-0.5 text-[9px] font-bold tracking-normal leading-none ${statusInfo.color}`}
                      >
                        {statusInfo.label}
                      </span>
                    )}
                  </div>
                  {orgName && (
                    <p className="truncate text-[11px] font-medium text-neutral-500 tracking-normal opacity-80 mt-1 leading-none">
                      <Link to="/dashboard/tessere" title="Cambia club">{orgName} · Cambia club</Link>
                    </p>
                  )}
                </div>
              )}
            </div>
            
            {/* Mobile Header Title */}
            <div className="sm:hidden min-w-0 flex-1">
              <div className="flex items-center gap-3">
                <Link to="/" className="shrink-0 transition-transform hover:scale-95">
                  <img
                    src={`${import.meta.env.BASE_URL}assonam-logo.svg`}
                    alt="ASSONAM"
                    className="h-8 w-auto"
                  />
                </Link>
                <div className="w-px h-6 bg-neutral-200/60"></div>
                <Link to="/dashboard/tessere" className="member-mobile-identity" aria-label={`Cambia club: ${orgName || "Le mie tessere"}`}>
                  <h1 className="truncate text-sm font-bold tracking-tight text-neutral-900">{displayName ?? "Area riservata"}</h1>
                  <span>{orgName || "Le mie tessere"} <span aria-hidden="true">⌄</span></span>
                </Link>
              </div>
            </div>
          </div>
          <div className="flex shrink-0 items-center gap-2 sm:gap-4">
            <ThemeToggle />
            {!loading && user && <MemberNotificationBell />}
            <Link className="link-muted hidden text-sm font-bold tracking-tight sm:block" to="/">
              Sito pubblico
            </Link>
            <div className="app-divider hidden h-4 w-px sm:block" />
            {!loading && user && (
              <div className="hidden md:block"><MemberLogoutButton compact /></div>
            )}
          </div>
        </div>
      </header>

      {/* Main content */}
      <main className="member-dashboard-main dashboard-mobile-safe mx-auto w-full max-w-[100rem] px-6 py-8 md:pb-8">
        <div className="md:flex md:gap-12">
          {/* Sidebar — desktop */}
          <aside className="hidden w-60 shrink-0 md:block">
            <div className="surface sticky top-24 p-5">
              <h2 className="text-[10px] font-bold tracking-normal text-neutral-400/80 mb-5">
                Menu principale
              </h2>
              <nav className="flex flex-col gap-1.5" aria-label="Dashboard navigation">
                {NAV_ITEMS.map((item) => (
                  <NavLink
                    key={item.label}
                    className={linkClass}
                    to={item.to}
                    onMouseEnter={() => prefetchDashboardRoute(item.to)}
                    onFocus={() => prefetchDashboardRoute(item.to)}
                    onTouchStart={() => prefetchDashboardRoute(item.to)}
                    end={item.end}
                  >
                    <div className="flex h-5 w-5 items-center justify-center transition-colors">
                      <svg
                        className="h-4 w-4"
                        viewBox="0 0 24 24"
                        fill="none"
                        stroke="currentColor"
                        strokeWidth={2}
                        strokeLinecap="round"
                        strokeLinejoin="round"
                      >
                        <path d={item.icon} />
                      </svg>
                    </div>
                    {item.label}
                  </NavLink>
                ))}
              </nav>

              <div className="mt-8 pt-6 border-t border-neutral-100/80">
                <ReviewGuideButton className="mb-4 w-full" />
                <Link
                  className="flex items-center gap-2.5 px-3 py-2 text-sm font-semibold text-neutral-400 transition-colors hover:text-brand"
                  to="/"
                >
                  <svg
                    className="h-4 w-4"
                    viewBox="0 0 24 24"
                    fill="none"
                    stroke="currentColor"
                    strokeWidth={2}
                    strokeLinecap="round"
                    strokeLinejoin="round"
                  >
                    <path d="M10.5 19.5 3 12m0 0 7.5-7.5M3 12h18" />
                  </svg>
                  Home pubblica
                </Link>
              </div>
            </div>
          </aside>

          <div className="member-dashboard-content mt-8 min-w-0 flex-1 md:mt-0">
            {offlineSavedAt ? <div className="member-home__offline" role="status">Tessera offline - Ultima sincronizzazione: {new Intl.DateTimeFormat("it-IT", { dateStyle: "short", timeStyle: "short" }).format(offlineSavedAt)}. Lo stato verrà verificato all’ingresso.</div> : null}
            <Suspense fallback={<Skeleton className="h-28" />}><Outlet context={{ user, loading, profileError, offline: offlineSavedAt !== null, reloadProfile: () => loadProfile(true) } satisfies DashboardContext} /></Suspense>
          </div>
        </div>
      </main>

      {!loading && user && <MobileDashboardNav items={mobileNavItems} />}
      {!loading && user && <OnboardingTour role="member" />}
    </div>
  );
};

export default DashboardLayout;
