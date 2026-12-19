// API domain module: memberAuth. Generated from the Phase 4 api.ts surface without semantic changes.
import { AuthError, fetch, resolveClientVersion, shareAuthRequest } from "./http";
import type { MemberProfile } from "./member";
import type { AnnualMembershipTerm } from "./membership";
import { observeAuthIdentity } from "../authCacheSync";

export class MemberLoginError extends Error {
  constructor(public readonly status: number) {
    super("Richiesta di accesso non riuscita.");
  }
}

export async function requestMagicLink(
  email: string,
): Promise<{ status: string; message: string }> {
  const body = new FormData();
  body.append("email", email);
  const res = await fetch("/api/auth/login", { method: "POST", body });
  if (!res.ok) throw new MemberLoginError(res.status);
  return res.json();
}

export async function requestPasswordReset(
  email: string,
): Promise<{ status: string; message: string }> {
  const body = new FormData();
  body.append("email", email);
  const res = await fetch("/api/auth/password-reset/request", { method: "POST", body });
  if (!res.ok) throw new Error("Request failed");
  return res.json();
}

export async function confirmPasswordReset(data: {
  token: string;
  newPassword: string;
  confirmPassword: string;
}): Promise<{ status: string; message: string }> {
  const body = new FormData();
  body.append("token", data.token);
  body.append("new_password", data.newPassword);
  body.append("confirm_password", data.confirmPassword);
  const res = await fetch("/api/auth/password-reset/confirm", { method: "POST", body });
  if (res.status === 400) {
    const payload = await res.json().catch(() => null);
    throw new Error(payload?.detail ?? "Dati non validi");
  }
  if (!res.ok) throw new Error("Reset failed");
  return res.json();
}

export async function loginWithPassword(
  email: string,
  password: string,
): Promise<{ status: string; message: string; authenticated?: boolean }> {
  const body = new FormData();
  body.append("email", email);
  body.append("password", password);
  const res = await fetch("/api/auth/login", { method: "POST", body });
  if (!res.ok) throw new MemberLoginError(res.status);
  return res.json();
}

export async function registerMember(data: {
  email: string;
  password: string;
  first_name: string;
  last_name: string;
  phone?: string;
  fiscal_code?: string;
  org_slug?: string;
}): Promise<{ status: string; message: string; authenticated?: boolean; email_confirmation_required?: boolean }> {
  const body = new FormData();
  body.append("email", data.email);
  body.append("password", data.password);
  body.append("first_name", data.first_name);
  body.append("last_name", data.last_name);
  if (data.phone) body.append("phone", data.phone);
  if (data.fiscal_code) body.append("fiscal_code", data.fiscal_code);
  if (data.org_slug) body.append("org_slug", data.org_slug);
  const res = await fetch("/api/auth/register", { method: "POST", body });
  if (!res.ok) {
    const payload = await res.json().catch(() => null);
    throw new Error(payload?.detail ?? "Registrazione fallita.");
  }
  return res.json();
}

export async function joinOrganization(
  orgSlug: string,
  data: {
    first_name: string;
    last_name: string;
    birth_date: string;
    birth_place: string;
    birth_place_code: string;
    birth_place_foreign?: boolean;
    gender: "M" | "F";
    email: string;
    phone: string;
    fiscal_code: string;
    accept_statute: boolean;
    accepted_statute_version: string | null;
    accept_privacy: boolean;
    marketing_email_consent?: boolean;
    password?: string;
    payment_method: "CASH" | "BONIFICO";
    membership_type?: "annual" | "temporary";
    id_document?: File | null;
  },
): Promise<{
  status: string;
  organization?: string;
  id?: number;
  email_sent?: boolean;
  email_status?: string;
  warnings?: string[];
  active_card_page_url?: string;
  card_verification_token?: string;
  card_verification_url?: string;
  card_download_url?: string;
  card_wallet_apple_url?: string | null;
  checkout_required?: boolean;
  term?: AnnualMembershipTerm;
}> {
  const clientVersion = resolveClientVersion();
  const body = new FormData();
  body.append("first_name", data.first_name);
  body.append("last_name", data.last_name);
  body.append("birth_date", data.birth_date);
  body.append("birth_place", data.birth_place);
  body.append("birth_place_code", data.birth_place_code);
  body.append("birth_place_foreign", String(Boolean(data.birth_place_foreign)));
  body.append("gender", data.gender);
  body.append("email", data.email);
  body.append("phone", data.phone);
  body.append("fiscal_code", data.fiscal_code);
  body.append("accept_statute", String(data.accept_statute));
  if (data.accepted_statute_version) {
    body.append("accepted_statute_version", data.accepted_statute_version);
  }
  body.append("accept_privacy", String(data.accept_privacy));
  body.append("marketing_email_consent", String(Boolean(data.marketing_email_consent)));
  if (data.password) body.append("password", data.password);
  body.append("payment_method", data.payment_method);
  if (data.membership_type) body.append("membership_type", data.membership_type);
  body.append("client_version", clientVersion);

  if (data.id_document) {
    body.append("id_document", data.id_document);
  }
  const res = await fetch(`/api/join/${encodeURIComponent(orgSlug)}/submit`, {
    method: "POST",
    headers: {
      "X-Client-Version": clientVersion,
    },
    body,
  });
  if (res.status === 404) throw new Error("Associazione non trovata.");
  if (!res.ok) {
    const payload = await res.json().catch(() => null);
    const detail = payload?.detail;
    if (res.status === 409) throw new Error(detail ?? "Iscrizione già presente.");
    if (res.status === 400) throw new Error(detail ?? "Dati non validi.");
    if (res.status === 429) throw new Error("Troppe richieste. Riprova tra qualche minuto.");
    throw new Error(detail ?? "Errore durante l'iscrizione.");
  }
  return res.json();
}

export async function fetchMe(): Promise<MemberProfile> {
  return shareAuthRequest("member:me", async () => {
    const res = await fetch("/api/auth/me");
    if (res.status === 401) throw new AuthError("Not authenticated");
    if (!res.ok) throw new Error("Failed to fetch profile");
    const profile: MemberProfile = await res.json();
    observeAuthIdentity("member", profile.id, profile.organization?.id);
    return profile;
  });
}

export async function apiLogout(): Promise<void> {
  const response = await fetch("/api/auth/logout", { method: "POST" });
  if (!response.ok && response.status !== 401) throw new Error("Uscita non riuscita. Riprova.");
}

export type WhoAmIResponse = {
  authenticated: boolean;
  role?: "super_admin" | "org_admin" | "member";
  redirect_to?: string;
};

export async function fetchWhoAmI(): Promise<WhoAmIResponse> {
  return shareAuthRequest("whoami", async () => {
    try {
      const res = await fetch("/api/auth/whoami");
      if (!res.ok) return { authenticated: false };
      return res.json();
    } catch {
      return { authenticated: false };
    }
  });
}

export async function verifyMemberToken(token: string): Promise<"pending" | void> {
  // We use normal fetch which follows redirects.
  // Success: redirects to /app/dashboard
  // Failure: redirects to /app/login
  const res = await fetch(`/member/auth?token=${encodeURIComponent(token)}`);
  const redirect = new URL(res.url, window.location.origin);

  if (redirect.pathname === "/login" && redirect.searchParams.get("joined") === "pending") {
    return "pending";
  }
  if (redirect.pathname === "/dashboard" || redirect.pathname === "/app/dashboard") {
    return;
  }

  throw new Error("Link non valido o scaduto");
}
