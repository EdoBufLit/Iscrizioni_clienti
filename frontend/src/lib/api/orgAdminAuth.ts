// API domain module: orgAdminAuth. Generated from the Phase 4 api.ts surface without semantic changes.
import { AuthError, fetch, shareAuthRequest } from "./http";
import { observeAuthIdentity } from "../authCacheSync";
import { safeOrgAdminNext } from "../orgAdminNavigation";
import { invalidateSwrCache } from "../swrCache";

// ── Org Admin ────────────────────────────────────────────────────

export type OrgAdminProfile = {
  id: number;
  email: string;
  org_id: number;
  role: string;
  mfa_enabled?: boolean;
  session_id?: number;
  organization: {
    id: number;
    name: string;
    slug: string;
    accounting_enabled: boolean;
    communications_enabled?: boolean;
  } | null;
};

export async function requestOrgAdminMagicLink(
  email: string,
  next?: string,
): Promise<{ ok: boolean }> {
  const body = new FormData();
  body.append("email", email);
  const destination = safeOrgAdminNext(next);
  if (destination) body.append("next", destination);
  const res = await fetch("/api/org-admin/auth/magic-link", {
    method: "POST",
    body,
  });
  if (!res.ok) throw new Error("Request failed");
  return res.json();
}

export type OrgAdminLoginVerification = {
  ok: boolean;
  redirect_to?: string;
  mfa_required?: boolean;
  challenge?: string;
  recovery_codes_remaining?: number;
};

export async function verifyOrgAdminToken(
  token: string,
  next?: string,
): Promise<OrgAdminLoginVerification> {
  // Use default redirect behavior to ensure cookies are set correctly by the browser
  const destination = safeOrgAdminNext(next);
  const query = new URLSearchParams({ token, ...(destination ? { next: destination } : {}) });
  const res = await fetch(`/api/org-admin/auth/verify?${query}`);

  // If successful, the backend redirects to the dashboard (200 OK HTML)
  // If failed, it returns 400 or similar
  if (!res.ok) throw new Error("Invalid or expired token");
  const contentType = res.headers.get("content-type") || "";
  if (contentType.includes("application/json")) return res.json();
  return { ok: true, redirect_to: destination || "/org-admin" };
}

export async function verifyOrgAdminCode(
  email: string,
  code: string,
  next?: string,
): Promise<OrgAdminLoginVerification> {
  const body = new FormData();
  body.append("email", email);
  body.append("code", code);
  const destination = safeOrgAdminNext(next);
  if (destination) body.append("next", destination);
  const res = await fetch("/api/org-admin/auth/verify-code", {
    method: "POST",
    body,
  });
  if (!res.ok) throw new Error("Invalid or expired code");
  return res.json();
}

export async function verifyOrgAdminMfa(
  challenge: string,
  code: string,
  useRecoveryCode = false,
  next?: string,
): Promise<OrgAdminLoginVerification> {
  const res = await fetch("/api/org-admin/auth/mfa/verify", {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ challenge, code, use_recovery_code: useRecoveryCode, next: safeOrgAdminNext(next) ?? undefined }),
  });
  if (!res.ok) throw new Error("Invalid authentication code");
  return res.json();
}

export type OrgAdminSessionInfo = {
  id: number;
  created_at: string | null;
  last_seen_at: string | null;
  expires_at: string;
  user_agent: string | null;
  ip_hash: string | null;
  mfa_verified: boolean;
  current: boolean;
};

export type OrgAdminSecurityInfo = {
  mfa_enabled: boolean;
  recovery_codes_remaining: number;
  sessions: OrgAdminSessionInfo[];
};

export type OrgAdminMfaSetup = {
  secret: string;
  provisioning_uri: string;
  qr_data_uri: string;
};

export type OrgAdminMfaSetupEmailStepUp = {
  ok: boolean;
  masked_email: string;
  expires_in_seconds: number;
  resend_after_seconds: number;
};

export async function requestOrgAdminMfaSetupEmailCode(): Promise<OrgAdminMfaSetupEmailStepUp> {
  const res = await fetch("/api/org-admin/auth/mfa/setup/email/request", { method: "POST" });
  if (!res.ok) throw new Error("Impossibile inviare il codice di sicurezza");
  return res.json();
}

export async function verifyOrgAdminMfaSetupEmailCode(
  code: string,
): Promise<{ ok: boolean; setup_authorized: boolean; expires_in_seconds: number }> {
  const res = await fetch("/api/org-admin/auth/mfa/setup/email/verify", {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ code }),
  });
  if (!res.ok) throw new Error("Codice di sicurezza non valido o scaduto");
  return res.json();
}

export async function setupOrgAdminMfa(): Promise<OrgAdminMfaSetup> {
  const res = await fetch("/api/org-admin/auth/mfa/setup", { method: "POST" });
  if (!res.ok) throw new Error("Impossibile avviare la configurazione MFA");
  return res.json();
}

export async function confirmOrgAdminMfa(
  code: string,
): Promise<{ ok: boolean; recovery_codes: string[] }> {
  const res = await fetch("/api/org-admin/auth/mfa/setup/confirm", {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ code, use_recovery_code: false }),
  });
  if (!res.ok) throw new Error("Codice non valido");
  return res.json();
}

export async function fetchOrgAdminSecurity(): Promise<OrgAdminSecurityInfo> {
  const res = await fetch("/api/org-admin/auth/security");
  if (res.status === 401) throw new AuthError("Not authenticated");
  if (!res.ok) throw new Error("Impossibile caricare le impostazioni di sicurezza");
  return res.json();
}

export async function regenerateOrgAdminRecoveryCodes(
  code: string,
  useRecoveryCode = false,
): Promise<{ ok: boolean; recovery_codes: string[] }> {
  const res = await fetch("/api/org-admin/auth/mfa/recovery-codes/regenerate", {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ code, use_recovery_code: useRecoveryCode }),
  });
  if (!res.ok) throw new Error("Codice non valido");
  return res.json();
}

export async function revokeOrgAdminSession(
  sessionId: number,
): Promise<{ ok: boolean; current: boolean }> {
  const res = await fetch(`/api/org-admin/auth/sessions/${sessionId}`, { method: "DELETE" });
  if (!res.ok) throw new Error("Impossibile revocare la sessione");
  return res.json();
}

export async function revokeOtherOrgAdminSessions(): Promise<{
  ok: boolean;
  revoked_count: number;
}> {
  const res = await fetch("/api/org-admin/auth/sessions/revoke-others", { method: "POST" });
  if (!res.ok) throw new Error("Impossibile revocare le altre sessioni");
  return res.json();
}

export async function fetchOrgAdminMe(signal?: AbortSignal): Promise<OrgAdminProfile> {
  const load = async () => {
    const res = await fetch("/api/org-admin/auth/me", { signal });
    if (res.status === 401) throw new AuthError("Not authenticated");
    if (!res.ok) {
      const reference = res.headers.get("X-Request-Id");
      const message = res.status === 403 ? "Accesso al profilo non consentito." : "Profilo temporaneamente non disponibile.";
      throw new Error(reference ? `${message} (ref: ${reference})` : message);
    }
    const profile: OrgAdminProfile = await res.json();
    observeAuthIdentity("org-admin", profile.id, profile.org_id);
    return profile;
  };
  return signal ? load() : shareAuthRequest("org-admin:me", load);
}

export async function orgAdminLogout(): Promise<void> {
  invalidateSwrCache("org-admin:");
  await fetch("/api/org-admin/auth/logout", { method: "POST" });
}
