import type { ApiError } from "../readContracts.generated";
// API domain module: http. Generated from the Phase 4 api.ts surface without semantic changes.
import { publishAuthChange } from "../authCacheSync";
import { clearMemberSnapshot } from "../memberSnapshot";
import { invalidateSwrCache } from "../swrCache";

function mutationInvalidationPrefixes(url: string): string[] | null {
  if (url.includes("/super-admin/help/")) return ["help:"];
  if (/\/member\/publications\//.test(url)) return ["member:publications"];
  if (/\/member\/bookings\//.test(url)) return ["member:bookings"];
  if (/\/(org-admin|super-admin)\/modulistica\//.test(url)) return ["modulistica:"];
  if (/\/org-admin\/notifications(?:\/|$)/.test(url)) {
    return ["org-admin:notifications:", "org-admin:unread-count"];
  }
  if (/\/member\/notifications(?:\/|$)/.test(url)) {
    return ["member:notifications:"];
  }
  if (/\/org-admin\/communications\/settings(?:[/?]|$)/.test(url)) {
    return ["org-admin:communication-settings"];
  }
  return null;
}

export async function apiFetch(input: RequestInfo | URL, init?: RequestInit): Promise<Response> {
  const method = (init?.method ?? (typeof Request !== "undefined" && input instanceof Request ? input.method : "GET")).toUpperCase();
  const mutation = method !== "GET" && method !== "HEAD";
  const url = String(input);
  const authBoundary = /\/auth\/(?:login|logout|register|verify|password-reset\/confirm)(?:[/?]|$)/.test(url)
    || /\/member\/cards\/(?:\d+\/select|link)(?:[/?]|$)/.test(url);
  const selectivePrefixes = mutation ? mutationInvalidationPrefixes(url) : null;
  const invalidateMutation = () => {
    if (selectivePrefixes === null) invalidateSwrCache();
    else selectivePrefixes.forEach(prefix => invalidateSwrCache(prefix));
  };
  if (mutation) invalidateMutation();
  if (authBoundary) { invalidateSwrCache(); clearMemberSnapshot(); }
  try {
    const response = await globalThis.fetch(input, init);
    if (authBoundary && response.ok) publishAuthChange();
    if (response.status === 401 || response.status === 403) invalidateSwrCache();
    if (response.status === 401) clearMemberSnapshot();
    return response;
  } finally {
    if (mutation) invalidateMutation();
  }
}

export const fetch = apiFetch;

export class AuthError extends Error {
  constructor(message: string) {
    super(message);
    this.name = "AuthError";
  }
}

export function resolveClientVersion(): string {
  const raw =
    import.meta.env.VITE_BUILD_SHA ||
    import.meta.env.VITE_APP_VERSION ||
    import.meta.env.MODE ||
    "dev";
  const normalized = String(raw).trim();
  return normalized || "dev";
}

const sharedAuthRequests = new Map<string, Promise<unknown>>();

export function shareAuthRequest<T>(key: string, run: () => Promise<T>): Promise<T> {
  const pending = sharedAuthRequests.get(key) as Promise<T> | undefined;
  if (pending) return pending;
  let request: Promise<T>;
  request = run().finally(() => {
    if (sharedAuthRequests.get(key) === request) sharedAuthRequests.delete(key);
  });
  sharedAuthRequests.set(key, request);
  return request;
}

export async function downloadAuthenticatedFile(
  url: string,
  fallbackFilename: string,
  fallbackError: string,
): Promise<void> {
  const res = await fetch(url, { method: "GET", credentials: "same-origin", cache: "no-store" });
  if (res.status === 401) throw new AuthError("Not authenticated");
  if (!res.ok) {
    const payload = await res.json().catch(() => null);
    throw new Error(payload?.detail ?? fallbackError);
  }

  const blob = await res.blob();
  if (!blob.size || /^(?:text\/html|application\/(?:problem\+)?json)$/.test(blob.type)) {
    throw new Error(fallbackError);
  }
  const objectUrl = window.URL.createObjectURL(blob);
  const link = document.createElement("a");
  link.href = objectUrl;
  link.download = fallbackFilename;
  document.body.appendChild(link);
  link.click();
  link.remove();
  window.URL.revokeObjectURL(objectUrl);
}

export async function parseApiErrorDetail(
  res: Response,
  fallback: string,
): Promise<string> {
  const payload: Partial<ApiError> | null = await res.json().catch(() => null);
  const requestId =
    (typeof payload?.request_id === "string" && payload.request_id.trim()
      ? payload.request_id.trim()
      : null) ||
    (res.headers.get("X-Request-Id") || "").trim() ||
    null;
  const withReference = (message: string) =>
    requestId && !message.includes("(ref:")
      ? `${message} (ref: ${requestId})`
      : message;
  const detail = payload?.detail;
  if (typeof detail === "string" && detail.trim()) {
    return withReference(detail);
  }
  if (detail && typeof detail === "object") {
    const message = (detail as { message?: unknown }).message;
    if (typeof message === "string" && message.trim()) {
      return withReference(message);
    }
    const issues = (detail as { issues?: unknown }).issues;
    if (Array.isArray(issues) && issues.length > 0) {
      const first = issues[0] as { message?: unknown };
      if (typeof first?.message === "string" && first.message.trim()) {
        return withReference(first.message);
      }
    }
  }
  return withReference(fallback);
}
