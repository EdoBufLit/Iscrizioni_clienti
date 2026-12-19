// API domain module: orgAdminOrganization. Generated from the Phase 4 api.ts surface without semantic changes.
import { AuthError, fetch, parseApiErrorDetail } from "./http";
import { invalidateSwrCache, withSwrCache } from "../swrCache";

export type OrgAdminWalletBrandingPreview = {
  source: "connessioni-2027" | "oro-diagonale-2027" | "dedicated-association" | "organization" | "legacy";
  apple: {
    background_color: string;
    foreground_color: string;
    label_color: string;
    title: string;
    club_logo_url: string | null;
    assonam_logo_url: string | null;
    poster?: boolean;
  };
  google: {
    background_color: string;
    title: string;
    logo_url: string | null;
    hero_image_url: string | null;
    club_logo_url: string | null;
    assonam_logo_url: string | null;
  };
};

export type OrgAdminOrganizationDetail = {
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
  max_capacity?: number | null;
  logo_url: string | null;
  statute_version: string | null;
  statute_updated_at: string | null;
  statute_url: string | null;
  has_statute: boolean;
  accounting_enabled: boolean;
  wallet_bg_color: string | null;
  wallet_logo_url: string | null;
  wallet_hero_image_url: string | null;
  wallet_title_override: string | null;
  wallet_is_test_prefix: boolean;
  communications_enabled: boolean;
  sender_email_local_part: string | null;
  email_from_name_override: string | null;
  reply_to_email: string | null;
  booking_whatsapp_reminder_enabled: boolean;
  booking_whatsapp_reminder_hours_before: number;
  booking_whatsapp_reminder_template: string | null;
  mail_from_domain: string | null;
  wallet_effective_bg_color?: string | null;
  wallet_effective_logo_url?: string | null;
  wallet_effective_hero_image_url?: string | null;
  wallet_effective_title_override?: string | null;
  wallet_branding_preview?: OrgAdminWalletBrandingPreview | null;
  apple_wallet_background_color?: string | null;
  apple_wallet_foreground_color?: string | null;
  apple_wallet_label_color?: string | null;
  apple_wallet_title?: string | null;
  card_logo_url?: string | null;
  system_email_sender?: {
    from_name: string | null;
    from_email: string;
    from_header: string;
    reply_to: string | null;
    selected_mode: "system";
    fallback_used: boolean;
  };
  association_email_sender?: {
    from_name: string | null;
    from_email: string;
    from_header: string;
    reply_to: string | null;
    selected_mode: "system" | "association";
    fallback_used: boolean;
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

export type OrgAdminMembershipSettings = {
  custom_membership_types_enabled: boolean;
  membership_fee_amount: number | null;
  temporary_membership_fee_amount: number | null;
  membership_fee_currency: string | null;
  temporary_membership_duration_value: number;
  temporary_membership_duration_unit: "hours" | "days";
  cash_only_signup_payment: boolean;
  online_payment_required: boolean;
  card_logo_url?: string | null;
  card_style_locked?: boolean;
  standard_card_design_variant?: string | null;
  card_style: OrgAdminCardStyle;
};

export type OrgAdminCardStyle = {
  primary_color: string;
  secondary_color: string;
  accent_color: string;
  text_color: string;
  muted_text_color: string;
  font_family: "classic" | "modern" | "serif";
  surface_pattern: "geometric" | "soft" | "none";
  logo_mode: "none" | "visible" | "watermark" | "both";
  logo_position: "top-left" | "top-right" | "bottom-left" | "bottom-right" | "center";
  logo_opacity: number;
  logo_blend: "normal" | "soft" | "multiply";
  remove_logo_background: boolean;
  back_title: string;
  back_body: string;
  back_show_member: boolean;
};

export type OrgAdminStripeDemoAccountStatus = {
  id: string | null;
  display_name: string | null;
  contact_email: string | null;
  country: string | null;
  dashboard: string | null;
  requirements_status: string | null;
  card_payments_status: string | null;
  ready_to_process_payments: boolean;
  onboarding_complete: boolean;
  raw: Record<string, unknown>;
};

export type OrgAdminStripeDemoState = {
  enabled: boolean;
  message?: string;
  publishable_key?: string;
  base_url?: string;
  connected_account_id: string | null;
  subscription_status: string | null;
  subscription_id: string | null;
  account: OrgAdminStripeDemoAccountStatus | null;
};

export type StripeDemoProduct = {
  id: string;
  name: string | null;
  description: string | null;
  active: boolean;
  default_price: {
    id: string | null;
    unit_amount: number | null;
    currency: string | null;
  };
};

export async function fetchOrgAdminOrganization(): Promise<OrgAdminOrganizationDetail> {
  return withSwrCache("org-admin:organization", 30_000, async () => {
    const res = await fetch("/api/org-admin/organization");
    if (res.status === 401) throw new AuthError("Not authenticated");
    if (!res.ok) throw new Error("Failed to fetch organization");
    return res.json();
  });
}

export async function fetchOrgAdminMembershipSettings(): Promise<OrgAdminMembershipSettings> {
  return withSwrCache("org-admin:membership-settings", 30_000, async () => {
      const res = await fetch("/api/org-admin/organization/membership-settings");
      if (res.status === 401) throw new AuthError("Not authenticated");
      if (!res.ok) throw new Error("Failed to fetch membership settings");
      return res.json();
  });
}

export async function patchOrgAdminMembershipSettings(data: {
  membership_fee_amount?: number | null;
  temporary_membership_fee_amount?: number | null;
  membership_fee_currency?: string | null;
  temporary_membership_duration_value?: number | null;
  temporary_membership_duration_unit?: "hours" | "days" | null;
  cash_only_signup_payment?: boolean;
  card_style?: OrgAdminCardStyle;
}): Promise<{ ok: boolean; settings: OrgAdminMembershipSettings }> {
  invalidateSwrCache("org-admin:membership-settings");
  const res = await fetch("/api/org-admin/organization/membership-settings", {
    method: "PATCH",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify(data),
  });
  if (res.status === 401) throw new AuthError("Not authenticated");
  if (!res.ok) throw new Error(await parseApiErrorDetail(res, "Errore salvataggio impostazioni tessera"));
  return res.json();
}

export async function patchOrgAdminOrganization(data: {
  name?: string;
  description?: string;
  city?: string;
  province?: string;
  email?: string;
  phone?: string;
  website?: string;
  max_capacity?: number | null;
  address_line1?: string;
  address_line2?: string;
  postal_code?: string;
  country?: string;
  wallet_bg_color?: string | null;
  wallet_title_override?: string | null;
  wallet_is_test_prefix?: boolean;
  clear_wallet_logo?: boolean;
  clear_wallet_hero_image?: boolean;
  apple_wallet_background_color?: string | null;
  apple_wallet_foreground_color?: string | null;
  apple_wallet_label_color?: string | null;
  apple_wallet_title?: string | null;
}): Promise<{ ok: boolean; organization?: OrgAdminOrganizationDetail }> {
  const res = await fetch("/api/org-admin/organization", {
    method: "PATCH",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify(data),
  });
  if (res.status === 401) throw new AuthError("Not authenticated");
  if (!res.ok) throw new Error(await parseApiErrorDetail(res, "Errore aggiornamento associazione"));
  return res.json();
}

export async function fetchOrgAdminStripeDemoState(): Promise<OrgAdminStripeDemoState> {
  const res = await fetch("/api/org-admin/stripe-demo");
  if (res.status === 401) throw new AuthError("Not authenticated");
  if (res.status === 404) {
    return {
      enabled: false,
      message: "Stripe Connect demo non attivo in questo ambiente.",
      connected_account_id: null,
      subscription_status: null,
      subscription_id: null,
      account: null,
    };
  }
  if (!res.ok) throw new Error(await parseApiErrorDetail(res, "Errore caricamento Stripe demo"));
  return res.json();
}

export async function createOrgAdminStripeConnectedAccount(): Promise<{
  created: boolean;
  connected_account_id: string;
  account: OrgAdminStripeDemoAccountStatus;
}> {
  const res = await fetch("/api/stripe/connect/account", { method: "POST" });
  if (res.status === 401) throw new AuthError("Not authenticated");
  if (!res.ok) throw new Error(await parseApiErrorDetail(res, "Errore creazione account Stripe demo"));
  return res.json();
}

export async function fetchOrgAdminStripeConnectedAccountStatus(): Promise<{
  connected_account_id: string | null;
  account: OrgAdminStripeDemoAccountStatus | null;
}> {
  const res = await fetch("/api/stripe/connect/account/status");
  if (res.status === 401) throw new AuthError("Not authenticated");
  if (!res.ok) throw new Error(await parseApiErrorDetail(res, "Errore caricamento stato account Stripe demo"));
  return res.json();
}

export async function createOrgAdminStripeOnboardingLink(): Promise<{
  url: string;
  expires_at?: string | null;
  connected_account_id: string;
}> {
  const res = await fetch("/api/stripe/connect/account/onboarding-link", {
    method: "POST",
  });
  if (res.status === 401) throw new AuthError("Not authenticated");
  if (!res.ok) throw new Error(await parseApiErrorDetail(res, "Errore creazione link onboarding Stripe demo"));
  return res.json();
}

export async function fetchOrgAdminStripeDemoProducts(): Promise<{ items: StripeDemoProduct[] }> {
  const res = await fetch("/api/stripe/connect/demo-products");
  if (res.status === 401) throw new AuthError("Not authenticated");
  if (!res.ok) throw new Error(await parseApiErrorDetail(res, "Errore caricamento prodotti demo Stripe"));
  return res.json();
}

export async function createOrgAdminStripeDemoProduct(data: {
  name: string;
  description?: string | null;
  priceInCents: number;
  currency: string;
}): Promise<{ product: StripeDemoProduct }> {
  const res = await fetch("/api/stripe/connect/demo-products", {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify(data),
  });
  if (res.status === 401) throw new AuthError("Not authenticated");
  if (!res.ok) throw new Error(await parseApiErrorDetail(res, "Errore creazione prodotto demo Stripe"));
  return res.json();
}

export async function createOrgAdminStripePlatformSubscriptionCheckout(): Promise<{
  url: string;
  id: string;
}> {
  const res = await fetch("/api/stripe/platform-subscription/checkout", {
    method: "POST",
  });
  if (res.status === 401) throw new AuthError("Not authenticated");
  if (!res.ok) throw new Error(await parseApiErrorDetail(res, "Errore creazione checkout subscription demo"));
  return res.json();
}

export async function createOrgAdminStripePlatformPortal(): Promise<{
  url: string;
  id: string;
}> {
  const res = await fetch("/api/stripe/platform-subscription/portal", {
    method: "POST",
  });
  if (res.status === 401) throw new AuthError("Not authenticated");
  if (!res.ok) throw new Error(await parseApiErrorDetail(res, "Errore apertura portale subscription demo"));
  return res.json();
}

export async function fetchStripeDemoStorefrontProducts(accountId: string): Promise<{ items: StripeDemoProduct[] }> {
  const res = await fetch(`/api/stripe/connect-demo/storefront/${encodeURIComponent(accountId)}/products`);
  if (!res.ok) throw new Error(await parseApiErrorDetail(res, "Errore caricamento storefront demo Stripe"));
  return res.json();
}

export async function createStripeDemoStorefrontCheckout(
  accountId: string,
  data: { productId: string; quantity: number },
): Promise<{ url: string; id: string }> {
  const res = await fetch(`/api/stripe/connect-demo/storefront/${encodeURIComponent(accountId)}/checkout`, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify(data),
  });
  if (!res.ok) throw new Error(await parseApiErrorDetail(res, "Errore creazione checkout storefront demo"));
  return res.json();
}

export async function uploadOrgAdminCardAssets(
  input: { logo: File; removeBackground?: boolean },
): Promise<{ ok: boolean; card_logo_url: string | null; settings: OrgAdminMembershipSettings }> {
  const body = new FormData();
  body.append("logo", input.logo);
  body.append("remove_background", input.removeBackground ? "true" : "false");
  const res = await fetch("/api/org-admin/organization/card-assets", {
    method: "POST",
    body,
  });
  if (res.status === 401) throw new AuthError("Not authenticated");
  if (res.status === 413) throw new Error(await parseApiErrorDetail(res, "File troppo grande (max 2 MB)."));
  if (!res.ok) throw new Error(await parseApiErrorDetail(res, "Errore caricamento logo tessera"));
  return res.json();
}

export async function uploadOrgAdminWalletAssets(
  input: { logo?: File | null; heroImage?: File | null },
): Promise<{
  ok: boolean;
  wallet_logo_url: string | null;
  wallet_hero_image_url: string | null;
  wallet_effective_logo_url?: string | null;
  wallet_effective_hero_image_url?: string | null;
}> {
  const body = new FormData();
  if (input.logo) body.append("logo", input.logo);
  if (input.heroImage) body.append("hero_image", input.heroImage);
  const res = await fetch("/api/org-admin/organization/wallet-assets", {
    method: "POST",
    body,
  });
  if (res.status === 401) throw new AuthError("Not authenticated");
  if (res.status === 413) {
    throw new Error(await parseApiErrorDetail(res, "File troppo grande (max 2 MB per asset)."));
  }
  if (res.status === 415 || res.status === 422 || res.status === 400) {
    throw new Error(await parseApiErrorDetail(res, "Asset non valido."));
  }
  if (res.status >= 500) {
    throw new Error("Errore server, riprova.");
  }
  if (!res.ok) throw new Error(await parseApiErrorDetail(res, "Errore nel caricamento asset Wallet"));
  return res.json();
}

export async function uploadOrgAdminStatute(
  file: File,
): Promise<{ statute_version: string; updated_at: string; has_statute: boolean }> {
  const body = new FormData();
  body.append("file", file);
  const res = await fetch("/api/org-admin/organization/statute", {
    method: "POST",
    body,
  });
  if (res.status === 401) throw new AuthError("Not authenticated");
  if (res.status === 413) {
    throw new Error(await parseApiErrorDetail(res, "File troppo grande (max 10 MB)."));
  }
  if (res.status === 415) {
    throw new Error(await parseApiErrorDetail(res, "Formato non valido: carica un PDF."));
  }
  if (res.status === 422) {
    throw new Error(await parseApiErrorDetail(res, "File non valido."));
  }
  if (res.status >= 500) {
    throw new Error("Errore server, riprova.");
  }
  if (!res.ok) throw new Error(await parseApiErrorDetail(res, "Errore nel caricamento dello statuto"));
  return res.json();
}
