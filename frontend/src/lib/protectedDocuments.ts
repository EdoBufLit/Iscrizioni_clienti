import { apiFetch } from "./api";

export async function fetchProtectedDocument(path: string, signal?: AbortSignal): Promise<Blob> {
  const url = new URL(path, window.location.origin);
  if (url.origin !== window.location.origin || !url.pathname.startsWith("/api/")) {
    throw new Error("Indirizzo del documento non valido.");
  }
  const response = await apiFetch(`${url.pathname}${url.search}`, {
    credentials: "same-origin",
    cache: "no-store",
    signal,
  });
  if (response.status === 401) throw new Error("Sessione scaduta. Rientra nell’area riservata per consultare il documento.");
  if (response.status === 403) throw new Error("Non hai accesso a questo documento.");
  if (response.status === 404) throw new Error("Il documento non è più disponibile.");
  if (!response.ok) throw new Error("Impossibile caricare il documento. Riprova.");

  const file = await response.blob();
  if (!file.size || /^(?:text\/html|application\/(?:problem\+)?json)$/.test(file.type)) {
    throw new Error("Il server non ha restituito un documento valido.");
  }
  return file;
}

export function saveProtectedDocument(file: Blob, filename: string) {
  const url = URL.createObjectURL(file);
  const link = document.createElement("a");
  link.href = url;
  link.download = filename || "documento";
  document.body.append(link);
  link.click();
  link.remove();
  window.setTimeout(() => URL.revokeObjectURL(url), 1000);
}
