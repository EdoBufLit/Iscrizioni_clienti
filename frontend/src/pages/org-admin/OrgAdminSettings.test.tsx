import { fireEvent, render, screen, waitFor, within } from "@testing-library/react";
import { MemoryRouter } from "react-router-dom";
import { beforeEach, describe, expect, it, vi } from "vitest";
import OrgAdminSettings from "./OrgAdminSettings";

const mocks = vi.hoisted(() => ({
  fetchOrg: vi.fn(),
  patchOrg: vi.fn(),
  putEmail: vi.fn(),
  uploadStatute: vi.fn(),
  uploadWalletAssets: vi.fn(),
  showToast: vi.fn(),
}));

vi.mock("../../lib/api", () => ({
  AuthError: class AuthError extends Error {},
  fetchOrgAdminOrganization: () => mocks.fetchOrg(),
  patchOrgAdminOrganization: (...args: unknown[]) => mocks.patchOrg(...args),
  putOrgAdminCommunicationSettings: (...args: unknown[]) => mocks.putEmail(...args),
  uploadOrgAdminStatute: (...args: unknown[]) => mocks.uploadStatute(...args),
  uploadOrgAdminWalletAssets: (...args: unknown[]) => mocks.uploadWalletAssets(...args),
}));

vi.mock("../../components/ui/ToastProvider", () => ({
  useToast: () => ({ showToast: mocks.showToast }),
}));

vi.mock("../../components/ui/UnsavedChangesProvider", () => ({
  useUnsavedChangesGuard: () => {},
}));

vi.mock("../../components/EnrollmentQrPanel", () => ({
  default: ({ endpoint }: { endpoint: string }) => <div data-testid="enrollment-qr-panel">{endpoint}</div>,
}));

const baseOrg = {
  id: 10,
  name: "Golden Age Club",
  slug: "golden-age-club",
  description: "Circolo culturale",
  city: "Roma",
  province: "RM",
  email: "info@goldenage.it",
  phone: "3331234567",
  website: "https://goldenage.it",
  has_statute: true,
  statute_version: "v3",
  statute_updated_at: "2026-09-01T10:00:00Z",
  statute_url: "/api/organizations/golden-age-club/statute",
  communications_enabled: true,
  sender_email_local_part: "golden-age",
  email_from_name_override: "Golden Age Segreteria",
  reply_to_email: "reply@goldenage.it",
  mail_from_domain: "assonam.it",
  wallet_bg_color: "#3A0015",
  wallet_title_override: "Golden Age Club",
  wallet_is_test_prefix: false,
  wallet_logo_url: "/static/card-logos/golden-age.png",
  wallet_hero_image_url: null,
};

const inheritedWallet = {
  source: "oro-diagonale-2027",
  apple: {
    background_color: "#F7ECDB",
    foreground_color: "#342119",
    label_color: "#724328",
    title: "Tessera associativa",
    assonam_logo_url: "/brand/assonam.png",
    club_logo_url: "/brand/club.png",
  },
  google: {
    background_color: "#F7ECDB",
    title: "Circolo San Lorenzo",
    logo_url: "/brand/inherited-wallet-logo.png",
    hero_image_url: "/brand/inherited-wallet-hero.png",
    assonam_logo_url: "/brand/assonam.png",
    club_logo_url: "/brand/club.png",
  },
};

describe("OrgAdminSettings tabbed architecture", () => {
  beforeEach(() => {
    vi.clearAllMocks();
    mocks.fetchOrg.mockResolvedValue({ ...baseOrg });
    mocks.patchOrg.mockImplementation(async (payload: Record<string, unknown>) => ({
      organization: { ...baseOrg, ...payload },
    }));
    mocks.putEmail.mockImplementation(async (payload: Record<string, unknown>) => ({
      settings: {
        ...baseOrg,
        ...payload,
      },
    }));
    mocks.uploadStatute.mockResolvedValue({
      statute_version: "v4",
      updated_at: "2026-10-29T10:00:00Z",
    });
    mocks.uploadWalletAssets.mockResolvedValue({
      wallet_logo_url: "/uploads/new-logo.png",
      wallet_hero_image_url: null,
    });
  });

  it("offers enrollment QR in settings for the authenticated organization without saving", async () => {
    render(<MemoryRouter initialEntries={["/org-admin/associazione"]}><OrgAdminSettings /></MemoryRouter>);
    await screen.findByLabelText("Nome");
    fireEvent.click(screen.getByRole("tab", { name: "QR iscrizione" }));
    expect(screen.getByTestId("enrollment-qr-panel")).toHaveTextContent("/api/org-admin/organization/enrollment-qr");
    expect(mocks.patchOrg).not.toHaveBeenCalled();
  });

  it("renders Profilo tab by default and saves profile changes", async () => {
    render(
      <MemoryRouter initialEntries={["/org-admin/associazione"]}>
        <OrgAdminSettings />
      </MemoryRouter>,
    );

    const nameInput = await screen.findByLabelText("Nome");
    expect(nameInput).toHaveValue("Golden Age Club");
    expect(screen.getByLabelText("Città")).toHaveValue("Roma");
    expect(screen.getByLabelText("Provincia")).toHaveValue("RM");

    fireEvent.change(nameInput, { target: { value: "Golden Age Speakeasy" } });
    fireEvent.click(screen.getByRole("button", { name: "Salva" }));

    await waitFor(() =>
      expect(mocks.patchOrg).toHaveBeenCalledWith(
        expect.objectContaining({ name: "Golden Age Speakeasy", city: "Roma", province: "RM" }),
      ),
    );
    expect(await screen.findByText("Dati aggiornati correttamente.")).toBeInTheDocument();
  });

  it("loads, saves and clears the venue capacity independently of the profile", async () => {
    mocks.fetchOrg.mockResolvedValue({ ...baseOrg, max_capacity: 120 });
    render(<MemoryRouter initialEntries={["/org-admin/associazione"]}><OrgAdminSettings /></MemoryRouter>);
    await screen.findByLabelText("Nome");
    fireEvent.click(screen.getByRole("tab", { name: "Capienza" }));

    const input = screen.getByRole("spinbutton", { name: "Numero massimo di persone" });
    const save = screen.getByRole("button", { name: "Salva capienza" });
    expect(input).toHaveValue(120);
    fireEvent.change(input, { target: { value: "90" } });
    fireEvent.click(save);
    expect(await screen.findByRole("status")).toHaveTextContent("Capienza aggiornata.");
    expect(mocks.patchOrg).toHaveBeenLastCalledWith({ max_capacity: 90 });

    fireEvent.change(input, { target: { value: "" } });
    fireEvent.click(save);
    expect(await screen.findByRole("status")).toHaveTextContent("Capienza aggiornata.");
    expect(mocks.patchOrg).toHaveBeenLastCalledWith({ max_capacity: null });
  });

  it("switches to Documenti tab, shows current statute v3, and uploads a new PDF", async () => {
    render(
      <MemoryRouter initialEntries={["/org-admin/associazione"]}>
        <OrgAdminSettings />
      </MemoryRouter>,
    );

    await screen.findByLabelText("Nome");
    fireEvent.click(screen.getByRole("tab", { name: /Documenti/ }));

    expect(screen.getByText("Statuto attuale: v3")).toBeInTheDocument();
    expect(screen.getByRole("link", { name: /Scarica PDF/ })).toHaveAttribute(
      "href",
      "/api/organizations/golden-age-club/statute",
    );

    const fileInput = screen.getByLabelText("Seleziona file PDF dello statuto");
    const pdfFile = new File(["%PDF-1.4"], "statuto-2026.pdf", { type: "application/pdf" });
    fireEvent.change(fileInput, { target: { files: [pdfFile] } });

    expect(screen.getByText("statuto-2026.pdf")).toBeInTheDocument();
    fireEvent.click(screen.getByRole("button", { name: "Carica" }));

    await waitFor(() => expect(mocks.uploadStatute).toHaveBeenCalledWith(pdfFile));
    expect(await screen.findByText("Statuto aggiornato (v4).")).toBeInTheDocument();
  });

  it("updates Email live preview in real time and saves communication settings", async () => {
    render(
      <MemoryRouter initialEntries={["/org-admin/associazione?tab=email"]}>
        <OrgAdminSettings />
      </MemoryRouter>,
    );

    const localPartInput = await screen.findByLabelText("Local part mittente");
    expect(screen.getByText(/Se la configurazione non è completa/)).toBeInTheDocument();
    expect(screen.getByText("Golden Age Segreteria <golden-age@assonam.it>")).toBeInTheDocument();

    fireEvent.change(localPartInput, { target: { value: "segreteria.club" } });
    expect(screen.getByText("Golden Age Segreteria <segreteria-club@assonam.it>")).toBeInTheDocument();

    fireEvent.click(screen.getByRole("button", { name: "Salva impostazioni email" }));
    await waitFor(() =>
      expect(mocks.putEmail).toHaveBeenCalledWith(
        expect.objectContaining({ sender_email_local_part: "segreteria.club" }),
      ),
    );
  });

  it("unifies Google Wallet branding and asset upload into a single save action", async () => {
    const createObjectUrlSpy = vi.spyOn(URL, "createObjectURL").mockReturnValue("blob:preview-logo");
    const revokeObjectUrlSpy = vi.spyOn(URL, "revokeObjectURL").mockImplementation(() => {});

    render(
      <MemoryRouter initialEntries={["/org-admin/associazione?tab=wallet"]}>
        <OrgAdminSettings />
      </MemoryRouter>,
    );

    const titleInput = await screen.findByLabelText("Titolo Google Wallet");
    fireEvent.change(titleInput, { target: { value: "Golden Age VIP" } });

    const logoInput = screen.getByLabelText("Logo Wallet");
    const logoFile = new File(["png"], "wallet-logo.png", { type: "image/png" });
    fireEvent.change(logoInput, { target: { files: [logoFile] } });

    fireEvent.click(screen.getByRole("button", { name: "Salva modifiche Wallet" }));

    await waitFor(() => {
      expect(mocks.patchOrg).toHaveBeenCalledWith(
        expect.objectContaining({ wallet_title_override: "Golden Age VIP" }),
      );
      expect(mocks.uploadWalletAssets).toHaveBeenCalledWith({
        logo: logoFile,
        heroImage: null,
      });
    });
    expect(await screen.findByText("Modifiche Google Wallet salvate correttamente.")).toBeInTheDocument();

    createObjectUrlSpy.mockRestore();
    revokeObjectUrlSpy.mockRestore();
  });

  it("salva solo la personalizzazione Apple Wallet e permette il ripristino dei colori automatici", async () => {
    mocks.fetchOrg.mockResolvedValue({
      ...baseOrg,
      apple_wallet_foreground_color: "#FFAA00",
      card_logo_url: "/static/card-logos/club.png",
    });
    render(
      <MemoryRouter initialEntries={["/org-admin/associazione?tab=apple-wallet"]}>
        <OrgAdminSettings />
      </MemoryRouter>,
    );

    const title = await screen.findByLabelText("Titolo tessera Apple Wallet");
    expect(screen.getByRole("img", { name: "Logo associazione" })).toHaveAttribute("src", "/static/card-logos/club.png");
    fireEvent.change(title, { target: { value: "Tessera Club" } });
    fireEvent.change(screen.getByLabelText("Colore sfondo"), { target: { value: "#112233" } });
    fireEvent.change(screen.getByLabelText("Colore testo"), { target: { value: "" } });
    fireEvent.click(screen.getByRole("button", { name: "Salva modifiche Apple Wallet" }));

    expect(await screen.findByRole("status")).toHaveTextContent("Modifiche Apple Wallet salvate correttamente.");
    expect(mocks.patchOrg).toHaveBeenCalledExactlyOnceWith({
      apple_wallet_background_color: "#112233",
      apple_wallet_foreground_color: null,
      apple_wallet_label_color: null,
      apple_wallet_title: "Tessera Club",
    });
    expect(mocks.uploadWalletAssets).not.toHaveBeenCalled();
  });

  it("mostra l’eredità Oro diagonale e salva i valori Google ereditati come null", async () => {
    mocks.fetchOrg.mockResolvedValue({
      ...baseOrg, wallet_bg_color: null, wallet_title_override: null, wallet_logo_url: null,
      wallet_branding_preview: inheritedWallet,
    });
    render(
      <MemoryRouter initialEntries={["/org-admin/associazione?tab=wallet"]}>
        <OrgAdminSettings />
      </MemoryRouter>,
    );
    const colorInput = await screen.findByLabelText("Colore sfondo Wallet");
    const titleInput = screen.getByLabelText("Titolo Google Wallet");
    expect(colorInput).toHaveValue("");
    expect(colorInput).toHaveAttribute("placeholder", "#F7ECDB");
    expect(titleInput).toHaveValue("");
    expect(titleInput).toHaveAttribute("placeholder", "Circolo San Lorenzo");
    expect(screen.getByText(/Le nuove tessere partono dal design Oro diagonale 2027/)).toBeInTheDocument();

    const preview = within(screen.getByRole("complementary", { name: "Anteprima Google Wallet" }));
    expect(preview.getByText("Circolo San Lorenzo")).toBeInTheDocument();
    expect(preview.getByRole("img", { name: "Logo Wallet in anteprima" }))
      .toHaveAttribute("src", "/brand/inherited-wallet-logo.png");
    expect(preview.getByRole("img", { name: "Immagine di apertura in anteprima" })).toHaveClass("object-contain");
    fireEvent.click(screen.getByRole("button", { name: "Salva modifiche Wallet" }));
    await waitFor(() => expect(mocks.patchOrg).toHaveBeenCalledExactlyOnceWith({
      wallet_bg_color: null, wallet_title_override: null, wallet_is_test_prefix: false,
    }));
  });

  it("usa le immagini normalizzate Google e mostra l’eredità quando si rimuovono le immagini specifiche", async () => {
    const orgWithImages = {
      ...baseOrg, wallet_branding_preview: inheritedWallet, wallet_hero_image_url: "/uploads/hero.png",
      wallet_effective_logo_url: "/brand/custom-wallet-logo.png",
      wallet_effective_hero_image_url: "/brand/custom-wallet-hero.png",
    };
    mocks.fetchOrg.mockResolvedValue(orgWithImages);
    mocks.patchOrg.mockResolvedValueOnce({
      organization: {
        ...orgWithImages, wallet_logo_url: null, wallet_hero_image_url: null,
        wallet_effective_logo_url: inheritedWallet.google.logo_url,
        wallet_effective_hero_image_url: inheritedWallet.google.hero_image_url,
      },
    });
    render(
      <MemoryRouter initialEntries={["/org-admin/associazione?tab=wallet"]}>
        <OrgAdminSettings />
      </MemoryRouter>,
    );
    const logoReset = await screen.findByRole("checkbox", { name: "Usa logo ereditato" });
    const imageReset = screen.getByRole("checkbox", { name: "Usa immagine ereditata" });
    const preview = within(screen.getByRole("complementary", { name: "Anteprima Google Wallet" }));
    const logo = preview.getByRole("img", { name: "Logo Wallet in anteprima" });
    const image = preview.getByRole("img", { name: "Immagine di apertura in anteprima" });
    expect(preview.getByText("Golden Age Club")).toBeInTheDocument();
    expect(preview.getByText("Circolo San Lorenzo")).toBeInTheDocument();
    expect(logo).toHaveAttribute("src", "/brand/custom-wallet-logo.png");
    expect(image).toHaveAttribute("src", "/brand/custom-wallet-hero.png");

    fireEvent.click(logoReset);
    fireEvent.click(imageReset);
    expect(logo).toHaveAttribute("src", "/brand/inherited-wallet-logo.png");
    expect(image).toHaveAttribute("src", "/brand/inherited-wallet-hero.png");
    fireEvent.click(screen.getByRole("button", { name: "Salva modifiche Wallet" }));
    await waitFor(() => expect(mocks.patchOrg).toHaveBeenCalledWith(
      expect.objectContaining({ clear_wallet_logo: true, clear_wallet_hero_image: true }),
    ));
    expect(await screen.findByText("Modifiche Google Wallet salvate correttamente.")).toBeInTheDocument();
    expect(screen.queryByRole("checkbox", { name: "Usa logo ereditato" })).not.toBeInTheDocument();
    expect(logo).toHaveAttribute("src", "/brand/inherited-wallet-logo.png");
    expect(mocks.uploadWalletAssets).not.toHaveBeenCalled();
  });

  it("rispetta il design Apple ereditato e ricalcola il contrasto solo per i colori non impostati", async () => {
    mocks.fetchOrg.mockResolvedValue({
      ...baseOrg, wallet_branding_preview: { ...inheritedWallet, source: "organization" },
      apple_wallet_title: "Tessera VIP", apple_wallet_label_color: "#FFDDAA",
    });
    render(
      <MemoryRouter initialEntries={["/org-admin/associazione?tab=apple-wallet"]}>
        <OrgAdminSettings />
      </MemoryRouter>,
    );
    const title = await screen.findByLabelText("Titolo tessera Apple Wallet");
    const background = screen.getByLabelText("Colore sfondo");
    const foreground = screen.getByLabelText("Colore testo");
    const labels = screen.getByLabelText("Colore etichette");
    const preview = within(screen.getByRole("complementary", { name: "Anteprima Apple Wallet" }));
    expect(screen.getByText(/Le nuove tessere riprendono il design dell’associazione/)).toBeInTheDocument();
    expect(preview.getByRole("img", { name: "Logo ASSO.N.A.M." })).toHaveClass("object-contain");
    expect(preview.getByRole("img", { name: "Logo associazione" })).toHaveAttribute("src", "/brand/club.png");
    expect(preview.getByText("Tessera VIP")).toBeInTheDocument();
    expect(foreground).toHaveAttribute("placeholder", "#342119");

    fireEvent.change(title, { target: { value: "" } });
    fireEvent.change(background, { target: { value: "#1A1A1A" } });
    expect(preview.getByText("Tessera associativa")).toBeInTheDocument();
    expect(foreground).toHaveAttribute("placeholder", "#FFFFFF");
    expect(labels).toHaveValue("#FFDDAA");
    expect(preview.getByText("Socio")).toHaveStyle({ color: "#FFDDAA" });
  });

  it("mostra l’artwork del poster Oro diagonale con il marchio nel fondo", async () => {
    mocks.fetchOrg.mockResolvedValue({
      ...baseOrg, wallet_branding_preview: inheritedWallet,
    });
    render(
      <MemoryRouter initialEntries={["/org-admin/associazione?tab=apple-wallet"]}>
        <OrgAdminSettings />
      </MemoryRouter>,
    );
    const background = await screen.findByLabelText("Colore sfondo");
    const preview = within(screen.getByRole("complementary", { name: "Anteprima Apple Wallet" }));
    const poster = preview.getByText("Nome Cognome").closest("[style*='aspect-ratio']") as HTMLElement;
    expect(poster.style.backgroundImage).toContain("/card-art/oro-diagonale-wallet-poster.png");
    expect(preview.queryByRole("img", { name: "Logo ASSO.N.A.M." })).not.toBeInTheDocument();
    expect(preview.getByText("N. 027314")).toBeInTheDocument();

    fireEvent.change(background, { target: { value: "#1A1A1A" } });
    expect(poster.style.backgroundImage).not.toContain("/card-art/oro-diagonale-wallet-poster.png");
    expect(poster).toHaveStyle({ backgroundColor: "#1A1A1A" });
    expect(preview.getByText("Nome Cognome")).toBeInTheDocument();
  });

  it("usa l’iniziale nativa Google quando il marchio è già nella grafica Oro diagonale", async () => {
    mocks.fetchOrg.mockResolvedValue({
      ...baseOrg, wallet_logo_url: null, wallet_hero_image_url: null,
      wallet_branding_preview: {
        ...inheritedWallet,
        google: { ...inheritedWallet.google, logo_url: null },
      },
    });
    render(
      <MemoryRouter initialEntries={["/org-admin/associazione?tab=wallet"]}>
        <OrgAdminSettings />
      </MemoryRouter>,
    );
    const opening = await screen.findByRole("img", { name: "Immagine di apertura in anteprima" });
    const preview = within(screen.getByRole("complementary", { name: "Anteprima Google Wallet" }));
    expect(opening).toHaveAttribute("src", "/brand/inherited-wallet-hero.png");
    expect(preview.queryByRole("img", { name: "Logo Wallet in anteprima" })).not.toBeInTheDocument();
    expect(preview.getByText("G")).toHaveAttribute("aria-hidden", "true");
  });
});
