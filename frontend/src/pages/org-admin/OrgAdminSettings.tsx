import { ChangeEvent, DragEvent, FormEvent, useEffect, useMemo, useRef, useState } from "react";
import { Link, useNavigate, useSearchParams } from "react-router-dom";
import {
  fetchOrgAdminOrganization,
  patchOrgAdminOrganization,
  putOrgAdminCommunicationSettings,
  uploadOrgAdminStatute,
  uploadOrgAdminWalletAssets,
  AuthError,
  type OrgAdminOrganizationDetail,
  type OrgAdminWalletBrandingPreview,
} from "../../lib/api";
import Skeleton from "../../components/ui/Skeleton";
import EnrollmentQrPanel from "../../components/EnrollmentQrPanel";
import { useToast } from "../../components/ui/ToastProvider";
import { useUnsavedChangesGuard } from "../../components/ui/UnsavedChangesProvider";

type SettingsTabKey = "profilo" | "capienza" | "documenti" | "email" | "wallet" | "apple-wallet" | "qr";

const SETTINGS_TABS: Array<{ key: SettingsTabKey; label: string }> = [
  { key: "profilo", label: "Profilo" },
  { key: "capienza", label: "Capienza" },
  { key: "qr", label: "QR iscrizione" },
  { key: "documenti", label: "Documenti" },
  { key: "email", label: "Email" },
  { key: "wallet", label: "Google Wallet" },
  { key: "apple-wallet", label: "Apple Wallet" },
];

const inputClass =
  "theme-input mt-1.5 w-full rounded-lg px-3.5 py-2.5 text-sm outline-none transition focus:border-[var(--oa-brand)] focus:ring-2 focus:ring-[var(--oa-brand)]/20";
const labelClass = "block text-xs font-semibold uppercase tracking-[0.08em] text-[var(--oa-muted)]";
const COMMUNICATIONS_LOCKED_MESSAGE =
  "Modulo Comunicazioni non attivo. Contatta ASSONAM per abilitarlo.";
const MAX_VENUE_CAPACITY = 2_147_483_647;
const WALLET_COLOR_HEX = /^#[0-9A-Fa-f]{6}$/;
const DEFAULT_WALLET_BACKGROUND = "#0B3C75";
const APPLE_COLOR_FIELDS = [
  { key: "apple_wallet_background_color", label: "Colore sfondo" },
  { key: "apple_wallet_foreground_color", label: "Colore testo" },
  { key: "apple_wallet_label_color", label: "Colore etichette" },
] as const;

type EmailPreview = {
  requestedMode: "association";
  selectedMode: "system" | "association";
  fromName: string | null;
  fromEmail: string;
  fromHeader: string;
  replyTo: string | null;
  fallbackUsed: boolean;
};

function normalizeText(value: string | null | undefined): string | null {
  const cleaned = (value || "").trim();
  return cleaned || null;
}

function sanitizeEmailLocalPartPreview(value: string | null | undefined): string {
  const normalized = (value || "").normalize("NFD").replace(/[\u0300-\u036f]/g, "");
  const lowered = normalized.toLowerCase().trim();
  const spaced = lowered.replace(/\s+/g, "-");
  const stripped = spaced.replace(/[^a-z0-9-]+/g, "-");
  const collapsed = stripped.replace(/-{2,}/g, "-").replace(/^-+|-+$/g, "");
  return collapsed.slice(0, 48).replace(/^-+|-+$/g, "");
}

function formatFileSize(bytes: number): string {
  if (bytes < 1024) return `${bytes} B`;
  const kb = bytes / 1024;
  if (kb < 1024) return `${kb.toFixed(1)} KB`;
  return `${(kb / 1024).toFixed(2)} MB`;
}

function buildAssociationEmailPreview(input: {
  associationId: number | null | undefined;
  associationName: string | null | undefined;
  communicationsEnabled: boolean;
  senderEmailLocalPart: string | null | undefined;
  emailFromNameOverride: string | null | undefined;
  replyToEmail: string | null | undefined;
  mailFromDomain: string | null | undefined;
  systemSender?: OrgAdminOrganizationDetail["system_email_sender"];
}): EmailPreview {
  const systemSender = input.systemSender;
  const systemEmail = systemSender?.from_email || "noreply@assonam.it";
  const systemHeader = systemSender?.from_header || systemEmail;
  const systemName = systemSender?.from_name || null;
  const systemReplyTo = systemSender?.reply_to || null;
  const associationName =
    normalizeText(input.emailFromNameOverride)
    || normalizeText(input.associationName)
    || "ASSONAM";
  const domain = normalizeText(input.mailFromDomain)?.toLowerCase() || null;
  const configuredLocalPart = sanitizeEmailLocalPartPreview(input.senderEmailLocalPart);
  const generatedLocalPart = sanitizeEmailLocalPartPreview(input.associationName);
  const fallbackLocalPart = sanitizeEmailLocalPartPreview(`org-${input.associationId ?? "x"}`);
  const localPart = configuredLocalPart || generatedLocalPart || fallbackLocalPart;
  const associationAvailable = Boolean(input.communicationsEnabled && domain && localPart);

  if (!associationAvailable) {
    return {
      requestedMode: "association",
      selectedMode: "system",
      fromName: systemName,
      fromEmail: systemEmail,
      fromHeader: systemHeader,
      replyTo: systemReplyTo,
      fallbackUsed: true,
    };
  }

  const fromEmail = `${localPart}@${domain}`;
  return {
    requestedMode: "association",
    selectedMode: "association",
    fromName: associationName,
    fromEmail,
    fromHeader: `${associationName} <${fromEmail}>`,
    replyTo: normalizeText(input.replyToEmail),
    fallbackUsed: false,
  };
}

function organizationFormSnapshot(org: OrgAdminOrganizationDetail | null) {
  return {
    name: org?.name || "",
    description: org?.description || "",
    city: org?.city || "",
    province: org?.province || "",
    email: org?.email || "",
    phone: org?.phone || "",
    website: org?.website || "",
  };
}

function organizationEmailSettingsSnapshot(org: OrgAdminOrganizationDetail | null) {
  return {
    sender_email_local_part: org?.sender_email_local_part || "",
    email_from_name_override: org?.email_from_name_override || "",
    reply_to_email: org?.reply_to_email || "",
  };
}

function organizationWalletSnapshot(org: OrgAdminOrganizationDetail | null) {
  return {
    wallet_bg_color: org?.wallet_bg_color || "",
    wallet_title_override: org?.wallet_title_override || "",
    wallet_is_test_prefix: Boolean(org?.wallet_is_test_prefix),
  };
}

function appleWalletSnapshot(org: Pick<OrgAdminOrganizationDetail,
  typeof APPLE_COLOR_FIELDS[number]["key"] | "apple_wallet_title"> | null) {
  return {
    apple_wallet_background_color: org?.apple_wallet_background_color || "",
    apple_wallet_foreground_color: org?.apple_wallet_foreground_color || "",
    apple_wallet_label_color: org?.apple_wallet_label_color || "",
    apple_wallet_title: org?.apple_wallet_title || "",
  };
}

function walletColor(value?: string | null) {
  const color = normalizeText(value);
  return color && WALLET_COLOR_HEX.test(color) ? color : null;
}

function colorLuminance(color: string) {
  const [red, green, blue] = [1, 3, 5].map((start) => {
    const channel = parseInt(color.slice(start, start + 2), 16) / 255;
    return channel <= 0.04045 ? channel / 12.92 : ((channel + 0.055) / 1.055) ** 2.4;
  });
  return 0.2126 * red + 0.7152 * green + 0.0722 * blue;
}

function previewTextColor(background: string, inherited?: string | null) {
  const luminance = colorLuminance(background);
  const validInherited = walletColor(inherited);
  if (validInherited) {
    const inheritedLuminance = colorLuminance(validInherited);
    const contrast = (Math.max(luminance, inheritedLuminance) + 0.05)
      / (Math.min(luminance, inheritedLuminance) + 0.05);
    if (contrast >= 4.5) return validInherited;
  }
  return luminance > 0.179 ? "#000000" : "#FFFFFF";
}

function WalletDesignSource({ source }: { source?: OrgAdminWalletBrandingPreview["source"] }) {
  return (
    <p className="text-sm leading-relaxed text-[var(--oa-muted)]">
      {source === "connessioni-2027" ? "Le tessere standard usano Connessioni 2027."
        : source === "oro-diagonale-2027" ? "Le nuove tessere partono dal design Oro diagonale 2027."
        : source === "organization" ? "Le nuove tessere riprendono il design dell’associazione."
          : "Le nuove tessere usano il design associativo di base."}
      {" "}Il design e il logo dell’associazione si gestiscono nella scheda Design di{" "}
      <Link to="/org-admin/tessere" className="font-semibold text-[var(--oa-brand-strong)] underline">Tessere</Link>.
    </p>
  );
}

function Spinner() {
  return (
    <svg
      className="h-4 w-4 animate-spin"
      viewBox="0 0 24 24"
      fill="none"
      aria-hidden="true"
    >
      <circle className="opacity-25" cx="12" cy="12" r="10" stroke="currentColor" strokeWidth="3" />
      <path
        className="opacity-90"
        fill="currentColor"
        d="M4 12a8 8 0 0 1 8-8V1C5.925 1 1 5.925 1 12h3Z"
      />
    </svg>
  );
}

const OrgAdminSettings = () => {
  const navigate = useNavigate();
  const [searchParams, setSearchParams] = useSearchParams();
  const { showToast } = useToast();

  const activeTab = SETTINGS_TABS.find((tab) => tab.key === searchParams.get("tab"))?.key ?? "profilo";
  const setActiveTab = (nextTab: SettingsTabKey) => {
    const next = new URLSearchParams(searchParams);
    if (nextTab === "profilo") {
      next.delete("tab");
    } else {
      next.set("tab", nextTab);
    }
    setSearchParams(next, { replace: true });
  };

  const [org, setOrg] = useState<OrgAdminOrganizationDetail | null>(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState("");

  // Tab 1: Profile state
  const [form, setForm] = useState({
    name: "",
    description: "",
    city: "",
    province: "",
    email: "",
    phone: "",
    website: "",
  });
  const [saving, setSaving] = useState(false);
  const [saveMsg, setSaveMsg] = useState("");
  const [saveError, setSaveError] = useState("");

  const [capacity, setCapacity] = useState("");
  const [capacitySaving, setCapacitySaving] = useState(false);
  const [capacitySaved, setCapacitySaved] = useState(false);
  const [capacityError, setCapacityError] = useState("");

  // Tab 2: Statute upload state
  const [statuteFile, setStatuteFile] = useState<File | null>(null);
  const [statuteDragActive, setStatuteDragActive] = useState(false);
  const [uploading, setUploading] = useState(false);
  const [uploadMsg, setUploadMsg] = useState("");
  const [uploadError, setUploadError] = useState("");
  const statuteInputRef = useRef<HTMLInputElement | null>(null);

  // Tab 3: Email state
  const [emailSettingsForm, setEmailSettingsForm] = useState({
    sender_email_local_part: "",
    email_from_name_override: "",
    reply_to_email: "",
  });
  const [emailSettingsSaving, setEmailSettingsSaving] = useState(false);
  const [emailSettingsError, setEmailSettingsError] = useState("");
  const [emailSettingsSaved, setEmailSettingsSaved] = useState(false);

  // Tab 4: Google Wallet state
  const [walletForm, setWalletForm] = useState(() => organizationWalletSnapshot(null));
  const [walletSaving, setWalletSaving] = useState(false);
  const [walletSaveMsg, setWalletSaveMsg] = useState("");
  const [walletSaveError, setWalletSaveError] = useState("");
  const [walletLogoFile, setWalletLogoFile] = useState<File | null>(null);
  const [walletHeroFile, setWalletHeroFile] = useState<File | null>(null);
  const [clearWalletLogo, setClearWalletLogo] = useState(false);
  const [clearWalletHero, setClearWalletHero] = useState(false);
  const [walletLogoObjectUrl, setWalletLogoObjectUrl] = useState<string | null>(null);
  const [walletHeroObjectUrl, setWalletHeroObjectUrl] = useState<string | null>(null);
  const walletLogoInputRef = useRef<HTMLInputElement | null>(null);
  const walletHeroInputRef = useRef<HTMLInputElement | null>(null);
  const [appleWalletForm, setAppleWalletForm] = useState(() => appleWalletSnapshot(null));
  const [appleWalletSaving, setAppleWalletSaving] = useState(false);
  const [appleWalletFeedback, setAppleWalletFeedback] = useState<{ error: boolean; message: string } | null>(null);

  useEffect(() => {
    if (!walletLogoFile) {
      setWalletLogoObjectUrl(null);
      return;
    }
    const url = URL.createObjectURL(walletLogoFile);
    setWalletLogoObjectUrl(url);
    return () => URL.revokeObjectURL(url);
  }, [walletLogoFile]);

  useEffect(() => {
    if (!walletHeroFile) {
      setWalletHeroObjectUrl(null);
      return;
    }
    const url = URL.createObjectURL(walletHeroFile);
    setWalletHeroObjectUrl(url);
    return () => URL.revokeObjectURL(url);
  }, [walletHeroFile]);

  useEffect(() => {
    fetchOrgAdminOrganization()
      .then((data) => {
        setOrg(data);
        setForm(organizationFormSnapshot(data));
        setCapacity(String(data.max_capacity ?? ""));
        setWalletForm(organizationWalletSnapshot(data));
        setAppleWalletForm(appleWalletSnapshot(data));
        setEmailSettingsForm(organizationEmailSettingsSnapshot(data));
      })
      .catch((err) => {
        if (err instanceof AuthError) {
          navigate("/org-admin/login", { replace: true });
        } else {
          setError("Impossibile caricare i dati dell'associazione.");
        }
      })
      .finally(() => setLoading(false));
  }, [navigate]);

  const handleChange =
    (field: keyof typeof form) => (e: ChangeEvent<HTMLInputElement | HTMLTextAreaElement>) => {
      setSaveMsg("");
      setSaveError("");
      setForm((prev) => ({ ...prev, [field]: e.target.value }));
    };

  const handleEmailSettingsChange =
    (field: keyof typeof emailSettingsForm) =>
    (e: ChangeEvent<HTMLInputElement>) => {
      setEmailSettingsSaved(false);
      setEmailSettingsError("");
      setEmailSettingsForm((prev) => ({
        ...prev,
        [field]: e.target.value,
      }));
    };

  const handleSave = async (e: FormEvent) => {
    e.preventDefault();
    if (saving) return;
    setSaving(true);
    setSaveMsg("");
    setSaveError("");
    try {
      const result = await patchOrgAdminOrganization(form);
      if (result.organization) {
        setOrg(result.organization);
        setForm(organizationFormSnapshot(result.organization));
      }
      setSaveMsg("Dati aggiornati correttamente.");
    } catch (err) {
      if (err instanceof AuthError) {
        navigate("/org-admin/login", { replace: true });
      } else {
        setSaveError("Errore nel salvataggio.");
      }
    } finally {
      setSaving(false);
    }
  };

  const handleCapacitySave = async (event: FormEvent) => {
    event.preventDefault();
    if (capacitySaving) return;
    setCapacitySaved(false);
    setCapacityError("");
    const value = capacity === "" ? null : Number(capacity);
    if (value !== null && (!Number.isInteger(value) || value < 1 || value > MAX_VENUE_CAPACITY)) {
      setCapacityError("Inserisci un numero intero positivo.");
      return;
    }
    setCapacitySaving(true);
    try {
      await patchOrgAdminOrganization({ max_capacity: value });
      setOrg((current) => current ? { ...current, max_capacity: value } : current);
      setCapacity(String(value ?? ""));
      setCapacitySaved(true);
    } catch (err) {
      if (err instanceof AuthError) {
        navigate("/org-admin/login", { replace: true });
      } else {
        setCapacityError("Impossibile salvare la capienza.");
      }
    } finally {
      setCapacitySaving(false);
    }
  };

  const selectStatuteFile = (file: File | null) => {
    setUploadMsg("");
    setUploadError("");
    setStatuteFile(file);
  };

  const handleStatuteDrop = (event: DragEvent<HTMLDivElement>) => {
    event.preventDefault();
    setStatuteDragActive(false);
    const dropped = event.dataTransfer.files?.[0] ?? null;
    if (dropped) {
      selectStatuteFile(dropped);
    }
  };

  const handleStatuteUpload = async () => {
    if (!statuteFile || uploading) return;

    const hasPdfExtension = statuteFile.name.toLowerCase().endsWith(".pdf");
    const hasPdfMime = !statuteFile.type || statuteFile.type === "application/pdf";
    if (!hasPdfExtension || !hasPdfMime) {
      setUploadMsg("");
      setUploadError("Formato non valido: carica un PDF.");
      return;
    }
    if (statuteFile.size > 10 * 1024 * 1024) {
      setUploadMsg("");
      setUploadError("File troppo grande (max 10 MB).");
      return;
    }

    setUploading(true);
    setUploadMsg("");
    setUploadError("");
    try {
      const result = await uploadOrgAdminStatute(statuteFile);
      setOrg((prev) =>
        prev
          ? {
              ...prev,
              statute_version: result.statute_version,
              statute_updated_at: result.updated_at,
              statute_url: `/api/organizations/${prev.slug}/statute`,
              has_statute: true,
            }
          : prev,
      );
      setUploadMsg(`Statuto aggiornato (${result.statute_version}).`);
      setStatuteFile(null);
      if (statuteInputRef.current) statuteInputRef.current.value = "";
    } catch (err) {
      if (err instanceof AuthError) {
        navigate("/org-admin/login", { replace: true });
      } else {
        setUploadError(err instanceof Error ? err.message : "Errore nel caricamento del file.");
      }
    } finally {
      setUploading(false);
    }
  };

  const handleAssociationEmailSave = async (event?: FormEvent) => {
    event?.preventDefault();
    if (emailSettingsSaving) return;
    setEmailSettingsSaving(true);
    setEmailSettingsError("");
    setEmailSettingsSaved(false);
    try {
      if (!org?.communications_enabled) {
        throw new Error(COMMUNICATIONS_LOCKED_MESSAGE);
      }
      const result = await putOrgAdminCommunicationSettings({
        sender_email_local_part: normalizeText(emailSettingsForm.sender_email_local_part),
        email_from_name_override: normalizeText(emailSettingsForm.email_from_name_override),
        reply_to_email: normalizeText(emailSettingsForm.reply_to_email),
      });
      if (org) {
        setOrg({
          ...org,
          sender_email_local_part: result.settings.sender_email_local_part,
          email_from_name_override: result.settings.email_from_name_override,
          reply_to_email: result.settings.reply_to_email,
          mail_from_domain: result.settings.mail_from_domain,
          system_email_sender: result.settings.system_email_sender,
          association_email_sender: result.settings.association_email_sender,
        });
        setEmailSettingsForm({
          sender_email_local_part: result.settings.sender_email_local_part || "",
          email_from_name_override: result.settings.email_from_name_override || "",
          reply_to_email: result.settings.reply_to_email || "",
        });
      }
      setEmailSettingsSaved(true);
      window.setTimeout(() => setEmailSettingsSaved(false), 2200);
      showToast({
        tone: "success",
        title: "Email associazione",
        message: "Impostazioni salvate.",
      });
    } catch (err) {
      const message = err instanceof Error ? err.message : "Errore nel salvataggio impostazioni email.";
      setEmailSettingsError(message);
      showToast({
        tone: "error",
        title: "Email associazione",
        message,
      });
    } finally {
      setEmailSettingsSaving(false);
    }
  };

  const validateWalletImage = (
    file: File | null,
    options: { label: string; maxBytes: number; allowedExt: string[]; allowedMime: string[] },
  ): string | null => {
    if (!file) return null;
    const ext = `.${(file.name.split(".").pop() || "").toLowerCase()}`;
    const hasValidExt = options.allowedExt.includes(ext);
    const hasValidMime = !file.type || options.allowedMime.includes(file.type);
    if (!hasValidExt || !hasValidMime) return `Formato non valido per ${options.label}.`;
    if (file.size > options.maxBytes) return `${options.label} troppo grande (max 2 MB).`;
    return null;
  };

  const handleWalletUnifiedSave = async (event?: FormEvent) => {
    event?.preventDefault();
    if (walletSaving) return;

    const logoError = validateWalletImage(walletLogoFile, {
      label: "logo",
      maxBytes: 2 * 1024 * 1024,
      allowedExt: [".png", ".jpg", ".jpeg", ".svg"],
      allowedMime: ["image/png", "image/jpeg", "image/svg+xml"],
    });
    const heroError = validateWalletImage(walletHeroFile, {
      label: "hero image",
      maxBytes: 2 * 1024 * 1024,
      allowedExt: [".png", ".jpg", ".jpeg"],
      allowedMime: ["image/png", "image/jpeg"],
    });
    const invalidColor = normalizeText(walletForm.wallet_bg_color) && !walletColor(walletForm.wallet_bg_color);
    const validationError = invalidColor ? "Inserisci il colore nel formato #RRGGBB." : logoError || heroError;
    if (validationError) {
      setWalletSaveMsg("");
      setWalletSaveError(validationError);
      return;
    }

    setWalletSaving(true);
    setWalletSaveMsg("");
    setWalletSaveError("");

    try {
      const payload = {
        wallet_bg_color: walletColor(walletForm.wallet_bg_color),
        wallet_title_override: normalizeText(walletForm.wallet_title_override),
        wallet_is_test_prefix: walletForm.wallet_is_test_prefix,
        ...(clearWalletLogo ? { clear_wallet_logo: true } : {}),
        ...(clearWalletHero ? { clear_wallet_hero_image: true } : {}),
      };
      const brandingResult = await patchOrgAdminOrganization(payload);
      const nextOrg = brandingResult.organization ?? (org && {
        ...org,
        wallet_bg_color: payload.wallet_bg_color,
        wallet_title_override: payload.wallet_title_override,
        wallet_is_test_prefix: payload.wallet_is_test_prefix,
        wallet_logo_url: clearWalletLogo ? null : org.wallet_logo_url,
        wallet_hero_image_url: clearWalletHero ? null : org.wallet_hero_image_url,
        wallet_effective_logo_url: clearWalletLogo ? org.wallet_branding_preview?.google.logo_url : org.wallet_effective_logo_url,
        wallet_effective_hero_image_url: clearWalletHero ? org.wallet_branding_preview?.google.hero_image_url : org.wallet_effective_hero_image_url,
      });
      if (nextOrg) {
        setOrg(nextOrg);
        setWalletForm(organizationWalletSnapshot(nextOrg));
      }
      setClearWalletLogo(false);
      setClearWalletHero(false);

      if (walletLogoFile || walletHeroFile) {
        const assetsResult = await uploadOrgAdminWalletAssets({
          logo: walletLogoFile,
          heroImage: walletHeroFile,
        });
        setOrg((current) => current && ({
          ...current,
          wallet_logo_url: assetsResult.wallet_logo_url ?? current.wallet_logo_url,
          wallet_hero_image_url: assetsResult.wallet_hero_image_url ?? current.wallet_hero_image_url,
          wallet_effective_logo_url: assetsResult.wallet_effective_logo_url ?? current.wallet_effective_logo_url,
          wallet_effective_hero_image_url: assetsResult.wallet_effective_hero_image_url ?? current.wallet_effective_hero_image_url,
        }));
        setWalletLogoFile(null);
        setWalletHeroFile(null);
        if (walletLogoInputRef.current) walletLogoInputRef.current.value = "";
        if (walletHeroInputRef.current) walletHeroInputRef.current.value = "";
      }

      setWalletSaveMsg("Modifiche Google Wallet salvate correttamente.");
    } catch (err) {
      if (err instanceof AuthError) {
        navigate("/org-admin/login", { replace: true });
      } else {
        setWalletSaveError(
          err instanceof Error ? err.message : "Errore nel salvataggio Google Wallet.",
        );
      }
    } finally {
      setWalletSaving(false);
    }
  };

  const emailPreview = buildAssociationEmailPreview({
    associationId: org?.id,
    associationName: normalizeText(form.name) || org?.name,
    communicationsEnabled: Boolean(org?.communications_enabled),
    senderEmailLocalPart: emailSettingsForm.sender_email_local_part,
    emailFromNameOverride: emailSettingsForm.email_from_name_override,
    replyToEmail: emailSettingsForm.reply_to_email,
    mailFromDomain: org?.mail_from_domain,
    systemSender: org?.system_email_sender,
  });
  const communicationsLocked = !Boolean(org?.communications_enabled);
  const computedLocalPart =
    sanitizeEmailLocalPartPreview(emailSettingsForm.sender_email_local_part)
    || sanitizeEmailLocalPartPreview(normalizeText(form.name) || org?.name)
    || `org-${org?.id ?? "x"}`;
  const walletBrandingPreview = org?.wallet_branding_preview;
  const googleDefaults = walletBrandingPreview?.google;
  const googleDefaultBackground = walletColor(googleDefaults?.background_color)
    ?? walletColor(!org?.wallet_bg_color ? org?.wallet_effective_bg_color : null)
    ?? DEFAULT_WALLET_BACKGROUND;
  const googleBackground = walletColor(walletForm.wallet_bg_color) ?? googleDefaultBackground;
  const googleForeground = previewTextColor(googleBackground);
  const googleDefaultTitle = googleDefaults?.title
    || (!org?.wallet_title_override && org?.wallet_effective_title_override)
    || org?.name || "ASSO.N.A.M.";
  const googleFallbackLogo = googleDefaults?.club_logo_url
    || org?.card_logo_url || googleDefaults?.assonam_logo_url || "/logo-transparent.png";
  const googleDefaultLogo = googleDefaults
    ? googleDefaults.logo_url
    : (!org?.wallet_logo_url && org?.wallet_effective_logo_url) || googleFallbackLogo;
  const googleDefaultHero = googleDefaults
    ? googleDefaults.hero_image_url
    : (!org?.wallet_hero_image_url ? org?.wallet_effective_hero_image_url : null);
  const googleSavedLogo = org?.wallet_logo_url && (org.wallet_effective_logo_url || org.wallet_logo_url);
  const googleSavedHero = org?.wallet_hero_image_url && (org.wallet_effective_hero_image_url || org.wallet_hero_image_url);
  const googleHeroOverride = walletHeroObjectUrl || (!clearWalletHero && googleSavedHero);
  const walletPreviewLogo = walletLogoObjectUrl || (!clearWalletLogo && googleSavedLogo) || googleDefaultLogo
    || (googleHeroOverride && ((!org?.wallet_logo_url && org?.wallet_effective_logo_url) || googleFallbackLogo));
  const walletPreviewHero = googleHeroOverride || googleDefaultHero;
  const walletPreviewTitle = normalizeText(walletForm.wallet_title_override) || googleDefaultTitle;
  const walletPreviewSubtitle = walletPreviewTitle.toLowerCase() === googleDefaultTitle.toLowerCase()
    ? "Tessera socio" : googleDefaultTitle;

  const appleDefaults = walletBrandingPreview?.apple;
  const appleDefaultBackground = walletColor(appleDefaults?.background_color) ?? DEFAULT_WALLET_BACKGROUND;
  const appleBackground = walletColor(appleWalletForm.apple_wallet_background_color) ?? appleDefaultBackground;
  const appleDefaultForeground = previewTextColor(appleBackground, appleDefaults?.foreground_color);
  const appleDefaultLabel = previewTextColor(appleBackground, appleDefaults?.label_color);
  const appleForeground = walletColor(appleWalletForm.apple_wallet_foreground_color) ?? appleDefaultForeground;
  const appleLabel = walletColor(appleWalletForm.apple_wallet_label_color) ?? appleDefaultLabel;
  const appleDefaultTitle = appleDefaults?.title || "Tessera socio";
  const applePreviewTitle = normalizeText(appleWalletForm.apple_wallet_title) || appleDefaultTitle;
  const appleClubLogo = appleDefaults ? appleDefaults.club_logo_url : (org?.card_logo_url || org?.logo_url);
  const appleAssonamLogo = appleDefaults?.assonam_logo_url || "/logo-transparent.png";
  const appleConnessioni = walletBrandingPreview?.source === "connessioni-2027";
  const appleOro = walletBrandingPreview?.source === "oro-diagonale-2027";
  const applePoster = appleDefaults?.poster ?? (appleOro || appleConnessioni);
  const isOroPoster = appleOro && applePoster;
  const showOroArtwork = isOroPoster && appleBackground.toUpperCase() === "#F7ECDB";
  const appleBackgroundImage = appleConnessioni && applePoster
    ? 'url("/api/public/annual-edition/artwork/connessioni-wallet-poster.png")'
    : showOroArtwork
    ? 'url("/card-art/oro-diagonale-wallet-poster.png")'
    : isOroPoster
      ? "linear-gradient(135deg, #623820 4%, #D29D58 4%, #D29D58 8%, transparent 8%), linear-gradient(144deg, transparent 72%, #D29D58 72%, #D29D58 77%, #623820 77%)"
      : undefined;
  const applePreviewColors = {
    apple_wallet_background_color: appleBackground,
    apple_wallet_foreground_color: appleForeground,
    apple_wallet_label_color: appleLabel,
  };
  const appleColorPlaceholders = {
    apple_wallet_background_color: appleDefaultBackground,
    apple_wallet_foreground_color: appleDefaultForeground,
    apple_wallet_label_color: appleDefaultLabel,
  };

  function updateAppleWalletField(field: keyof typeof appleWalletForm, value: string) {
    setAppleWalletFeedback(null);
    setAppleWalletForm((previous) => ({ ...previous, [field]: value }));
  }

  async function handleAppleWalletSave(event: FormEvent) {
    event.preventDefault();
    if (appleWalletSaving) return;
    const payload = {
      apple_wallet_background_color: normalizeText(appleWalletForm.apple_wallet_background_color),
      apple_wallet_foreground_color: normalizeText(appleWalletForm.apple_wallet_foreground_color),
      apple_wallet_label_color: normalizeText(appleWalletForm.apple_wallet_label_color),
      apple_wallet_title: normalizeText(appleWalletForm.apple_wallet_title),
    };
    if (APPLE_COLOR_FIELDS.some(({ key }) => payload[key] && !walletColor(payload[key]))) {
      setAppleWalletFeedback({ error: true, message: "Inserisci i colori nel formato #RRGGBB." });
      return;
    }

    setAppleWalletSaving(true);
    setAppleWalletFeedback(null);
    try {
      const { organization } = await patchOrgAdminOrganization(payload);
      setOrg((current) => organization ?? (current ? { ...current, ...payload } : current));
      setAppleWalletForm(appleWalletSnapshot(organization ?? payload));
      setAppleWalletFeedback({ error: false, message: "Modifiche Apple Wallet salvate correttamente." });
    } catch (reason) {
      if (reason instanceof AuthError) {
        navigate("/org-admin/login", { replace: true });
      } else {
        setAppleWalletFeedback({
          error: true,
          message: reason instanceof Error ? reason.message : "Impossibile salvare le impostazioni Apple Wallet.",
        });
      }
    } finally {
      setAppleWalletSaving(false);
    }
  }

  const hasUnsavedSettingsChanges = useMemo(() => {
    if (loading || saving || capacitySaving || emailSettingsSaving || uploading || walletSaving || appleWalletSaving) {
      return false;
    }
    return (
      JSON.stringify(form) !== JSON.stringify(organizationFormSnapshot(org))
      || capacity !== String(org?.max_capacity ?? "")
      || JSON.stringify(emailSettingsForm) !== JSON.stringify(organizationEmailSettingsSnapshot(org))
      || JSON.stringify(walletForm) !== JSON.stringify(organizationWalletSnapshot(org))
      || JSON.stringify(appleWalletForm) !== JSON.stringify(appleWalletSnapshot(org))
      || Boolean(statuteFile || walletLogoFile || walletHeroFile || clearWalletLogo || clearWalletHero)
    );
  }, [
    appleWalletForm,
    appleWalletSaving,
    capacity,
    capacitySaving,
    clearWalletHero,
    clearWalletLogo,
    emailSettingsForm,
    emailSettingsSaving,
    form,
    loading,
    org,
    saving,
    statuteFile,
    uploading,
    walletForm,
    walletHeroFile,
    walletLogoFile,
    walletSaving,
  ]);

  useUnsavedChangesGuard({
    when: hasUnsavedSettingsChanges,
    title: "Impostazioni non salvate",
    message: "Hai modifiche o file selezionati non ancora salvati. Se esci ora, li perderai.",
  });

  if (loading) {
    return (
      <div className="container-shell py-8 pb-32">
        <Skeleton className="h-7 w-56" />
        <Skeleton className="mt-2 h-4 w-80" />
        <div className="mt-6 flex gap-2">
          <Skeleton className="h-10 w-24 rounded-lg" />
          <Skeleton className="h-10 w-28 rounded-lg" />
          <Skeleton className="h-10 w-24 rounded-lg" />
          <Skeleton className="h-10 w-32 rounded-lg" />
        </div>
        <div className="mt-6 surface p-6">
          <Skeleton className="h-4 w-48" />
          <Skeleton className="mt-4 h-10 w-full" />
          <Skeleton className="mt-4 h-10 w-full" />
        </div>
      </div>
    );
  }

  if (error) {
    return (
      <div className="container-shell py-8 pb-32">
        <div className="rounded-xl border border-rose-500/30 bg-rose-500/10 px-6 py-4" role="alert">
          <p className="text-sm font-medium text-rose-700">{error}</p>
        </div>
      </div>
    );
  }

  return (
    <div className="container-shell org-admin-mobile-page org-admin-settings-page py-8 pb-32 space-y-6">
      <header className="org-page-header">
        <div className="min-w-0">
          <p className="org-eyebrow hidden md:block">Impostazioni</p>
          <h1 className="org-page-header__title">Associazione</h1>
          <p className="org-page-header__subtitle hidden md:block">
            Gestisci profilo pubblico, capienza, QR iscrizione, statuto PDF, mittente email, Google Wallet e Apple Wallet.
          </p>
        </div>
      </header>

      {/* Persistent Tab Bar */}
      <div
        className="flex flex-wrap items-center gap-1.5 rounded-xl border border-[var(--oa-line)] bg-[var(--oa-panel-soft)] p-1.5"
        role="tablist"
        aria-label="Sezioni impostazioni associazione"
      >
        {SETTINGS_TABS.map((tab) => {
          const isActive = activeTab === tab.key;
          return (
            <button
              key={tab.key}
              type="button"
              role="tab"
              aria-selected={isActive}
              onClick={() => setActiveTab(tab.key)}
              className={`inline-flex min-h-10 shrink-0 flex-1 items-center justify-center gap-2 rounded-lg px-4 py-2 text-xs sm:text-sm font-semibold whitespace-nowrap transition ${
                isActive
                  ? "bg-[var(--oa-panel)] text-[var(--oa-brand-strong)] shadow-sm ring-1 ring-inset ring-[var(--oa-line-strong)]"
                  : "text-[var(--oa-muted)] hover:text-[var(--oa-text)]"
              }`}
            >
              <span>{tab.label}</span>
              {tab.key === "documenti" && org?.has_statute && (
                <span className="inline-flex items-center rounded-full bg-emerald-500/15 px-1.5 py-0.5 text-[10px] font-bold text-emerald-600">
                  {org.statute_version || "PDF"}
                </span>
              )}
            </button>
          );
        })}
      </div>

      {activeTab === "qr" && (
        <div className="org-section-panel p-5 md:p-7">
          <EnrollmentQrPanel endpoint="/api/org-admin/organization/enrollment-qr" />
        </div>
      )}

      {activeTab === "capienza" && (
        <form onSubmit={handleCapacitySave} className="org-section-panel p-5 md:p-7">
          <div className="border-b border-[var(--oa-line)] pb-4">
            <h2 className="text-base font-semibold text-[var(--oa-text)]">Capienza del locale</h2>
            <p className="mt-1 text-sm text-[var(--oa-muted)]">
              Ricevi un avviso via email e nel campanello quando resta al massimo il 10% dei posti
              o quando viene raggiunta la capienza massima.
            </p>
          </div>

          <div className="mt-5 max-w-sm">
            <label htmlFor="org-capacity" className={labelClass}>Numero massimo di persone</label>
            <input
              id="org-capacity"
              className={inputClass}
              type="number"
              inputMode="numeric"
              min={1}
              max={MAX_VENUE_CAPACITY}
              step={1}
              value={capacity}
              disabled={capacitySaving}
              aria-describedby="org-capacity-hint"
              onChange={(event) => {
                setCapacity(event.target.value);
                setCapacitySaved(false);
                setCapacityError("");
              }}
            />
            <p id="org-capacity-hint" className="mt-2 text-sm text-[var(--oa-muted)]">
              Lascia il campo vuoto per disattivare gli avvisi.
            </p>
          </div>
          <p className="mt-4 text-sm text-[var(--oa-muted)]">
            In Presenze si contano gli ingressi unici del giorno. In Prenotazioni si sommano le persone delle
            prenotazioni attive per data, comprese quelle in attesa.
          </p>
          {capacitySaved && <p className="mt-4 text-sm text-[var(--oa-text)]" role="status">Capienza aggiornata.</p>}
          {capacityError && <p className="mt-4 text-sm text-rose-600" role="alert">{capacityError}</p>}
          <div className="mt-6 flex justify-end border-t border-[var(--oa-line)] pt-5">
            <button className="btn-primary inline-flex items-center gap-2" type="submit" disabled={capacitySaving}>
              {capacitySaving && <Spinner />}
              {capacitySaving ? "Salvataggio..." : "Salva capienza"}
            </button>
          </div>
        </form>
      )}

      {/* TAB 1: PROFILO */}
      {activeTab === "profilo" && (
        <form onSubmit={handleSave} className="org-section-panel p-5 md:p-7">
          <div className="border-b border-[var(--oa-line)] pb-4">
            <h2 className="text-base font-semibold text-[var(--oa-text)]">Dettagli e contatti pubblici</h2>
            <p className="mt-1 text-xs sm:text-sm text-[var(--oa-muted)]">
              Queste informazioni sono visibili nella scheda pubblica dell&apos;associazione.
            </p>
          </div>

          <div className="mt-5 grid grid-cols-1 gap-4 md:grid-cols-4">
            <div className="md:col-span-4">
              <label htmlFor="org-name" className={labelClass}>
                Nome
              </label>
              <input
                id="org-name"
                className={inputClass}
                type="text"
                value={form.name}
                onChange={handleChange("name")}
              />
            </div>

            <div className="grid grid-cols-1 gap-3 sm:grid-cols-4 md:col-span-4 md:gap-4">
              <div className="sm:col-span-3">
                <label htmlFor="org-city" className={labelClass}>
                  Città
                </label>
                <input
                  id="org-city"
                  className={inputClass}
                  type="text"
                  value={form.city}
                  onChange={handleChange("city")}
                />
              </div>
              <div className="sm:col-span-1">
                <label htmlFor="org-province" className={labelClass}>
                  Provincia
                </label>
                <input
                  id="org-province"
                  className={`${inputClass} uppercase`}
                  type="text"
                  maxLength={2}
                  placeholder="RM"
                  value={form.province}
                  onChange={handleChange("province")}
                />
              </div>
            </div>

            <div className="md:col-span-4">
              <label htmlFor="org-description" className={labelClass}>
                Descrizione
              </label>
              <textarea
                id="org-description"
                className={inputClass}
                rows={3}
                value={form.description}
                onChange={handleChange("description")}
              />
            </div>

            <div className="md:col-span-2">
              <label htmlFor="org-email" className={labelClass}>
                Email
              </label>
              <input
                id="org-email"
                className={inputClass}
                type="email"
                value={form.email}
                onChange={handleChange("email")}
              />
            </div>

            <div className="md:col-span-2">
              <label htmlFor="org-phone" className={labelClass}>
                Telefono
              </label>
              <input
                id="org-phone"
                className={inputClass}
                type="tel"
                value={form.phone}
                onChange={handleChange("phone")}
              />
            </div>

            <div className="md:col-span-4">
              <label htmlFor="org-website" className={labelClass}>
                Sito web
              </label>
              <input
                id="org-website"
                className={inputClass}
                type="url"
                placeholder="https://"
                value={form.website}
                onChange={handleChange("website")}
              />
            </div>
          </div>

          {saveMsg && (
            <div className="mt-5 rounded-xl border border-emerald-500/30 bg-emerald-500/10 px-4 py-3" role="status">
              <p className="text-sm font-medium text-emerald-700">{saveMsg}</p>
            </div>
          )}
          {saveError && (
            <div className="mt-5 rounded-xl border border-rose-500/30 bg-rose-500/10 px-4 py-3" role="alert">
              <p className="text-sm font-medium text-rose-700">{saveError}</p>
            </div>
          )}

          <div className="mt-6 flex justify-end border-t border-[var(--oa-line)] pt-5">
            <button className="btn-primary inline-flex items-center gap-2" type="submit" disabled={saving}>
              {saving && <Spinner />}
              <span>{saving ? "Salvataggio..." : "Salva"}</span>
            </button>
          </div>
        </form>
      )}

      {/* TAB 2: DOCUMENTI (STATUTO) */}
      {activeTab === "documenti" && (
        <section className="org-section-panel p-5 md:p-7 space-y-6">
          <div className="border-b border-[var(--oa-line)] pb-4">
            <h2 className="text-base font-semibold text-[var(--oa-text)]">Statuto associativo</h2>
            <p className="mt-1 text-xs sm:text-sm text-[var(--oa-muted)]">
              Carica o aggiorna lo statuto dell&apos;associazione in formato PDF per renderlo consultabile ai soci.
            </p>
          </div>

          {org?.has_statute ? (
            <div className="flex flex-wrap items-center justify-between gap-4 rounded-xl border border-[var(--oa-line-strong)] bg-[var(--oa-panel-soft)] p-4">
              <div className="flex min-w-0 items-center gap-3.5">
                <span className="flex h-11 w-11 shrink-0 items-center justify-center rounded-xl bg-emerald-500/15 text-emerald-500">
                  <svg
                    className="h-6 w-6"
                    viewBox="0 0 24 24"
                    fill="none"
                    stroke="currentColor"
                    strokeWidth={1.8}
                    aria-hidden="true"
                  >
                    <path
                      strokeLinecap="round"
                      strokeLinejoin="round"
                      d="M19.5 14.25v-2.625a3.375 3.375 0 0 0-3.375-3.375h-1.5A1.125 1.125 0 0 1 13.5 7.125v-1.5a3.375 3.375 0 0 0-3.375-3.375H8.25m2.25 0H5.625c-.621 0-1.125.504-1.125 1.125v17.25c0 .621.504 1.125 1.125 1.125h12.75c.621 0 1.125-.504 1.125-1.125V11.25a9 9 0 0 0-9-9Z"
                    />
                  </svg>
                </span>
                <div className="min-w-0">
                  <div className="flex flex-wrap items-center gap-2">
                    <p className="text-sm font-semibold text-[var(--oa-text)]">
                      Statuto attuale: {org.statute_version}
                    </p>
                    <span className="inline-flex items-center rounded-full border border-emerald-500/30 bg-emerald-500/15 px-2 py-0.5 text-[11px] font-bold text-emerald-600">
                      {org.statute_version}
                    </span>
                  </div>
                  {org.statute_updated_at && (
                    <p className="mt-0.5 text-xs text-[var(--oa-muted)]">
                      Aggiornato il{" "}
                      {new Date(org.statute_updated_at).toLocaleDateString("it-IT", {
                        day: "2-digit",
                        month: "long",
                        year: "numeric",
                      })}
                    </p>
                  )}
                </div>
              </div>
              <a
                href={org.statute_url!}
                target="_blank"
                rel="noopener noreferrer"
                className="btn-secondary inline-flex items-center gap-2 !px-3.5 !py-2 text-xs font-semibold"
              >
                <svg
                  className="h-4 w-4"
                  viewBox="0 0 24 24"
                  fill="none"
                  stroke="currentColor"
                  strokeWidth={1.8}
                  aria-hidden="true"
                >
                  <path
                    strokeLinecap="round"
                    strokeLinejoin="round"
                    d="M3 16.5v2.25A2.25 2.25 0 0 0 5.25 21h13.5A2.25 2.25 0 0 0 21 18.75V16.5M16.5 12 12 16.5m0 0L7.5 12m4.5 4.5V3"
                  />
                </svg>
                <span>Scarica PDF</span>
              </a>
            </div>
          ) : (
            <div className="rounded-xl border border-dashed border-[var(--oa-line-strong)] bg-[var(--oa-panel-soft)] p-4 text-xs sm:text-sm text-[var(--oa-muted)]">
              Nessuno statuto caricato. Carica il primo documento PDF qui sotto.
            </div>
          )}

          <div>
            <p className={labelClass}>{org?.has_statute ? "Aggiorna statuto" : "Carica statuto"}</p>
            <div
              onDragOver={(event) => {
                event.preventDefault();
                setStatuteDragActive(true);
              }}
              onDragLeave={() => setStatuteDragActive(false)}
              onDrop={handleStatuteDrop}
              className={`mt-2 flex flex-col items-center justify-center rounded-xl border-2 border-dashed p-6 text-center transition ${
                statuteDragActive
                  ? "border-[var(--oa-brand)] bg-[var(--oa-brand)]/10"
                  : "border-[var(--oa-line-strong)] bg-[var(--oa-panel-soft)] hover:border-[var(--oa-brand)]/60"
              }`}
            >
              <input
                ref={statuteInputRef}
                id="statute-pdf-input"
                type="file"
                accept=".pdf,application/pdf"
                aria-label="Seleziona file PDF dello statuto"
                className="sr-only"
                onChange={(e: ChangeEvent<HTMLInputElement>) =>
                  selectStatuteFile(e.target.files?.[0] ?? null)
                }
              />
              <svg
                className="h-8 w-8 text-[var(--oa-brand-strong)]"
                viewBox="0 0 24 24"
                fill="none"
                stroke="currentColor"
                strokeWidth={1.7}
                aria-hidden="true"
              >
                <path
                  strokeLinecap="round"
                  strokeLinejoin="round"
                  d="M12 16.5V9.75m0 0 3 3m-3-3-3 3M6.75 19.5a4.5 4.5 0 0 1-1.41-8.775 5.25 5.25 0 0 1 10.233-2.33 3 3 0 0 1 3.758 3.848A3.752 3.752 0 0 1 18 19.5H6.75Z"
                />
              </svg>
              {statuteFile ? (
                <div className="mt-3 space-y-2">
                  <p className="text-sm font-semibold text-[var(--oa-text)]">{statuteFile.name}</p>
                  <p className="text-xs text-[var(--oa-muted)]">{formatFileSize(statuteFile.size)}</p>
                  <div className="flex flex-wrap items-center justify-center gap-2 pt-1">
                    <button
                      type="button"
                      className="btn-secondary !px-3 !py-1.5 text-xs"
                      onClick={() => statuteInputRef.current?.click()}
                    >
                      Cambia file
                    </button>
                    <button
                      type="button"
                      className="btn-ghost !px-3 !py-1.5 text-xs"
                      onClick={() => {
                        selectStatuteFile(null);
                        if (statuteInputRef.current) statuteInputRef.current.value = "";
                      }}
                    >
                      Rimuovi
                    </button>
                  </div>
                </div>
              ) : (
                <>
                  <p className="mt-2 text-sm font-semibold text-[var(--oa-text)]">
                    Trascina qui il PDF dello statuto oppure selezionalo dal dispositivo
                  </p>
                  <p className="mt-1 text-xs text-[var(--oa-muted)]">
                    Solo file PDF · Dimensione massima 10 MB
                  </p>
                  <button
                    type="button"
                    className="btn-secondary mt-4 !px-4 !py-2 text-xs font-semibold"
                    onClick={() => statuteInputRef.current?.click()}
                  >
                    Scegli file PDF
                  </button>
                </>
              )}
            </div>
          </div>

          {uploadMsg && (
            <div className="rounded-xl border border-emerald-500/30 bg-emerald-500/10 px-4 py-3" role="status">
              <p className="text-sm font-medium text-emerald-700">{uploadMsg}</p>
            </div>
          )}
          {uploadError && (
            <div className="rounded-xl border border-rose-500/30 bg-rose-500/10 px-4 py-3" role="alert">
              <p className="text-sm font-medium text-rose-700">{uploadError}</p>
            </div>
          )}

          <div className="flex justify-end border-t border-[var(--oa-line)] pt-5">
            <button
              type="button"
              className="btn-primary inline-flex items-center gap-2"
              disabled={!statuteFile || uploading}
              onClick={handleStatuteUpload}
            >
              {uploading && <Spinner />}
              <span>{uploading ? "Caricamento..." : "Carica"}</span>
            </button>
          </div>
        </section>
      )}

      {/* TAB 3: COMUNICAZIONI & EMAIL */}
      {activeTab === "email" && (
        <div className="grid gap-6 lg:grid-cols-[minmax(0,1fr)_380px] lg:items-start">
          <form onSubmit={handleAssociationEmailSave} className="org-section-panel p-5 md:p-7 space-y-5">
            <div className="flex flex-wrap items-start justify-between gap-3 border-b border-[var(--oa-line)] pb-4">
              <div>
                <h2 className="text-base font-semibold text-[var(--oa-text)]">Impostazioni email associazione</h2>
                <p className="mt-1 text-xs sm:text-sm text-[var(--oa-muted)]">
                  Configura il mittente visibile delle comunicazioni associazione. Se la configurazione non è completa, il sistema torna automaticamente al mittente ASSONAM.
                </p>
              </div>
              <span
                className={`inline-flex shrink-0 items-center rounded-full border px-3 py-1 text-xs font-bold uppercase tracking-wider ${
                  communicationsLocked
                    ? "border-amber-500/35 bg-amber-500/15 text-amber-700"
                    : "border-emerald-500/35 bg-emerald-500/15 text-emerald-700"
                }`}
              >
                {communicationsLocked ? "Modulo non attivo" : `Mode attuale: ${emailPreview.selectedMode}`}
              </span>
            </div>

            {communicationsLocked && (
              <div className="rounded-xl border border-amber-500/35 bg-amber-500/10 px-4 py-3 text-sm font-medium text-amber-800">
                {COMMUNICATIONS_LOCKED_MESSAGE}
              </div>
            )}

            <div className="space-y-4">
              <div>
                <label htmlFor="sender-email-local-part" className={labelClass}>
                  Local part mittente
                </label>
                <input
                  id="sender-email-local-part"
                  className={inputClass}
                  type="text"
                  disabled={communicationsLocked}
                  placeholder="golden-age-club"
                  value={emailSettingsForm.sender_email_local_part}
                  onChange={handleEmailSettingsChange("sender_email_local_part")}
                />
                <p className="mt-1.5 text-xs text-[var(--oa-muted)]">
                  Se lasci vuoto, il sistema genera automaticamente il local part dal nome associazione.
                </p>
              </div>

              <div>
                <label htmlFor="email-from-name-override" className={labelClass}>
                  Nome mittente visibile
                </label>
                <input
                  id="email-from-name-override"
                  className={inputClass}
                  type="text"
                  disabled={communicationsLocked}
                  placeholder={normalizeText(form.name) || org?.name || "ASSONAM"}
                  value={emailSettingsForm.email_from_name_override}
                  onChange={handleEmailSettingsChange("email_from_name_override")}
                />
                <p className="mt-1.5 text-xs text-[var(--oa-muted)]">
                  Se lasci vuoto, verrà usato il nome dell&apos;associazione.
                </p>
              </div>

              <div>
                <label htmlFor="reply-to-email" className={labelClass}>
                  Reply-To
                </label>
                <input
                  id="reply-to-email"
                  className={inputClass}
                  type="email"
                  disabled={communicationsLocked}
                  placeholder="segreteria@associazione.it"
                  value={emailSettingsForm.reply_to_email}
                  onChange={handleEmailSettingsChange("reply_to_email")}
                />
                <p className="mt-1.5 text-xs text-[var(--oa-muted)]">
                  Opzionale. Se valorizzato, verrà usato come Reply-To in association mode.
                </p>
              </div>
            </div>

            {emailSettingsError && (
              <div className="rounded-xl border border-rose-500/30 bg-rose-500/10 px-4 py-3" role="alert">
                <p className="text-sm font-medium text-rose-700">{emailSettingsError}</p>
              </div>
            )}

            <div className="flex justify-end border-t border-[var(--oa-line)] pt-5">
              <button
                type="submit"
                className="btn-primary inline-flex items-center gap-2"
                disabled={emailSettingsSaving || communicationsLocked}
              >
                {emailSettingsSaving && <Spinner />}
                {emailSettingsSaved && !emailSettingsSaving && (
                  <svg className="h-4 w-4" viewBox="0 0 20 20" fill="currentColor" aria-hidden="true">
                    <path
                      fillRule="evenodd"
                      d="M16.704 5.29a1 1 0 0 1 .006 1.414l-7.25 7.313a1 1 0 0 1-1.42 0l-3-3.024a1 1 0 1 1 1.42-1.408l2.29 2.308 6.54-6.597a1 1 0 0 1 1.414-.006Z"
                      clipRule="evenodd"
                    />
                  </svg>
                )}
                <span>
                  {communicationsLocked
                    ? "Modulo non attivo"
                    : emailSettingsSaving
                      ? "Salvataggio..."
                      : emailSettingsSaved
                        ? "Salvato"
                        : "Salva impostazioni email"}
                </span>
              </button>
            </div>
          </form>

          <aside className="org-section-panel p-5 md:p-6 lg:sticky lg:top-24 space-y-5">
            <div className="flex flex-wrap items-center justify-between gap-2 border-b border-[var(--oa-line)] pb-3">
              <h3 className="text-xs font-bold uppercase tracking-[0.16em] text-[var(--oa-muted)]">
                Preview &amp; Regole attive
              </h3>
              <div className="flex flex-wrap items-center gap-1.5">
                <span
                  className={`inline-flex items-center rounded-full border px-2.5 py-0.5 text-[11px] font-bold ${
                    communicationsLocked
                      ? "border-amber-500/35 bg-amber-500/15 text-amber-700"
                      : "border-emerald-500/35 bg-emerald-500/15 text-emerald-700"
                  }`}
                >
                  {communicationsLocked ? "Non attivo" : "Attivo"}
                </span>
                <span className="inline-flex items-center rounded-full border border-[var(--oa-line-strong)] bg-[var(--oa-panel-soft)] px-2.5 py-0.5 text-[11px] font-semibold text-[var(--oa-text)]">
                  {emailPreview.fallbackUsed ? "System mode" : "Association mode"}
                </span>
              </div>
            </div>

            <dl className="space-y-3 rounded-xl border border-[var(--oa-line)] bg-[var(--oa-panel-soft)] p-4 text-xs">
              <div>
                <dt className="font-semibold uppercase tracking-wider text-[var(--oa-muted)]">From name previsto</dt>
                <dd className="mt-0.5 text-sm font-semibold text-[var(--oa-text)]">{emailPreview.fromName || "-"}</dd>
              </div>
              <div>
                <dt className="font-semibold uppercase tracking-wider text-[var(--oa-muted)]">From email previsto</dt>
                <dd className="mt-0.5 break-all font-mono text-sm text-[var(--oa-text)]">{emailPreview.fromEmail}</dd>
              </div>
              <div>
                <dt className="font-semibold uppercase tracking-wider text-[var(--oa-muted)]">From header completo previsto</dt>
                <dd className="mt-0.5 break-all font-mono text-sm text-[var(--oa-text)]">{emailPreview.fromHeader}</dd>
              </div>
              <div>
                <dt className="font-semibold uppercase tracking-wider text-[var(--oa-muted)]">Reply-To previsto</dt>
                <dd className="mt-0.5 break-all font-mono text-sm text-[var(--oa-text)]">{emailPreview.replyTo || "-"}</dd>
              </div>
            </dl>

            <div className="space-y-2.5 text-xs text-[var(--oa-muted)]">
              <div className="flex items-center justify-between gap-2">
                <span>Dominio mittente</span>
                <strong className="text-[var(--oa-text)]">{org?.mail_from_domain || "non configurato"}</strong>
              </div>
              <div className="flex items-center justify-between gap-2">
                <span>Local part calcolato</span>
                <code className="font-mono font-semibold text-[var(--oa-text)]">{computedLocalPart}</code>
              </div>
              <div className="flex items-center justify-between gap-2">
                <span>Fallback usato</span>
                <strong className={emailPreview.fallbackUsed ? "text-amber-600" : "text-emerald-600"}>
                  {emailPreview.fallbackUsed ? "Si, system mode" : "No, association mode"}
                </strong>
              </div>
              {communicationsLocked && (
                <p className="rounded-xl border border-amber-500/30 bg-amber-500/10 px-3 py-2 text-amber-800">
                  L&apos;attivazione del modulo Comunicazioni è gestita solo dal super admin ASSONAM.
                </p>
              )}
              {!org?.mail_from_domain && (
                <p className="rounded-xl border border-amber-500/30 bg-amber-500/10 px-3 py-2 text-amber-800">
                  <code>MAIL_FROM_DOMAIN</code> non configurato: la preview e l&apos;invio useranno system mode.
                </p>
              )}
            </div>
          </aside>
        </div>
      )}

      {/* TAB 4: GOOGLE WALLET BRANDING */}
      {activeTab === "wallet" && (
        <form onSubmit={handleWalletUnifiedSave} className="org-section-panel p-5 md:p-7 space-y-6">
          <div className="space-y-2 border-b border-[var(--oa-line)] pb-4">
            <h2 className="text-base font-semibold text-[var(--oa-text)]">Tessera Google Wallet</h2>
            <WalletDesignSource source={walletBrandingPreview?.source} />
          </div>

          <fieldset disabled={walletSaving} className="grid min-w-0 gap-6 xl:grid-cols-[minmax(0,1fr)_340px] xl:items-start">
            <div className="space-y-6">
              <p className="text-xs leading-relaxed text-[var(--oa-muted)]">
                I valori e le immagini impostati qui hanno priorità in Google Wallet. Lascia vuoti titolo e colore per usare quelli ereditati.
              </p>
              <div className="grid gap-4 md:grid-cols-2">
                <div>
                  <label htmlFor="wallet-bg-color" className={labelClass}>
                    Colore sfondo Wallet
                  </label>
                  <div className="mt-1.5 flex items-center gap-2.5">
                    <input
                      type="color"
                      aria-label="Selettore colore sfondo Wallet"
                      className="h-10 w-12 shrink-0 cursor-pointer rounded-lg border border-[var(--oa-line-strong)] bg-[var(--oa-panel)] p-1"
                      value={googleBackground}
                      onChange={(e) =>
                        setWalletForm((prev) => ({ ...prev, wallet_bg_color: e.target.value }))
                      }
                    />
                    <input
                      id="wallet-bg-color"
                      className={`${inputClass} !mt-0 min-w-0 font-mono`}
                      type="text"
                      maxLength={7}
                      spellCheck={false}
                      placeholder={googleDefaultBackground}
                      value={walletForm.wallet_bg_color}
                      onChange={(e) =>
                        setWalletForm((prev) => ({ ...prev, wallet_bg_color: e.target.value }))
                      }
                    />
                  </div>
                </div>

                <div>
                  <label htmlFor="wallet-title" className={labelClass}>
                    Titolo Google Wallet
                  </label>
                  <input
                    id="wallet-title"
                    className={inputClass}
                    type="text"
                    placeholder={googleDefaultTitle}
                    value={walletForm.wallet_title_override}
                    onChange={(e) =>
                      setWalletForm((prev) => ({ ...prev, wallet_title_override: e.target.value }))
                    }
                  />
                </div>

                <div className="md:col-span-2">
                  <label className="inline-flex cursor-pointer items-center gap-3 rounded-xl border border-[var(--oa-line)] bg-[var(--oa-panel-soft)] px-4 py-3 text-sm text-[var(--oa-text)]">
                    <input
                      type="checkbox"
                      className="h-4 w-4 rounded border-[var(--oa-line-strong)] accent-[var(--oa-brand)]"
                      checked={walletForm.wallet_is_test_prefix}
                      onChange={(e) =>
                        setWalletForm((prev) => ({
                          ...prev,
                          wallet_is_test_prefix: e.target.checked,
                        }))
                      }
                    />
                    <span>Abilita prefisso demo (&quot;[SOLO TEST]&quot;) solo quando <code>WALLET_DEMO_MODE=true</code></span>
                  </label>
                </div>
              </div>

              <div className="border-t border-[var(--oa-line)] pt-5">
                <h3 className="text-sm font-semibold text-[var(--oa-text)]">Immagini specifiche per Google Wallet</h3>
                <p className="mt-1 text-xs text-[var(--oa-muted)]">
                  Logo quadrato consigliato 660 × 660 px. Immagine di apertura consigliata 1032 × 812 px. Limite di 2 MB per file.
                </p>

                <div className="mt-4 grid gap-4 md:grid-cols-2">
                  <div className="rounded-xl border border-[var(--oa-line-strong)] bg-[var(--oa-panel-soft)] p-4">
                    <div className="flex items-center justify-between gap-2">
                      <span className={labelClass}>Logo Wallet (1:1)</span>
                      {walletPreviewLogo && !walletLogoObjectUrl && (
                        <a
                          href={walletPreviewLogo}
                          target="_blank"
                          rel="noopener noreferrer"
                          className="text-xs font-semibold text-[var(--oa-brand-strong)] hover:underline"
                        >
                          Apri immagine logo
                        </a>
                      )}
                    </div>
                    <p className="mt-1 text-xs text-[var(--oa-muted)]">
                      L&apos;anteprima mostra il logo nella miniatura circolare.
                    </p>
                    <input
                      ref={walletLogoInputRef}
                      id="wallet-logo-input"
                      type="file"
                      accept=".png,.jpg,.jpeg,.svg,image/png,image/jpeg,image/svg+xml"
                      aria-label="Logo Wallet"
                      className="sr-only"
                      onChange={(e: ChangeEvent<HTMLInputElement>) => {
                        const file = e.target.files?.[0] ?? null;
                        if (!file) return;
                        setWalletLogoFile(file);
                        setClearWalletLogo(false);
                      }}
                    />
                    <div className="mt-3 flex flex-wrap items-center gap-2">
                      <button
                        type="button"
                        className="btn-secondary !px-3 !py-1.5 text-xs font-semibold"
                        onClick={() => walletLogoInputRef.current?.click()}
                      >
                        {walletLogoFile ? "Cambia logo" : "Scegli logo"}
                      </button>
                      {walletLogoFile && (
                        <span className="truncate text-xs font-medium text-[var(--oa-text)]">
                          {walletLogoFile.name}
                        </span>
                      )}
                      {walletLogoFile && (
                        <button type="button" className="text-xs font-semibold underline" onClick={() => {
                          setWalletLogoFile(null);
                          if (walletLogoInputRef.current) walletLogoInputRef.current.value = "";
                        }}>Annulla selezione logo</button>
                      )}
                    </div>
                    {org?.wallet_logo_url && !walletLogoFile && (
                      <label className="mt-3 flex items-center gap-2 text-xs text-[var(--oa-text)]">
                        <input type="checkbox" checked={clearWalletLogo} onChange={(event) => setClearWalletLogo(event.target.checked)} />
                        Usa logo ereditato
                      </label>
                    )}
                  </div>

                  <div className="rounded-xl border border-[var(--oa-line-strong)] bg-[var(--oa-panel-soft)] p-4">
                    <div className="flex items-center justify-between gap-2">
                      <span className={labelClass}>Immagine di apertura</span>
                      {walletPreviewHero && !walletHeroObjectUrl && (
                        <a
                          href={walletPreviewHero}
                          target="_blank"
                          rel="noopener noreferrer"
                          className="text-xs font-semibold text-[var(--oa-brand-strong)] hover:underline"
                        >
                          Apri immagine
                        </a>
                      )}
                    </div>
                    <p className="mt-1 text-xs text-[var(--oa-muted)]">
                      L&apos;immagine compare quando il socio apre la tessera.
                    </p>
                    <input
                      ref={walletHeroInputRef}
                      id="wallet-hero-input"
                      type="file"
                      accept=".png,.jpg,.jpeg,image/png,image/jpeg"
                      aria-label="Immagine di apertura Wallet"
                      className="sr-only"
                      onChange={(e: ChangeEvent<HTMLInputElement>) => {
                        const file = e.target.files?.[0] ?? null;
                        if (!file) return;
                        setWalletHeroFile(file);
                        setClearWalletHero(false);
                      }}
                    />
                    <div className="mt-3 flex flex-wrap items-center gap-2">
                      <button
                        type="button"
                        className="btn-secondary !px-3 !py-1.5 text-xs font-semibold"
                        onClick={() => walletHeroInputRef.current?.click()}
                      >
                        {walletHeroFile ? "Cambia immagine" : "Scegli immagine"}
                      </button>
                      {walletHeroFile && (
                        <span className="truncate text-xs font-medium text-[var(--oa-text)]">
                          {walletHeroFile.name}
                        </span>
                      )}
                      {walletHeroFile && (
                        <button type="button" className="text-xs font-semibold underline" onClick={() => {
                          setWalletHeroFile(null);
                          if (walletHeroInputRef.current) walletHeroInputRef.current.value = "";
                        }}>Annulla selezione immagine</button>
                      )}
                    </div>
                    {org?.wallet_hero_image_url && !walletHeroFile && (
                      <label className="mt-3 flex items-center gap-2 text-xs text-[var(--oa-text)]">
                        <input type="checkbox" checked={clearWalletHero} onChange={(event) => setClearWalletHero(event.target.checked)} />
                        Usa immagine ereditata
                      </label>
                    )}
                  </div>
                </div>
              </div>
            </div>

            <aside className="xl:sticky xl:top-24" aria-label="Anteprima Google Wallet">
              <p className={labelClass}>Anteprima Google Wallet</p>
              <div
                className="mt-2 overflow-hidden rounded-2xl border border-[var(--oa-line)] shadow-sm"
                style={{ backgroundColor: googleBackground, color: googleForeground }}
              >
                <div className="flex items-center gap-3 px-4 pt-4">
                  <span className="flex h-12 w-12 shrink-0 items-center justify-center overflow-hidden rounded-full bg-white shadow-sm">
                    {walletPreviewLogo ? (
                      <img
                        src={walletPreviewLogo}
                        alt="Logo Wallet in anteprima"
                        className={`object-contain ${walletLogoObjectUrl || !googleDefaults ? "h-[70%] w-[70%]" : "h-full w-full"}`}
                      />
                    ) : (
                      <span className="font-semibold text-neutral-700" aria-hidden="true">{walletPreviewTitle.charAt(0).toUpperCase()}</span>
                    )}
                  </span>
                  <p className="min-w-0 break-words text-sm font-semibold">
                    {walletForm.wallet_is_test_prefix ? `[SOLO TEST] ${walletPreviewTitle}` : walletPreviewTitle}
                  </p>
                </div>
                <div className="px-4 pt-4">
                  <p className="text-xs font-semibold">{walletPreviewSubtitle}</p>
                  <p className="text-xl font-semibold">Nome Cognome</p>
                </div>
                <div className="grid grid-cols-2 gap-3 px-4 py-4">
                  <div>
                    <p className="text-[10px] font-semibold uppercase tracking-wider">Tessera</p>
                    <p className="mt-0.5 text-sm font-medium">N. 027314 · 2027</p>
                  </div>
                  <div>
                    <p className="text-[10px] font-semibold uppercase tracking-wider">Validità</p>
                    <p className="mt-0.5 text-sm font-medium">Attiva</p>
                  </div>
                </div>
                {walletPreviewHero && (
                  <img
                    src={walletPreviewHero}
                    alt="Immagine di apertura in anteprima"
                    className="aspect-[1032/812] w-full object-contain"
                  />
                )}
              </div>
              <p className="mt-3 text-xs leading-relaxed text-[var(--oa-muted)]">
                Google Wallet adatta campi e immagini allo schermo.
              </p>
            </aside>
          </fieldset>

          {walletSaveMsg && (
            <div className="rounded-xl border border-emerald-500/30 bg-emerald-500/10 px-4 py-3" role="status">
              <p className="text-sm font-medium text-emerald-700">{walletSaveMsg}</p>
            </div>
          )}
          {walletSaveError && (
            <div className="rounded-xl border border-rose-500/30 bg-rose-500/10 px-4 py-3" role="alert">
              <p className="text-sm font-medium text-rose-700">{walletSaveError}</p>
            </div>
          )}

          <div className="flex justify-end border-t border-[var(--oa-line)] pt-5">
            <button
              type="submit"
              className="btn-primary inline-flex items-center gap-2"
              disabled={walletSaving}
            >
              {walletSaving && <Spinner />}
              <span>{walletSaving ? "Salvataggio..." : "Salva modifiche Wallet"}</span>
            </button>
          </div>
        </form>
      )}

      {activeTab === "apple-wallet" && (
        <form onSubmit={handleAppleWalletSave} className="org-section-panel space-y-6 p-5 md:p-7">
          <div className="space-y-2 border-b border-[var(--oa-line)] pb-4">
            <h2 className="text-base font-semibold text-[var(--oa-text)]">Tessera Apple Wallet</h2>
            <WalletDesignSource source={walletBrandingPreview?.source} />
          </div>

          <fieldset disabled={appleWalletSaving} className="grid min-w-0 gap-6 xl:grid-cols-[minmax(0,1fr)_340px] xl:items-start">
            <div className="space-y-5">
              <p className="text-xs leading-relaxed text-[var(--oa-muted)]">
                Titolo e colori impostati qui hanno priorità in Apple Wallet. Lascia vuoti i campi per usare i valori ereditati.
              </p>
              <div>
                <label htmlFor="apple-wallet-title" className={labelClass}>Titolo tessera Apple Wallet</label>
                <input
                  id="apple-wallet-title"
                  className={inputClass}
                  maxLength={40}
                  placeholder={appleDefaultTitle}
                  value={appleWalletForm.apple_wallet_title}
                  onChange={(event) => updateAppleWalletField("apple_wallet_title", event.target.value)}
                />
              </div>
              <div className="grid gap-4 sm:grid-cols-3">
                {APPLE_COLOR_FIELDS.map(({ key, label }) => (
                  <div key={key} className="min-w-0">
                    <label className={labelClass} htmlFor={key}>{label}</label>
                    <div className="mt-1.5 flex items-center gap-2">
                      <input
                        type="color"
                        aria-label={`Selettore ${label.toLowerCase()} Apple Wallet`}
                        className="h-10 w-10 shrink-0 cursor-pointer rounded-lg border border-[var(--oa-line-strong)] bg-[var(--oa-panel)] p-1"
                        value={applePreviewColors[key]}
                        onChange={(event) => updateAppleWalletField(key, event.target.value)}
                      />
                      <input
                        id={key}
                        className={`${inputClass} !mt-0 min-w-0 px-2 font-mono`}
                        maxLength={7}
                        spellCheck={false}
                        value={appleWalletForm[key]}
                        placeholder={appleColorPlaceholders[key]}
                        onChange={(event) => updateAppleWalletField(key, event.target.value)}
                      />
                    </div>
                  </div>
                ))}
              </div>
            </div>
            <aside aria-label="Anteprima Apple Wallet">
              <p className={`${labelClass} mb-2`}>Anteprima Apple Wallet</p>
              <div
                className="relative flex flex-col overflow-hidden rounded-2xl border border-[var(--oa-line)] shadow-sm"
                style={{
                  aspectRatio: applePoster ? "358 / 448" : undefined,
                  backgroundColor: appleBackground,
                  color: appleForeground,
                  backgroundImage: appleBackgroundImage,
                  backgroundPosition: showOroArtwork || appleConnessioni ? "center" : undefined,
                  backgroundSize: showOroArtwork || appleConnessioni ? "cover" : undefined,
                }}
              >
                {isOroPoster && !showOroArtwork && (
                  <>
                    <div
                      aria-hidden="true"
                      className="pointer-events-none absolute left-[16%] top-[27%] h-[31%] w-[68%] opacity-20"
                      style={{
                        backgroundColor: appleForeground,
                        mask: 'url("/logo-transparent.png") center / contain no-repeat',
                      }}
                    />
                    <span
                      aria-hidden="true"
                      className="pointer-events-none absolute inset-x-0 top-[59%] text-center font-serif font-bold tracking-wider"
                    >ASSO.N.A.M.</span>
                  </>
                )}
                <div className="relative flex flex-1 flex-col gap-4 p-4">
                  <div className="flex flex-wrap items-start justify-between gap-2">
                    <div className="flex min-w-0 flex-wrap items-center gap-2">
                      {!appleOro && !appleConnessioni && (
                        <img className="h-9 w-14 shrink-0 object-contain" src={appleAssonamLogo} alt="Logo ASSO.N.A.M." />
                      )}
                      {appleClubLogo && (
                        <img className="h-9 w-16 shrink-0 object-contain" src={appleClubLogo} alt="Logo associazione" />
                      )}
                    </div>
                    <div className={`min-w-[6rem] flex-1 ${applePoster ? "text-right" : "self-center"}`}>
                      {applePoster && (
                        <p className="text-[10px] font-semibold uppercase" style={{ color: appleLabel }}>Anno 2027</p>
                      )}
                      <p className="break-words text-sm font-semibold">{applePreviewTitle}</p>
                    </div>
                  </div>
                  <div>
                    <p className="text-xs font-semibold uppercase" style={{ color: appleLabel }}>Socio</p>
                    <p className="text-xl font-semibold">Nome Cognome</p>
                  </div>
                  <div className={`grid gap-3 ${applePoster
                    ? "flex-1 auto-rows-max grid-cols-1 content-between"
                    : "grid-cols-[3fr_2fr]"}`}>
                    <div className="min-w-0">
                      <p className="text-xs font-semibold uppercase" style={{ color: appleLabel }}>Associazione</p>
                      <p className="break-words text-sm">{org?.name}</p>
                    </div>
                    <div
                      className={isOroPoster ? "justify-self-start rounded-lg px-2.5 py-1.5" : undefined}
                      style={isOroPoster ? { backgroundColor: appleBackground } : undefined}
                    >
                      <p className="text-xs font-semibold uppercase" style={{ color: appleLabel }}>Tessera</p>
                      <p className="text-sm">N. 027314</p>
                    </div>
                  </div>
                </div>
              </div>
              <p className="mt-3 text-xs leading-relaxed text-[var(--oa-muted)]">
                {applePoster
                  ? "Il layout a tutta altezza è disponibile sui dispositivi compatibili. Gli altri mostrano il formato compatto."
                  : "Apple Wallet adatta campi e immagini in base al dispositivo."}
              </p>
            </aside>
          </fieldset>

          {appleWalletFeedback && (
            <p
              className={`text-sm font-medium ${appleWalletFeedback.error ? "text-rose-700" : "text-emerald-700"}`}
              role={appleWalletFeedback.error ? "alert" : "status"}
            >
              {appleWalletFeedback.message}
            </p>
          )}
          <div className="flex justify-end border-t border-[var(--oa-line)] pt-5">
            <button type="submit" className="btn-primary inline-flex items-center gap-2" disabled={appleWalletSaving}>
              {appleWalletSaving && <Spinner />}
              {appleWalletSaving ? "Salvataggio…" : "Salva modifiche Apple Wallet"}
            </button>
          </div>
        </form>
      )}
    </div>
  );
};

export default OrgAdminSettings;
