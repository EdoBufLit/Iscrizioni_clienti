import { useRef, useState, type MouseEvent } from "react";

export const MEMBER_APPLE_WALLET_PATH = "/api/me/wallet/apple/pass";

const publicPassPath = /^\/api\/cards\/[A-Za-z0-9._~-]{1,2048}\/wallet\/apple$/;

export function appleWalletDownloadPath(href?: string | null): string | null {
  if (!href) return null;
  try {
    const url = new URL(href, window.location.origin);
    if (url.origin !== window.location.origin || url.username || url.password || url.search || url.hash) return null;
    return url.pathname === MEMBER_APPLE_WALLET_PATH || publicPassPath.test(url.pathname) ? url.pathname : null;
  } catch {
    return null;
  }
}

function walletError(status: number) {
  if (status === 401) return "Accedi all’area socio per aggiungere la tessera a Apple Wallet.";
  if (status === 403 || status === 404 || status === 410) {
    return "Il collegamento a Apple Wallet non è più valido. Apri la tessera dall’area socio.";
  }
  if (status === 409) return "Puoi aggiungere a Apple Wallet solo una tessera attiva.";
  return "Apple Wallet è temporaneamente non disponibile. Riprova tra poco.";
}

export default function AppleWalletButton({ href }: { href?: string | null }) {
  const path = appleWalletDownloadPath(href);
  const downloading = useRef(false);
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState("");

  if (!path) return null;

  async function addToWallet(event: MouseEvent<HTMLAnchorElement>, passPath: string) {
    if (event.metaKey || event.ctrlKey || event.altKey || event.shiftKey) return;
    event.preventDefault();
    if (downloading.current) return;
    downloading.current = true;
    setBusy(true);
    setError("");

    try {
      const response = await fetch(passPath, {
        method: "HEAD",
        credentials: "same-origin",
        cache: "no-store",
        referrerPolicy: "no-referrer",
        redirect: "error",
      });
      if (!response.ok) {
        setError(walletError(response.status));
        return;
      }
      // Serve the pass to the browser as a navigation so iOS can open it in Wallet.
      window.location.assign(passPath);
    } catch {
      setError(walletError(503));
    } finally {
      downloading.current = false;
      setBusy(false);
    }
  }

  return (
    <div className="flex flex-col items-center gap-1">
      <a
        href={path}
        rel="noreferrer"
        className="inline-flex min-h-11 items-center rounded-lg px-1 focus-visible:outline focus-visible:outline-2 focus-visible:outline-offset-2 focus-visible:outline-[var(--theme-brand)]"
        onClick={(event) => void addToWallet(event, path)}
        aria-busy={busy}
        aria-disabled={busy || undefined}
      >
        <img
          src="/apple-wallet-badge-it.svg"
          alt="Aggiungi a Apple Wallet"
          width={139}
          height={44}
        />
      </a>
      {busy && <p className="text-center text-xs text-[var(--theme-text-muted)]" role="status">Preparazione della tessera…</p>}
      {error && <p className="text-center text-sm text-[var(--theme-danger)]" role="alert">{error}</p>}
    </div>
  );
}
