import { lazy, type ReactNode } from "react";
import { act, fireEvent, render, screen, within } from "@testing-library/react";
import { Link, MemoryRouter, Route, Routes, useLocation } from "react-router-dom";
import { afterEach, beforeEach, describe, expect, it, vi } from "vitest";
import Layout from "./Layout";

const platform = vi.hoisted(() => ({ affiliazioneEnabled: true }));
vi.mock("../hooks/useStatePlatformCapabilities", () => ({
  useStatePlatformCapabilities: () => ({ capabilities: platform }),
}));
vi.mock("framer-motion", () => ({
  AnimatePresence: ({ children }: { children: ReactNode }) => <>{children}</>,
  motion: { div: ({ children }: { children: ReactNode }) => <div>{children}</div> },
}));
vi.mock("./motion/MotionProvider", () => ({ default: ({ children }: { children: ReactNode }) => <>{children}</> }));
vi.mock("./public/usePublicMotion", () => ({ usePublicMotion: () => undefined }));
vi.mock("./public/InstallAppPrompt", () => ({ default: () => null }));
vi.mock("./theme/ThemeProvider", () => ({ useTheme: () => ({ resolvedTheme: "light" }) }));
vi.mock("./theme/ThemeToggle", () => ({ default: () => <button type="button">Cambia tema</button> }));
vi.mock("../lib/api", () => ({ fetchWhoAmI: async () => ({ authenticated: false }) }));

function Content() {
  const location = useLocation();
  return <div><output aria-label="Pagina corrente">{location.pathname}</output>
    <Link to="/forms/demo">Apri modulo</Link><Link to="/contatti">Apri pagina pubblica</Link>
  </div>;
}
function showPage(path: string) {
  return render(<MemoryRouter initialEntries={[path]}><Routes><Route element={<Layout />}>
    <Route path="*" element={<Content />} />
  </Route></Routes></MemoryRouter>);
}

beforeEach(() => {
  vi.stubEnv("VITE_ANNUAL_PLATFORM_PREVIEW", "false");
  platform.affiliazioneEnabled = true;
  Object.defineProperty(window, "matchMedia", { configurable: true, value: vi.fn((query: string) => ({
    matches: query === "(prefers-reduced-motion: reduce)", media: query,
    addEventListener: vi.fn(), removeEventListener: vi.fn(), addListener: vi.fn(), removeListener: vi.fn(),
  })) });
});

afterEach(() => {
  vi.unstubAllEnvs();
});

describe("Layout: visibilità dell’intestazione pubblica", () => {
  it.each(["/forms/demo", "/org-admin/login"])("mostra %s senza intestazione pubblica", async path => {
    showPage(path);
    expect(await screen.findByLabelText("Pagina corrente")).toHaveTextContent(path);
    expect(screen.queryByRole("banner")).not.toBeInTheDocument();
  });

  it("mostra l’intestazione passando dal modulo alla pagina pubblica", async () => {
    showPage("/forms/demo");
    fireEvent.click(screen.getByRole("link", { name: "Apri pagina pubblica" }));
    expect(await screen.findByRole("banner")).toBeInTheDocument();
    fireEvent.click(screen.getByRole("link", { name: "Apri modulo" }));
    expect(screen.getByLabelText("Pagina corrente")).toHaveTextContent("/forms/demo");
    expect(screen.queryByRole("banner")).not.toBeInTheDocument();
  });
});

describe("Navigazione pubblica ASSO.N.A.M.", () => {
  it("mantiene navigazione e piè di pagina mentre si scarica il modulo della pagina", async () => {
    let finish!: (value: { default: () => ReactNode }) => void;
    const DelayedPage = lazy(() => new Promise<{ default: () => ReactNode }>(resolve => { finish = resolve; }));
    render(<MemoryRouter initialEntries={["/contatti"]}><Routes><Route element={<Layout />}>
      <Route path="/contatti" element={<DelayedPage />} />
    </Route></Routes></MemoryRouter>);

    expect(screen.getByRole("banner")).toHaveClass("public-header");
    expect(screen.getByRole("contentinfo")).toBeInTheDocument();
    expect(screen.getByRole("status")).toHaveTextContent("Apertura della pagina");
    await act(async () => finish({ default: () => <h1>Contatti</h1> }));
    expect(await screen.findByRole("heading", { name: "Contatti" })).toBeVisible();
    expect(screen.queryByRole("status")).not.toBeInTheDocument();
  });

  it("distingue i percorsi per associazioni e soci e indica la pagina attiva", async () => {
    showPage("/contatti");

    const header = within(await screen.findByRole("banner"));
    expect(header.getByRole("link", { name: "ASSO.N.A.M. · Home" })).toHaveTextContent("ASSO.N.A.M.");
    expect(header.getByText("Associazione Nazionale Arti e Mestieri")).toBeInTheDocument();

    const desktopMenu = header.getByRole("navigation", { name: "Navigazione principale" });
    fireEvent.click(header.getByRole("button", { name: "Apri menu" }));
    const mobileMenu = header.getByRole("navigation", { name: "Navigazione principale mobile" });
    const footer = screen.getByRole("contentinfo");

    for (const section of [desktopMenu, mobileMenu]) {
      const links = within(section);
      expect(links.getByRole("link", { name: "Per le associazioni" })).toHaveAttribute("href", "/affiliazione");
      expect(links.getByRole("link", { name: "Per i soci" })).toHaveAttribute("href", "/associazioni");
      expect(links.getByRole("link", { name: "Contatti" })).toHaveAttribute("aria-current", "page");
      expect(links.getByRole("link", { name: "Area riservata" })).toHaveAttribute("href", "/login");
      expect(links.queryByRole("link", { name: "Servizi" })).not.toBeInTheDocument();
    }

    expect(within(footer).getByRole("link", { name: "Affiliazione" })).toHaveAttribute("href", "/affiliazione");
    expect(within(footer).getByRole("link", { name: "Associazioni" })).toHaveAttribute("href", "/associazioni");
    expect(within(footer).getByText("ASSO.N.A.M.")).toBeInTheDocument();
    expect(within(footer).getByText(/Associazione Nazionale Arti e Mestieri/)).toBeInTheDocument();

    fireEvent.keyDown(document, { key: "Escape" });
    expect(header.queryByRole("navigation", { name: "Navigazione principale mobile" })).not.toBeInTheDocument();
    expect(header.getByRole("button", { name: "Apri menu" })).toHaveFocus();
  });

  it("rimanda alle informazioni per le associazioni quando l’affiliazione online è chiusa", async () => {
    platform.affiliazioneEnabled = false;
    showPage("/condizioni-affiliazione");

    const navigation = within(await screen.findByRole("navigation", { name: "Navigazione principale" }));
    const affiliation = navigation.getByRole("link", { name: "Per le associazioni" });
    expect(affiliation).toHaveAttribute("href", "/affiliazione-info");
    expect(affiliation).toHaveAttribute("aria-current", "location");
  });
});

describe("Identità annuale nelle schermate di accesso", () => {
  it("con flag spento mantiene la pagina di accesso nel layout pubblico", async () => {
    showPage("/login");

    expect(await screen.findByRole("banner")).toHaveClass("public-header");
    expect(screen.queryByRole("complementary", { name: "Edizione 2027" })).not.toBeInTheDocument();
  });

  it("usa la cornice con artwork sul recupero e torna al layout pubblico su Contatti", async () => {
    vi.stubEnv("VITE_ANNUAL_PLATFORM_PREVIEW", "true");
    showPage("/recupera-password");

    const header = within(await screen.findByRole("banner"));
    expect(header.getByRole("link", { name: "ASSO.N.A.M. · Home" })).toHaveAttribute("href", "/");
    expect(header.getByRole("button", { name: "Cambia tema" })).toBeVisible();
    const artwork = screen.getByRole("complementary", { name: "Edizione 2027" });
    expect(within(artwork).getByText("Connessioni.")).toBeVisible();
    expect(within(artwork).getByText("Strade diverse. Un futuro comune.")).toBeVisible();
    expect(artwork.querySelector("picture img")).toHaveAttribute("src", expect.stringContaining("login.webp"));
    expect(screen.queryByRole("contentinfo")).not.toBeInTheDocument();

    fireEvent.click(screen.getByRole("link", { name: "Apri pagina pubblica" }));
    expect(await screen.findByRole("banner")).toHaveClass("public-header");
    expect(screen.getByLabelText("Pagina corrente")).toHaveTextContent("/contatti");
    expect(screen.queryByRole("complementary", { name: "Edizione 2027" })).not.toBeInTheDocument();
    expect(screen.getByRole("contentinfo")).toBeInTheDocument();
  });
});
