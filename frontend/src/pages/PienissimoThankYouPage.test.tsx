import { render, screen, waitFor } from "@testing-library/react";
import { MemoryRouter, Route, Routes } from "react-router-dom";
import { afterEach, describe, expect, it, vi } from "vitest";
import PienissimoThankYouPage from "./PienissimoThankYouPage";

function renderCardPage(location: string) {
  const fetchOrganization = vi.fn().mockResolvedValue(new Response(
    JSON.stringify({ name: "Circolo Collaudo", wallet_enabled: true }),
  ));
  vi.stubGlobal("fetch", fetchOrganization);
  render(
    <MemoryRouter initialEntries={[location]}>
      <Routes>
        <Route path="/associazioni/:orgSlug/tessera" element={<PienissimoThankYouPage />} />
      </Routes>
    </MemoryRouter>,
  );
  return waitFor(() => expect(screen.getByRole("heading", { name: "Circolo Collaudo" })).toBeVisible());
}

describe("Conferma tessera digitale", () => {
  afterEach(() => vi.unstubAllGlobals());

  it("offre entrambi i Wallet quando il collegamento Apple contiene la credenziale dedicata", async () => {
    await renderCardPage("/associazioni/club/tessera?card_token=qr&wallet=1#apple_wallet_token=apple.signed");
    expect(screen.getByRole("link", { name: "Aggiungi a Apple Wallet" }))
      .toHaveAttribute("href", "/api/cards/apple.signed/wallet/apple");
    expect(screen.getByRole("link", { name: "Aggiungi a Google Wallet" })).toBeVisible();
  });

  it("il token QR da solo non abilita Apple Wallet", async () => {
    await renderCardPage("/associazioni/club/tessera?card_token=qr&wallet=1");
    expect(screen.queryByRole("link", { name: "Aggiungi a Apple Wallet" })).not.toBeInTheDocument();
    expect(screen.getByRole("link", { name: "Aggiungi a Google Wallet" })).toBeVisible();
  });
});
