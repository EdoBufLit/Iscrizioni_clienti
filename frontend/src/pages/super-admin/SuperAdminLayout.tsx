import "./SuperAdmin.css";
import { Suspense, useCallback, useEffect, useMemo, useRef, useState } from "react";
import Skeleton from "../../components/ui/Skeleton";
import { prefetchDashboardRoute } from "../../lib/apiPrefetch";
import { useSessionRevalidation } from "../../hooks/useSessionRevalidation";
import { Link, Outlet, useLocation, useNavigate } from "react-router-dom";
import {
  fetchSuperAdminMe,
  superAdminLogout,
  fetchVersion,
  AuthError,
  type SuperAdminProfile,
  type VersionInfo,
} from "../../lib/api";
import { applySeo } from "../../lib/seo";
import MobileDashboardNav, { type MobileDashboardNavItem } from "../../components/ui/MobileDashboardNav";
import ThemeToggle from "../../components/theme/ThemeToggle";
import { useStatePlatformCapabilities } from "../../hooks/useStatePlatformCapabilities";
import AffiliationNotificationBell from "./components/AffiliationNotificationBell";
import { SuperAdminIcon, type SuperAdminIconName } from "./components/SuperAdminPrimitives";

const SuperAdminLayout = () => {
  const navigate = useNavigate();
  const location = useLocation();
  const navigateRef = useRef(navigate);
  navigateRef.current = navigate;
  const { capabilities } = useStatePlatformCapabilities();

  const [profile, setProfile] = useState<SuperAdminProfile | null>(null);
  const [ver, setVer] = useState<VersionInfo | null>(null);
  const [loading, setLoading] = useState(true);
  const [profileError, setProfileError] = useState("");
  const [profileAttempt, setProfileAttempt] = useState(0);
  const profileRequest = useRef(0);
  const profileLoading = useRef(false);

  useEffect(() => {
    applySeo({ title: "Super Admin", description: "Pannello super admin ASSO.N.A.M.", noindex: true });
  }, []);

  useEffect(() => {
    prefetchDashboardRoute(location.pathname);
  }, []);

  const loadProfile = useCallback(async (initial: boolean) => {
    const requestId = ++profileRequest.current;
    profileLoading.current = true;
    if (initial) {
      setLoading(true);
      setProfileError("");
    }
    try {
      const next = await fetchSuperAdminMe();
      if (requestId !== profileRequest.current) return;
      setProfile(next);
      setProfileError("");
    } catch (err) {
      if (requestId !== profileRequest.current) return;
      if (err instanceof AuthError) {
        setProfile(null);
        navigateRef.current("/super-admin/login", { replace: true });
        return;
      }
      if (initial) setProfileError(err instanceof Error ? err.message : "Profilo temporaneamente non disponibile.");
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
  }, [loadProfile, profileAttempt]);

  useSessionRevalidation(() => {
    if (!profileLoading.current) void loadProfile(false);
  });

  useEffect(() => {
    let active = true;
    fetchVersion().then((info) => { if (active) setVer(info); }).catch(() => {});
    return () => { active = false; };
  }, []);

  const handleLogout = async () => {
    await superAdminLogout();
    navigate("/super-admin/login", { replace: true });
  };

  const navLinks: Array<{ label: string; path: string; icon: SuperAdminIconName }> = [
    { label: "Associazioni", path: "/super-admin/associazioni", icon: "users" },
    { label: "Affiliazioni", path: "/super-admin/affiliazioni", icon: "user" },
    { label: "Documenti", path: "/super-admin/documenti", icon: "documents" },
    { label: "Centro assistenza", path: "/super-admin/assistenza", icon: "documents" },
    { label: "Modulistica", path: "/super-admin/modulistica", icon: "documents" },
    { label: "Comunicazioni", path: "/super-admin/comunicazioni", icon: "mail" },
    { label: "Amministratori", path: "/super-admin/org-admins", icon: "shield" },
    { label: "Registro lotti", path: "/super-admin/registro-lotti", icon: "cards" },
    { label: "Crediti tessere", path: "/super-admin/crediti-tessere", icon: "wallet" },
    { label: "Libro Soci", path: "/super-admin/soci", icon: "book" },
    { label: "Sicurezza", path: "/super-admin/sicurezza", icon: "shield" },
    { label: "Chiusura annuale", path: "/super-admin/chiusura-annuale", icon: "clock" },
    { label: "Registro attività", path: "/super-admin/registro-attivita", icon: "book" },
  ];

  const mobilePrimaryNav = useMemo(
    (): MobileDashboardNavItem[] => [
      { key: "orgs", label: "Associazioni", to: "/super-admin/associazioni", activeMatch: ["/super-admin/associazioni"], icon: "building" as const },
      { key: "affiliations", label: "Affiliazioni", to: "/super-admin/affiliazioni", activeMatch: ["/super-admin/affiliazioni"], icon: "chart" as const },
      { key: "documents", label: "Documenti", to: "/super-admin/documenti", activeMatch: ["/super-admin/documenti"], icon: "docs" as const },
      { key: "modulistica", label: "Modulistica", to: "/super-admin/modulistica", icon: "docs" as const },
      { key: "lots", label: "Registro lotti", to: "/super-admin/registro-lotti", activeMatch: ["/super-admin/registro-lotti"], icon: "cards" as const },
    ],
    [],
  );

  const mobileMoreNav = useMemo(
    (): MobileDashboardNavItem[] => [
      { key: "help", label: "Centro assistenza", to: "/super-admin/assistenza", icon: "book" as const },
      { key: "communications", label: "Comunicazioni", to: "/super-admin/comunicazioni", activeMatch: ["/super-admin/comunicazioni"], icon: "book" as const },
      { key: "admins", label: "Amministratori", to: "/super-admin/org-admins", activeMatch: ["/super-admin/org-admins"], icon: "shield" as const },
      { key: "card-credits", label: "Crediti tessere", to: "/super-admin/crediti-tessere", activeMatch: ["/super-admin/crediti-tessere"], icon: "cards" as const },
      { key: "members", label: "Libro Soci", to: "/super-admin/soci", activeMatch: ["/super-admin/soci"], icon: "book" as const },
      { key: "security", label: "Sicurezza", to: "/super-admin/sicurezza", activeMatch: ["/super-admin/sicurezza"], icon: "shield" as const },
      { key: "annual", label: "Chiusura annuale", to: "/super-admin/chiusura-annuale", activeMatch: ["/super-admin/chiusura-annuale"], icon: "chart" as const },
      { key: "audit", label: "Registro attività", to: "/super-admin/registro-attivita", activeMatch: ["/super-admin/registro-attivita"], icon: "book" as const },
      { key: "site", label: "Torna al sito", to: "/", icon: "globe" as const },
      {
        key: "logout",
        label: "Esci",
        icon: "logout" as const,
        tone: "danger" as const,
        onSelect: handleLogout,
      },
    ],
    [],
  );

  return (
    <div className="app-shell super-admin-v2 min-h-screen">
      <header className="sa-header sticky top-0 z-50 transition-all">
        <div className="container-shell sa-header__top">
          <div className="sa-header__brand">
            <Link to="/" className="sa-header__logo">
              <img
                src={`${import.meta.env.BASE_URL}assonam-logo.svg`}
                alt="ASSONAM"
              />
              <span className="hidden text-xl font-black tracking-tight md:inline">ASSONAM</span>
            </Link>
            <div className="sa-header__identity">
              <div className="sa-header__workspace">
                Governance
                <span className="sa-header__role">Super Admin</span>
              </div>
              {profile ? <p className="sa-header__email">{profile.email}</p> : loading ? <Skeleton className="mt-1 h-3 w-36" /> : null}
            </div>
          </div>
          <div className="sa-header__actions">
            {profile && capabilities?.affiliazioneEnabled && <AffiliationNotificationBell />}
            <ThemeToggle />
            <Link className="sa-header__public hidden sm:inline-flex" to="/">
              Sito pubblico
              <SuperAdminIcon name="link" className="h-4 w-4" />
            </Link>
            <button
              className="sa-btn"
              type="button"
              onClick={handleLogout}
            >
              Esci
              <SuperAdminIcon name="chevron" className="h-4 w-4" />
            </button>
          </div>
        </div>

        <div className="container-shell">
          <nav className="sa-nav" aria-label="Navigazione super admin">
            {navLinks.map((link) => {
              const isActive = location.pathname.startsWith(link.path);
              return (
                <Link
                  key={link.path}
                  to={link.path}
                  onMouseEnter={() => prefetchDashboardRoute(link.path)}
                  onFocus={() => prefetchDashboardRoute(link.path)}
                  onTouchStart={() => prefetchDashboardRoute(link.path)}
                  className={`sa-nav__item ${isActive ? "is-active" : ""}`}
                >
                  <SuperAdminIcon name={link.icon} />
                  {link.label}
                </Link>
              );
            })}
          </nav>
        </div>
      </header>

      <main className="dashboard-mobile-safe container-shell py-7 animate-in fade-in duration-500 md:pb-10">
        {profile ? (
          <Suspense fallback={<Skeleton className="h-28" />}><Outlet context={{ profile }} /></Suspense>
        ) : profileError ? (
          <div role="alert" className="surface p-5">
            <p>{profileError}</p>
            <button type="button" className="sa-btn mt-4" onClick={() => setProfileAttempt((attempt) => attempt + 1)}>
              Riprova
            </button>
          </div>
        ) : (
          <Skeleton className="h-64 w-full" />
        )}
      </main>

      {/* Version footer */}
      {ver && (
        <footer className="container-shell pb-8 pt-4 text-[10px] font-bold uppercase tracking-widest text-neutral-400">
          Core Engine v{ver.version}
          {ver.git_sha ? ` [${ver.git_sha.slice(0, 7)}]` : ""}
        </footer>
      )}

      <MobileDashboardNav
        items={mobilePrimaryNav}
        moreItems={mobileMoreNav}
        moreTitle="Altro"
      />
    </div>
  );
};

export default SuperAdminLayout;
