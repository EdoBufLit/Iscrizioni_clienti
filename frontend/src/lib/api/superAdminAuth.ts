// API domain module: superAdminAuth. Generated from the Phase 4 api.ts surface without semantic changes.
import { AuthError, fetch, parseApiErrorDetail, shareAuthRequest } from "./http";
import { observeAuthIdentity } from "../authCacheSync";

export type SuperAdminProfile = {
  id: number;
  email: string;
  role: string;
  mfa_enabled?: boolean;
  recovery_codes_remaining?: number;
  session_id?: number;
};

export type SuperAdminLoginResult = {
  ok: boolean;
  status: "authenticated" | "mfa_required" | "mfa_setup_required";
  challenge_token?: string;
  secret?: string;
  qr_data_uri?: string;
  expires_in_seconds?: number;
  recovery_codes?: string[];
  recovery_codes_remaining?: number;
  used_recovery_code?: boolean;
};

export type SuperAdminSessionInfo = {
  id: number;
  created_at: string;
  last_seen_at: string;
  absolute_expires_at: string;
  user_agent: string | null;
  ip_hash: string | null;
  current: boolean;
};

export async function superAdminLogin(
  email: string,
  password: string,
): Promise<SuperAdminLoginResult> {
  const res = await fetch("/api/super-admin/auth/login", {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ email, password }),
  });
  if (res.status === 401) throw new AuthError("Invalid credentials");
  if (!res.ok) throw new Error(await parseApiErrorDetail(res, "Login failed"));
  return res.json();
}

export async function confirmSuperAdminTotp(
  challengeToken: string,
  code: string,
): Promise<SuperAdminLoginResult> {
  const res = await fetch("/api/super-admin/auth/mfa/totp/confirm", {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ challenge_token: challengeToken, code }),
  });
  if (res.status === 401) throw new AuthError("Invalid authentication code");
  if (!res.ok) throw new Error(await parseApiErrorDetail(res, "Impossibile attivare MFA"));
  return res.json();
}

export async function verifySuperAdminMfa(
  challengeToken: string,
  code: string,
): Promise<SuperAdminLoginResult> {
  const res = await fetch("/api/super-admin/auth/mfa/verify", {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ challenge_token: challengeToken, code }),
  });
  if (res.status === 401) throw new AuthError("Invalid authentication code");
  if (!res.ok) throw new Error(await parseApiErrorDetail(res, "Impossibile verificare MFA"));
  return res.json();
}

export async function stepUpSuperAdmin(code: string): Promise<void> {
  const res = await fetch("/api/super-admin/auth/step-up", {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ code }),
  });
  if (!res.ok) throw new Error(await parseApiErrorDetail(res, "Codice non valido"));
}

export async function fetchSuperAdminSessions(): Promise<SuperAdminSessionInfo[]> {
  const res = await fetch("/api/super-admin/auth/sessions");
  if (res.status === 401) throw new AuthError("Not authenticated");
  if (!res.ok) throw new Error(await parseApiErrorDetail(res, "Errore caricamento sessioni"));
  const payload = await res.json();
  return Array.isArray(payload?.items) ? payload.items : [];
}

export async function revokeSuperAdminSession(sessionId: number): Promise<void> {
  const res = await fetch(`/api/super-admin/auth/sessions/${sessionId}`, { method: "DELETE" });
  if (!res.ok) throw new Error(await parseApiErrorDetail(res, "Errore revoca sessione"));
}

export async function revokeOtherSuperAdminSessions(): Promise<number> {
  const res = await fetch("/api/super-admin/auth/sessions/revoke-others", { method: "POST" });
  if (!res.ok) throw new Error(await parseApiErrorDetail(res, "Errore revoca sessioni"));
  const payload = await res.json();
  return Number(payload?.revoked || 0);
}

export async function regenerateSuperAdminRecoveryCodes(): Promise<string[]> {
  const res = await fetch("/api/super-admin/auth/recovery-codes/regenerate", { method: "POST" });
  if (!res.ok) throw new Error(await parseApiErrorDetail(res, "Errore rigenerazione codici"));
  const payload = await res.json();
  return Array.isArray(payload?.recovery_codes) ? payload.recovery_codes : [];
}

export async function changeSuperAdminPassword(
  currentPassword: string,
  newPassword: string,
): Promise<void> {
  const res = await fetch("/api/super-admin/auth/password", {
    method: "PUT",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ current_password: currentPassword, new_password: newPassword }),
  });
  if (!res.ok) throw new Error(await parseApiErrorDetail(res, "Errore cambio password"));
}

export async function fetchSuperAdminMe(): Promise<SuperAdminProfile> {
  return shareAuthRequest("super-admin:me", async () => {
    const res = await fetch("/api/super-admin/auth/me");
    if (res.status === 401) throw new AuthError("Not authenticated");
    if (!res.ok) throw new Error("Failed to fetch profile");
    const profile: SuperAdminProfile = await res.json();
    observeAuthIdentity("super-admin", profile.id);
    return profile;
  });
}

export async function superAdminLogout(): Promise<void> {
  await fetch("/api/super-admin/auth/logout", { method: "POST" });
}
