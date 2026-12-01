import { fireEvent, render, screen } from "@testing-library/react";
import { afterEach, describe, expect, it, vi } from "vitest";
import AppleWalletButton, { appleWalletDownloadPath, MEMBER_APPLE_WALLET_PATH } from "./AppleWalletButton";

describe("Aggiungi a Apple Wallet", () => {
  afterEach(() => vi.unstubAllGlobals());

  it("usa solo il percorso locale previsto per il file PassKit", () => {
    const publicPath = "/api/cards/apple.signed-token/wallet/apple";
    expect(appleWalletDownloadPath(MEMBER_APPLE_WALLET_PATH)).toBe(MEMBER_APPLE_WALLET_PATH);
    expect(appleWalletDownloadPath(`${window.location.origin}${publicPath}`)).toBe(publicPath);
    expect(appleWalletDownloadPath(`https://example.invalid${publicPath}`)).toBeNull();
    expect(appleWalletDownloadPath("/api/cards/verify/signed-token")).toBeNull();
    expect(appleWalletDownloadPath(`${publicPath}?redirect=elsewhere`)).toBeNull();
  });

  it("comunica l’attesa e permette di riprovare quando il servizio è indisponibile", async () => {
    let finish: (value: Response) => void = () => {};
    const request = vi.fn(() => new Promise<Response>((resolve) => { finish = resolve; }));
    vi.stubGlobal("fetch", request);
    render(<AppleWalletButton href={MEMBER_APPLE_WALLET_PATH} />);

    const badge = screen.getByRole("link", { name: "Aggiungi a Apple Wallet" });
    expect(badge).toHaveAttribute("href", MEMBER_APPLE_WALLET_PATH);
    fireEvent.click(badge);
    fireEvent.click(badge);
    expect(badge).toHaveAttribute("aria-busy", "true");
    expect(screen.getByRole("status")).toHaveTextContent("Preparazione della tessera");
    expect(request).toHaveBeenCalledExactlyOnceWith(
      MEMBER_APPLE_WALLET_PATH,
      expect.objectContaining({ method: "HEAD", credentials: "same-origin", cache: "no-store" }),
    );
    finish(new Response(null, { status: 503 }));
    expect(await screen.findByRole("alert")).toHaveTextContent("temporaneamente non disponibile");
    expect(badge).toHaveAttribute("aria-busy", "false");
  });
});
