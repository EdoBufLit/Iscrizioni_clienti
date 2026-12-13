import { fireEvent, render, screen, waitFor } from "@testing-library/react";
import { MemoryRouter, Route, Routes } from "react-router-dom";
import { afterEach, beforeEach, describe, expect, it, vi } from "vitest";

import Iscrizione from "./Iscrizione";

const fetchOrganizationDetail = vi.fn();
const searchMunicipalities = vi.fn();

vi.mock("../lib/api", () => ({
  createMembershipPaymentCheckout: vi.fn(),
  fetchOrganizationDetail: (...args: unknown[]) => fetchOrganizationDetail(...args),
  joinOrganization: vi.fn(),
  registerMember: vi.fn(),
  searchMunicipalities: (...args: unknown[]) => searchMunicipalities(...args),
}));

describe("Iscrizione accessibility", () => {
  afterEach(() => vi.useRealTimers());
  beforeEach(() => {
    searchMunicipalities.mockResolvedValue([]);
    fetchOrganizationDetail.mockResolvedValue({
      id: 1,
      name: "Associazione Demo",
      slug: "demo",
      description: null,
      address_line1: null,
      address_line2: null,
      city: null,
      province: null,
      postal_code: null,
      country: null,
      email: null,
      phone: null,
      website: null,
      logo_url: null,
      is_active: true,
      has_statute: false,
      require_membership_document: false,
      membership_payment: { enabled: false, required: false, label: null, amount: null, currency: "EUR", button_label: null },
    });
  });

  it("focalizza il riepilogo errori e collega ogni campo al proprio messaggio", async () => {
    render(
      <MemoryRouter initialEntries={["/associazioni/demo/iscrizione"]}>
        <Routes>
          <Route path="/associazioni/:slug/iscrizione" element={<Iscrizione />} />
        </Routes>
      </MemoryRouter>,
    );

    await screen.findByRole("heading", { name: "Diventa socio" });
    fireEvent.click(screen.getByRole("button", { name: "Continua" }));

    const summary = await screen.findByRole("alert");
    await waitFor(() => expect(summary).toHaveFocus());
    expect(summary).toHaveTextContent("Correggi i campi indicati");

    const firstName = screen.getByRole("textbox", { name: "Nome" });
    expect(firstName).toHaveAttribute("aria-invalid", "true");
    expect(firstName).toHaveAttribute("aria-describedby", "nome-message");

    fireEvent.click(screen.getByRole("button", { name: /Nome:/ }));
    expect(firstName).toHaveFocus();
  });

  it("chiude i suggerimenti con Escape e riporta il focus al comune senza riaprirli", async () => {
    searchMunicipalities.mockResolvedValue([{ name: "Roma", code: "H501", province: "RM" }]);
    render(
      <MemoryRouter initialEntries={["/associazioni/demo/iscrizione"]}>
        <Routes>
          <Route path="/associazioni/:slug/iscrizione" element={<Iscrizione />} />
        </Routes>
      </MemoryRouter>,
    );
    const input = await screen.findByRole("combobox", { name: "Comune di nascita" });
    fireEvent.focus(input);
    fireEvent.change(input, { target: { value: "Ro" } });
    const option = await screen.findByRole("option", { name: /Roma/ });
    fireEvent.keyDown(input, { key: "ArrowDown" });
    expect(option).toHaveFocus();
    fireEvent.keyDown(option, { key: "Escape" });
    expect(input).toHaveFocus();
    expect(input).toHaveAttribute("aria-expanded", "false");
    expect(screen.queryByRole("listbox")).not.toBeInTheDocument();
  });

  it("chiede di scegliere l’indirizzo su un dominio sospetto prima di lasciare il passo Dati", async () => {
    searchMunicipalities.mockResolvedValue([{ name: "Roma", code: "H501", province: "RM" }]);
    render(
      <MemoryRouter initialEntries={["/associazioni/demo/iscrizione"]}>
        <Routes><Route path="/associazioni/:slug/iscrizione" element={<Iscrizione />} /></Routes>
      </MemoryRouter>,
    );
    await screen.findByRole("heading", { name: "Diventa socio" });
    fireEvent.change(screen.getByLabelText("Nome", { exact: true }), { target: { value: "Mario" } });
    fireEvent.change(screen.getByLabelText("Cognome"), { target: { value: "Rossi" } });
    fireEvent.change(screen.getByLabelText("Data di nascita"), { target: { value: "1985-01-01" } });
    fireEvent.change(screen.getByLabelText("Sesso"), { target: { value: "M" } });
    const municipality = screen.getByRole("combobox", { name: "Comune di nascita" });
    fireEvent.focus(municipality);
    fireEvent.change(municipality, { target: { value: "Roma" } });
    fireEvent.click(await screen.findByRole("option", { name: /Roma/ }));
    await waitFor(() => expect(screen.getByLabelText("Codice fiscale")).not.toHaveValue(""));

    const email = screen.getByRole("textbox", { name: "Indirizzo email" });
    fireEvent.change(email, { target: { value: "mario.rossi@gnail.com" } });
    fireEvent.change(screen.getByLabelText("Numero di telefono"), { target: { value: "3331234567" } });
    fireEvent.change(screen.getByLabelText("Modalità di pagamento"), { target: { value: "CASH" } });
    fireEvent.change(screen.getByLabelText("Password"), { target: { value: "password-test" } });
    expect(email).toHaveAccessibleDescription("Il dominio dell’email potrebbe contenere un refuso.");
    fireEvent.click(screen.getByRole("button", { name: "Continua" }));
    expect(email).toHaveFocus();
    expect(screen.getByRole("alert")).toHaveTextContent("Prima di continuare, scegli quale indirizzo usare.");
    expect(email).toHaveValue("mario.rossi@gnail.com");

    fireEvent.click(screen.getByRole("button", { name: "Usa mario.rossi@gmail.com" }));
    expect(email).toHaveValue("mario.rossi@gmail.com");
    fireEvent.click(screen.getByRole("button", { name: "Continua" }));
    expect(await screen.findByRole("heading", { name: "Documento di identità" })).toBeInTheDocument();
  });

  it("mostra Contanti come scelta fissa quando l'associazione attiva la modalità dedicata", async () => {
    fetchOrganizationDetail.mockResolvedValueOnce({
      id: 1,
      name: "Associazione Demo",
      slug: "demo",
      description: null,
      address_line1: null,
      address_line2: null,
      city: null,
      province: null,
      postal_code: null,
      country: null,
      email: null,
      phone: null,
      website: null,
      logo_url: null,
      is_active: true,
      has_statute: false,
      require_membership_document: false,
      cash_only_signup_payment: true,
      membership_payment: {
        enabled: false,
        required: false,
        label: null,
        amount: null,
        currency: "EUR",
        button_label: null,
      },
    });

    render(
      <MemoryRouter initialEntries={["/associazioni/demo/iscrizione"]}>
        <Routes>
          <Route path="/associazioni/:slug/iscrizione" element={<Iscrizione />} />
        </Routes>
      </MemoryRouter>,
    );

    expect(
      await screen.findByRole("status", {
        name: "Modalità di pagamento: Contanti",
      }),
    ).toBeInTheDocument();
    expect(
      screen.queryByRole("combobox", { name: "Modalità di pagamento" }),
    ).not.toBeInTheDocument();
  });

  it("annuncia la tessera selezionata come gruppo di opzioni", async () => {
    fetchOrganizationDetail.mockResolvedValueOnce({
      id: 1,
      name: "Associazione Demo",
      slug: "demo",
      description: null,
      address_line1: null,
      address_line2: null,
      city: null,
      province: null,
      postal_code: null,
      country: null,
      email: null,
      phone: null,
      website: null,
      logo_url: null,
      is_active: true,
      has_statute: false,
      require_membership_document: false,
      membership_payment: {
        enabled: false,
        required: false,
        label: null,
        amount: null,
        currency: "EUR",
        button_label: null,
      },
      membership_config: {
        custom_types_enabled: true,
        available_types: ["annual", "temporary"],
        annual_fee_amount: 20,
        temporary_fee_amount: 5,
        currency: "EUR",
        temporary_duration_value: 1,
        temporary_duration_unit: "days",
        temporary_duration_label: "1 giorno",
      },
    });

    render(
      <MemoryRouter initialEntries={["/associazioni/demo/iscrizione"]}>
        <Routes>
          <Route path="/associazioni/:slug/iscrizione" element={<Iscrizione />} />
        </Routes>
      </MemoryRouter>,
    );

    const group = await screen.findByRole("radiogroup", { name: "Tipo di tessera" });
    const annual = screen.getByRole("radio", { name: /Tessera annuale/ });
    const temporary = screen.getByRole("radio", { name: /Tessera temporanea/ });

    expect(group).toContainElement(annual);
    expect(annual).toHaveAttribute("aria-checked", "true");
    expect(temporary).toHaveAttribute("aria-checked", "false");

    fireEvent.click(temporary);

    expect(annual).toHaveAttribute("aria-checked", "false");
    expect(temporary).toHaveAttribute("aria-checked", "true");
  });
  it("non propone l’ingresso al rinnovo prima del primo gennaio 2027", async () => {
    vi.useFakeTimers({ toFake: ["Date"] });
    vi.setSystemTime(new Date("2026-12-31T22:59:59Z"));
    render(<MemoryRouter initialEntries={["/associazioni/demo/iscrizione"]}><Routes><Route path="/associazioni/:slug/iscrizione" element={<Iscrizione />} /></Routes></MemoryRouter>);
    await screen.findByRole("heading", { name: "Diventa socio" });
    expect(screen.queryByRole("button", { name: "Già socio? Rinnova la tessera" })).not.toBeInTheDocument();
  });

});
