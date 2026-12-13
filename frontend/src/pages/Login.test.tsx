import { act, fireEvent, render, screen, within } from "@testing-library/react";
import { MemoryRouter, Route, Routes } from "react-router-dom";
import { afterEach, beforeEach, describe, expect, it, vi } from "vitest";
import { fetchWhoAmI, loginWithPassword, MemberLoginError, requestMagicLink } from "../lib/api";
import Login from "./Login";
import PasswordReset from "./PasswordReset";

vi.mock("../lib/api", async original => ({
  ...await original<typeof import("../lib/api")>(),
  fetchWhoAmI: vi.fn(), loginWithPassword: vi.fn(), requestMagicLink: vi.fn(),
}));

function mount(path = "/login") {
  return render(<MemoryRouter initialEntries={[path]}><Routes>
    <Route path="/login" element={<Login />} />
    <Route path="/recupera-password" element={<PasswordReset />} />
    <Route path="/dashboard" element={<h1>Area socio autenticata</h1>} />
    <Route path="/org-admin/login" element={<h1>Accesso amministratore</h1>} />
  </Routes></MemoryRouter>);
}

beforeEach(() => {
  vi.stubEnv("VITE_ANNUAL_PLATFORM_PREVIEW", "false");
  vi.resetAllMocks();
  vi.mocked(fetchWhoAmI).mockResolvedValue({ authenticated: true, role: "member", redirect_to: "/dashboard" });
  vi.mocked(loginWithPassword).mockResolvedValue({ status: "ok", message: "Login successful.", authenticated: true });
});

afterEach(() => {
  vi.unstubAllEnvs();
});

describe("Accesso personale da sessione riservata al club", () => {
  it("consente una nuova autenticazione esplicita senza rimbalzare nella sessione limitata", async () => {
    mount("/login?personal=1");
    await act(async () => { await Promise.resolve(); });
    expect(screen.getByRole("heading", { name: "Accedi al portale soci" })).toBeVisible();
    expect(screen.getByRole("button", { name: "Usa link via email" })).toBeVisible();
    expect(fetchWhoAmI).not.toHaveBeenCalled();
    fireEvent.change(screen.getByLabelText("Email"), { target: { value: "personale@example.com" } });
    fireEvent.change(screen.getByLabelText("Password"), { target: { value: "PersonalPassword123!" } });
    fireEvent.click(screen.getByRole("button", { name: "Accedi" }));
    expect(await screen.findByRole("heading", { name: "Area socio autenticata" })).toBeVisible();
    expect(loginWithPassword).toHaveBeenCalledExactlyOnceWith("personale@example.com", "PersonalPassword123!");
  });

  it.each(["/login", "/login?personal=0"])("preserva il redirect dell’accesso ordinario (%s)", async path => {
    mount(path);
    expect(await screen.findByRole("heading", { name: "Area socio autenticata" })).toBeVisible();
    expect(fetchWhoAmI).toHaveBeenCalledOnce();
    expect(loginWithPassword).not.toHaveBeenCalled();
  });

  it("segnala la password errata e richiede il link solo su conferma esplicita", async () => {
    vi.mocked(loginWithPassword).mockRejectedValueOnce(new MemberLoginError(401));
    vi.mocked(requestMagicLink).mockResolvedValue({ status: "ok", message: "Link requested." });
    mount("/login?personal=1");
    fireEvent.change(screen.getByLabelText("Email"), { target: { value: "socio@example.it" } });
    fireEvent.change(screen.getByLabelText("Password"), { target: { value: "errata" } });
    fireEvent.click(screen.getByRole("button", { name: "Accedi" }));

    expect(await screen.findByRole("alert")).toHaveTextContent("Password errata.");
    expect(screen.getByLabelText("Password")).toHaveAttribute("aria-invalid", "true");
    expect(requestMagicLink).not.toHaveBeenCalled();
    expect(screen.queryByRole("heading", { name: "Controlla la tua email" })).not.toBeInTheDocument();

    fireEvent.click(screen.getByRole("button", { name: "Usa link via email" }));
    expect(screen.getByLabelText("Email")).toHaveValue("socio@example.it");
    expect(requestMagicLink).not.toHaveBeenCalled();
    fireEvent.click(screen.getByRole("button", { name: "Ricevi link di accesso" }));
    expect(await screen.findByRole("heading", { name: "Controlla la tua email" })).toBeVisible();
    expect(requestMagicLink).toHaveBeenCalledExactlyOnceWith("socio@example.it");
  });

  it("ignora una verifica sessione tardiva dopo che la pagina di accesso è stata lasciata", async () => {
    let resolve!: (value: Awaited<ReturnType<typeof fetchWhoAmI>>) => void;
    vi.mocked(fetchWhoAmI).mockReturnValue(new Promise(done => { resolve = done; }));
    mount();
    fireEvent.click(screen.getByRole("link", { name: "Admin Associazione" }));
    expect(screen.getByRole("heading", { name: "Accesso amministratore" })).toBeVisible();
    await act(async () => { resolve({ authenticated: true, role: "member", redirect_to: "/dashboard" }); });
    expect(screen.getByRole("heading", { name: "Accesso amministratore" })).toBeVisible();
    expect(screen.queryByRole("heading", { name: "Area socio autenticata" })).not.toBeInTheDocument();
  });
});

describe("Login Connessioni in anteprima", () => {
  beforeEach(() => {
    vi.stubEnv("VITE_ANNUAL_PLATFORM_PREVIEW", "true");
  });

  it("mostra il nuovo accesso e conserva il menu admin e la richiesta del magic link", async () => {
    vi.mocked(requestMagicLink).mockResolvedValue({ status: "ok", message: "Link requested." });
    mount("/login?personal=1");

    expect(screen.getByRole("heading", { name: "Bentornato." })).toBeVisible();
    expect(screen.getByText("Accedi alla tua area riservata.")).toBeVisible();
    expect(screen.queryByText(/Accesso protetto per soci/)).not.toBeInTheDocument();

    const summary = screen.getByText("Accesso amministratori", { selector: "summary" });
    expect(summary.parentElement).not.toHaveAttribute("open");
    fireEvent.click(summary);
    expect(summary.parentElement).toHaveAttribute("open");
    const menu = within(screen.getByRole("navigation", { name: "Accessi amministrativi" }));
    expect(menu.getByRole("link", { name: "Admin Associazione" })).toHaveAttribute("href", "/org-admin/login");
    expect(menu.getByRole("link", { name: "Super Admin" })).toHaveAttribute("href", "/super-admin/login");

    fireEvent.change(screen.getByLabelText("Email"), { target: { value: "socio@example.it" } });
    fireEvent.click(screen.getByRole("button", { name: "Accedi senza password" }));
    expect(screen.getByRole("heading", { name: "Accedi senza password" })).toBeVisible();
    expect(screen.queryByLabelText("Password")).not.toBeInTheDocument();
    fireEvent.click(screen.getByRole("button", { name: "Ricevi link di accesso" }));

    expect(await screen.findByRole("heading", { name: "Controlla la tua email" })).toBeVisible();
    expect(screen.getByRole("status")).toHaveTextContent("riceverai un link di accesso sicuro");
    expect(requestMagicLink).toHaveBeenCalledExactlyOnceWith("socio@example.it");
    expect(loginWithPassword).not.toHaveBeenCalled();
  });

  it("porta l’email selezionata al recupero password", () => {
    mount("/login?personal=1");

    fireEvent.change(screen.getByLabelText("Email"), { target: { value: "socio+recupero@example.it" } });
    fireEvent.click(screen.getByRole("button", { name: "Password dimenticata?" }));

    expect(screen.getByRole("heading", { name: "Recupera password" })).toBeVisible();
    expect(screen.getByLabelText("Email")).toHaveValue("socio+recupero@example.it");
    expect(screen.getByText(/utilizzabile una sola volta/)).toBeVisible();
  });
});
