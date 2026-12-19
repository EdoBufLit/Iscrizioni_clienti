// API domain module: public. Generated from the Phase 4 api.ts surface without semantic changes.
import { fetch } from "./http";

export type OrganizationListItem = {
  id: number;
  name: string;
  slug: string;
  city: string | null;
  province: string | null;
  description_short: string | null;
  logo_url: string | null;
};

// Kept for MemberProfile compatibility
export type Organization = {
  id: number;
  name: string;
  slug: string;
};

export async function fetchOrganizations(
  q?: string,
): Promise<OrganizationListItem[]> {
  const params = q ? `?q=${encodeURIComponent(q)}` : "";
  const res = await fetch(`/api/organizations${params}`);
  if (!res.ok) throw new Error("Failed to fetch organizations");
  return res.json();
}

export type PlatformStats = {
  organizations: number;
  members: number;
  cities: number;
};

export type PlatformCapabilities = {
  affiliazioneEnabled: boolean;
  stripeEnabled: boolean;
  stripeConnectDemoEnabled?: boolean;
  affiliationVideoEnabled?: boolean;
  videoWorkerEnabled?: boolean;
};

export async function fetchPlatformStats(): Promise<PlatformStats> {
  const res = await fetch("/api/stats/platform");
  if (!res.ok) throw new Error("Failed to fetch platform stats");
  return res.json();
}

export async function fetchPlatformCapabilities(signal?: AbortSignal): Promise<PlatformCapabilities> {
  const res = await fetch("/api/capabilities", { signal });
  if (!res.ok) throw new Error("Failed to fetch platform capabilities");
  return res.json();
}

export type OrganizationDetail = {
  id: number;
  name: string;
  slug: string;
  description: string | null;
  address_line1: string | null;
  address_line2: string | null;
  city: string | null;
  province: string | null;
  postal_code: string | null;
  country: string | null;
  email: string | null;
  phone: string | null;
  website: string | null;
  logo_url: string | null;
  is_active: boolean;
  statute_version?: string;
  statute_url?: string;
  has_statute: boolean;
  privacy_version?: string;
  require_membership_document: boolean;
  adults_only_banner_enabled?: boolean;
  cash_only_signup_payment?: boolean;
  membership_payment?: {
    enabled: boolean;
    required: boolean;
    label: string | null;
    amount: number | null;
    currency: string | null;
    button_label: string | null;
    custom_types_enabled?: boolean;
    temporary_amount?: number | null;
    temporary_duration_value?: number;
    temporary_duration_unit?: "hours" | "days";
  };
  membership_config?: {
    custom_types_enabled: boolean;
    available_types: Array<"annual" | "temporary">;
    annual_fee_amount: number | null;
    temporary_fee_amount: number | null;
    currency: string | null;
    temporary_duration_value: number;
    temporary_duration_unit: "hours" | "days";
    temporary_duration_label: string;
  };
};

export async function fetchOrganizationDetail(
  slug: string,
): Promise<OrganizationDetail> {
  const res = await fetch(`/api/organizations/${encodeURIComponent(slug)}`);
  if (res.status === 404) throw new Error("Organization not found");
  if (!res.ok) throw new Error("Failed to fetch organization");
  return res.json();
}

export type PublicOrganizationInfo = {
  slug: string;
  name: string;
  club_display_name: string;
  card_logo_url: string | null;
  wallet_enabled: boolean;
};

export type MunicipalitySearchItem = {
  name: string;
  province: string | null;
  region: string | null;
  code: string;
};

export async function fetchPublicOrganizationInfo(
  orgSlug: string,
): Promise<PublicOrganizationInfo> {
  const res = await fetch(`/api/public/orgs/${encodeURIComponent(orgSlug)}`);
  if (res.status === 404) throw new Error("Organization not found");
  if (!res.ok) throw new Error("Failed to fetch public organization info");
  return res.json();
}

export async function searchMunicipalities(
  query: string,
  limit = 8,
): Promise<MunicipalitySearchItem[]> {
  const trimmed = query.trim();
  if (trimmed.length < 2) {
    return [];
  }
  const params = new URLSearchParams({
    q: trimmed,
    limit: String(limit),
  });
  const res = await fetch(`/api/municipalities?${params.toString()}`);
  if (!res.ok) throw new Error("Failed to fetch municipalities");
  return res.json();
}

export type PienissimoIngestResponse = {
  status: string;
  member_id: number;
  card_number: number;
  card_verification_token: string;
  card_url: string;
  card_verification_url: string;
  card_download_url: string;
  verify_url?: string;
  download_pdf_url?: string;
  card_wallet_apple_url?: string | null;
  card_wallet_google_url?: string | null;
  wallet_enabled: boolean;
};

export async function ingestPienissimoMember(
  orgSlug: string,
  payload: {
    email: string;
    external_customer_id: string;
    first_name?: string;
    last_name?: string;
  },
): Promise<PienissimoIngestResponse> {
  const res = await fetch(`/api/ingest/pienissimo/${encodeURIComponent(orgSlug)}`, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify(payload),
  });

  if (res.status === 409) {
    const data = await res.json().catch(() => null);
    throw new Error(data?.message ?? data?.detail ?? "Socio già presente.");
  }
  if (res.status === 402 || res.status === 403) {
    throw new Error("Servizio tessera non attivo per questa associazione.");
  }
  if (res.status === 429) {
    throw new Error("Troppi tentativi. Riprova tra qualche minuto.");
  }
  if (res.status === 422) {
    throw new Error("Inserisci una email valida.");
  }
  if (res.status >= 500) {
    throw new Error("Errore temporaneo. Riprova.");
  }
  if (!res.ok) {
    const data = await res.json().catch(() => null);
    throw new Error(data?.detail ?? data?.message ?? "Richiesta non completata. Verifica i dati e riprova.");
  }

  return res.json();
}
