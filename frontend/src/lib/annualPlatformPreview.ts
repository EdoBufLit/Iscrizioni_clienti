import { usePublicAnnualEdition } from "../themes/usePublicAnnualEdition";

const AUTH_PATHS = new Set([
  "/login", "/recupera-password", "/auth/verify", "/org-admin/login",
  "/org-admin/callback", "/super-admin/login", "/completa-iscrizione", "/conferma-contatto",
]);

export function useAnnualPlatformPreviewEnabled() {
  const published = usePublicAnnualEdition();
  return published || (import.meta.env.DEV && import.meta.env.VITE_ANNUAL_PLATFORM_PREVIEW === "true");
}

export function isAnnualAuthPreviewPath(pathname: string) {
  return AUTH_PATHS.has(pathname.replace(/\/+$/, "").toLowerCase());
}
