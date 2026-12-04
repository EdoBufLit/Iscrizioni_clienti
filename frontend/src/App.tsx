import { lazy, Suspense } from "react";
import { Navigate, Route, Routes } from "react-router-dom";
import ErrorBoundary from "./components/ErrorBoundary";

import { ToastProvider } from "./components/ui/ToastProvider";
import { UnsavedChangesProvider } from "./components/ui/UnsavedChangesProvider";
import { useStatePlatformCapabilities } from "./hooks/useStatePlatformCapabilities";
import { AFFILIATION_TERMS_PATH } from "./lib/affiliationTerms";

const Layout = lazy(() => import("./components/Layout"));
const Home = lazy(() => import("./pages/Home"));
const Associazioni = lazy(() => import("./pages/Associazioni"));
const Servizi = lazy(() => import("./pages/Servizi"));
const Affiliazione = lazy(() => import("./pages/Affiliazione"));
const AffiliazioneInfo = lazy(() => import("./pages/AffiliazioneInfo"));
const CondizioniAffiliazione = lazy(() => import("./pages/CondizioniAffiliazione"));
const AffiliazioneDettaglio = lazy(() => import("./pages/AffiliazioneDettaglio"));
const Iscrizione = lazy(() => import("./pages/Iscrizione"));
const IscrizionePagamentoEsito = lazy(() => import("./pages/IscrizionePagamentoEsito"));
const Contatti = lazy(() => import("./pages/Contatti"));
const Privacy = lazy(() => import("./pages/Privacy"));
const Login = lazy(() => import("./pages/Login"));
const PasswordReset = lazy(() => import("./pages/PasswordReset"));
const MagicLinkVerify = lazy(() => import("./pages/MagicLinkVerify"));
const MemberDocumentCorrection = lazy(() => import("./pages/MemberDocumentCorrection"));
const MemberOnboarding = lazy(() => import("./pages/MemberOnboarding"));
const MemberContactConfirmation = lazy(() => import("./pages/MemberContactConfirmation"));
const BookingReminderResponsePage = lazy(() => import("./pages/BookingReminderResponsePage"));
const WalletGoogleAdd = lazy(() => import("./pages/WalletGoogleAdd"));
const ReservedAreaRedirect = lazy(() => import("./pages/ReservedAreaRedirect"));
const InvitoAffiliazioneRedirect = lazy(() => import("./pages/InvitoAffiliazioneRedirect"));
const PienissimoThankYouPage = lazy(() => import("./pages/PienissimoThankYouPage"));
const PublicFormPage = lazy(() => import("./pages/PublicFormPage"));
const AttendanceStationScanner = lazy(() => import("./pages/AttendanceStationScanner"));
const StripeDemoStorefrontPage = lazy(() => import("./pages/StripeDemoStorefrontPage"));
const StripeDemoStorefrontResultPage = lazy(() => import("./pages/StripeDemoStorefrontResultPage"));
const NotFound = lazy(() => import("./pages/NotFound"));

const DashboardLayout = lazy(() => import("./pages/dashboard/DashboardLayout"));
const DashboardHome = lazy(() => import("./pages/dashboard/DashboardHome"));
const DashboardCards = lazy(() => import("./pages/dashboard/DashboardCards"));
const DashboardProfile = lazy(() => import("./pages/dashboard/DashboardProfile"));
const DashboardDocuments = lazy(() => import("./pages/dashboard/DashboardDocuments"));
const DashboardBookings = lazy(() => import("./pages/dashboard/DashboardBookings"));

const AdminLayout = lazy(() => import("./pages/admin/AdminLayout"));
const AdminHome = lazy(() => import("./pages/admin/AdminHome"));
const AdminAffiliations = lazy(() => import("./pages/admin/AdminAffiliations"));

const SuperAdminLogin = lazy(() => import("./pages/super-admin/SuperAdminLogin"));
const SuperAdminLayout = lazy(() => import("./pages/super-admin/SuperAdminLayout"));
const SuperAdminOrgAdmins = lazy(() => import("./pages/super-admin/SuperAdminOrgAdmins"));
const SuperAdminOrganizations = lazy(() => import("./pages/super-admin/SuperAdminOrganizations"));
const SuperAdminMemberDetail = lazy(() => import("./pages/super-admin/SuperAdminMemberDetail"));
const SuperAdminAffiliations = lazy(() => import("./pages/super-admin/SuperAdminAffiliations"));
const SuperAdminDocuments = lazy(() => import("./pages/super-admin/SuperAdminDocuments"));
const SuperAdminCommunications = lazy(() => import("./pages/super-admin/SuperAdminCommunications"));
const SuperAdminCardLots = lazy(() => import("./pages/super-admin/SuperAdminCardLots"));
const SuperAdminCardCredits = lazy(() => import("./pages/super-admin/SuperAdminCardCredits"));
const SuperAdminSecurity = lazy(() => import("./pages/super-admin/SuperAdminSecurity"));
const SuperAdminAnnualClosure = lazy(() => import("./pages/super-admin/SuperAdminAnnualClosure"));
const SuperAdminAudit = lazy(() => import("./pages/super-admin/SuperAdminAudit"));

const OrgAdminLogin = lazy(() => import("./pages/org-admin/OrgAdminLogin"));
const OrgAdminCallback = lazy(() => import("./pages/org-admin/OrgAdminCallback"));
const OrgAdminLayout = lazy(() => import("./pages/org-admin/OrgAdminLayout"));
const OrgAdminDashboard = lazy(() => import("./pages/org-admin/OrgAdminDashboard"));
const OrgAdminInvites = lazy(() => import("./pages/org-admin/OrgAdminInvites"));
const OrgAdminMembers = lazy(() => import("./pages/org-admin/OrgAdminMembers"));
const OrgAdminMemberDetail = lazy(() => import("./pages/org-admin/OrgAdminMemberDetail"));
const OrgAdminAttendance = lazy(() => import("./pages/org-admin/OrgAdminAttendance"));
const OrgAdminCards = lazy(() => import("./pages/org-admin/OrgAdminCards"));
const OrgAdminQuote = lazy(() => import("./pages/org-admin/OrgAdminQuote"));
const OrgAdminIncassi = lazy(() => import("./pages/org-admin/OrgAdminIncassi"));
const OrgAdminCommunications = lazy(() => import("./pages/org-admin/OrgAdminCommunications"));
const OrgAdminCentralCommunications = lazy(() => import("./pages/org-admin/OrgAdminCentralCommunications"));
const OrgAdminBookings = lazy(() => import("./pages/org-admin/OrgAdminBookings"));
const OrgAdminStripeDemoBilling = lazy(() => import("./pages/org-admin/OrgAdminStripeDemoBilling"));
const OrgAdminSettings = lazy(() => import("./pages/org-admin/OrgAdminSettings"));
const OrgAdminSharedDocuments = lazy(() => import("./pages/org-admin/OrgAdminSharedDocuments"));
const OrgAdminAccounting = lazy(() => import("./pages/org-admin/OrgAdminAccounting"));
const OrgAdminAudit = lazy(() => import("./pages/org-admin/OrgAdminAudit"));
const OrgAdminSecurity = lazy(() => import("./pages/org-admin/OrgAdminSecurity"));

const Loading = () => (
  <div className="flex justify-center py-16">
    <div className="surface px-8 py-6">
      <p className="text-sm text-neutral-500">Caricamento…</p>
    </div>
  </div>
);

const App = () => {
  const { capabilities, loading: capabilitiesLoading, error: capabilitiesError, refresh } = useStatePlatformCapabilities();
  const affiliazioneEnabled = capabilities?.affiliazioneEnabled === true;

  return (
    <ErrorBoundary>
      <ToastProvider>
        <UnsavedChangesProvider>
          {capabilitiesError ? <div role="alert" className="surface mx-auto max-w-3xl p-4 text-sm">
            Connessione temporaneamente non disponibile. Alcune funzioni non sono ancora state caricate.
            <button type="button" className="btn-secondary ml-3" onClick={() => void refresh()}>Riprova</button>
          </div> : null}
          <Suspense fallback={<Loading />}>
            <Routes>
              <Route
                path="scanner-presenze"
                element={<AttendanceStationScanner />}
              />
            <Route element={<Layout />}>
              <Route index element={<Home />} />
              <Route path="servizi" element={<Servizi />} />
              <Route
                path="affiliazione"
                element={
                  capabilitiesLoading || capabilitiesError ? (
                    <Loading />
                  ) : affiliazioneEnabled ? (
                    <Affiliazione />
                  ) : (
                    <Navigate to="/" replace />
                  )
                }
              />
              <Route
                path="invito/:slug"
                element={
                  capabilitiesLoading || capabilitiesError ? (
                    <Loading />
                  ) : affiliazioneEnabled ? (
                    <InvitoAffiliazioneRedirect />
                  ) : (
                    <Navigate to="/" replace />
                  )
                }
              />
              <Route path="affiliazione-info" element={<AffiliazioneInfo />} />
              <Route path={AFFILIATION_TERMS_PATH} element={<CondizioniAffiliazione />} />
              <Route path="associazioni" element={<Associazioni />} />
              <Route path="associazioni/:slug" element={<AffiliazioneDettaglio />} />
              <Route path="associazioni/:slug/iscrizione" element={<Iscrizione />} />
              <Route path="iscrizione/pagamento/esito" element={<IscrizionePagamentoEsito />} />
              <Route path="associazioni/:orgSlug/tessera" element={<PienissimoThankYouPage />} />
              <Route path="contatti" element={<Contatti />} />
              <Route path="privacy" element={<Privacy />} />
              <Route path="login" element={<Login />} />
              <Route path="recupera-password" element={<PasswordReset />} />
              <Route path="completa-iscrizione" element={<MemberOnboarding />} />
              <Route path="area-riservata" element={<ReservedAreaRedirect />} />
              <Route path="pienissimo/thank-you/:orgSlug" element={<PienissimoThankYouPage />} />
              <Route path="forms/:orgSlug/:slug" element={<PublicFormPage />} />
              <Route path="forms/:slug" element={<PublicFormPage />} />
              <Route path="stripe-demo/storefront/success" element={<StripeDemoStorefrontResultPage />} />
              <Route path="stripe-demo/storefront/cancel" element={<StripeDemoStorefrontResultPage />} />
              <Route path="stripe-demo/storefront/:accountId" element={<StripeDemoStorefrontPage />} />
              <Route path="auth/verify" element={<MagicLinkVerify />} />
              <Route path="dashboard/documenti/correzione" element={<MemberDocumentCorrection />} />
              <Route path="conferma-contatto" element={<MemberContactConfirmation />} />
              <Route path="b/:token" element={<BookingReminderResponsePage />} />
              <Route path="wallet/google/add" element={<WalletGoogleAdd />} />
              <Route path="dashboard" element={<DashboardLayout />}>
                <Route index element={<DashboardHome />} />
                <Route path="tessere" element={<DashboardCards />} />
                <Route path="prenotazioni" element={<DashboardBookings />} />
                <Route path="profilo" element={<DashboardProfile />} />
                <Route path="documenti" element={<DashboardDocuments />} />
              </Route>
              <Route path="admin" element={<AdminLayout />}>
                <Route index element={<AdminHome />} />
                <Route path="affiliazioni" element={<AdminAffiliations />} />
              </Route>
              <Route path="super-admin/login" element={<SuperAdminLogin />} />
              <Route path="super-admin" element={<SuperAdminLayout />}>
                <Route path="associazioni" element={<SuperAdminOrganizations />} />
                <Route path="affiliazioni" element={<SuperAdminAffiliations />} />
                <Route path="documenti" element={<SuperAdminDocuments />} />
                <Route path="comunicazioni" element={<SuperAdminCommunications />} />
                <Route path="org-admins" element={<SuperAdminOrgAdmins />} />
                <Route path="registro-lotti" element={<SuperAdminCardLots />} />
                <Route path="crediti-tessere" element={<SuperAdminCardCredits />} />
                <Route path="soci" element={<SuperAdminMemberDetail />} />
                <Route path="sicurezza" element={<SuperAdminSecurity />} />
                <Route path="chiusura-annuale" element={<SuperAdminAnnualClosure />} />
                <Route path="registro-attivita" element={<SuperAdminAudit />} />
              </Route>
              <Route path="org-admin/login" element={<OrgAdminLogin />} />
              <Route path="org-admin/callback" element={<OrgAdminCallback />} />
              <Route path="org-admin" element={<OrgAdminLayout />}>
                <Route index element={<OrgAdminDashboard />} />
                <Route path="inviti" element={<OrgAdminInvites />} />
                <Route path="soci" element={<OrgAdminMembers />} />
                <Route path="soci/:id" element={<OrgAdminMemberDetail />} />
                <Route path="presenze" element={<OrgAdminAttendance />} />
                <Route path="tessere" element={<OrgAdminCards />} />
                <Route path="quote" element={<OrgAdminQuote />} />
                <Route path="incassi" element={<OrgAdminIncassi />} />
                <Route path="prenotazioni" element={<OrgAdminBookings />} />
                <Route path="documenti" element={<OrgAdminSharedDocuments />} />
                <Route path="comunicazioni" element={<OrgAdminCommunications />} />
                <Route path="comunicazioni-assonam" element={<OrgAdminCentralCommunications />} />
                <Route path="billing" element={<OrgAdminStripeDemoBilling />} />
                <Route path="forms" element={<Navigate to="/org-admin/comunicazioni?tab=moduli" replace />} />
                <Route path="contabilita" element={<OrgAdminAccounting />} />
                <Route path="associazione" element={<OrgAdminSettings />} />
                <Route path="registro-attivita" element={<OrgAdminAudit />} />
                <Route path="sicurezza" element={<OrgAdminSecurity />} />
              </Route>
              <Route path="*" element={<NotFound />} />
            </Route>
            </Routes>
          </Suspense>
        </UnsavedChangesProvider>
      </ToastProvider>
    </ErrorBoundary>
  );
};

export default App;
