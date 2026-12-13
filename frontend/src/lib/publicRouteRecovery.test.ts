import { afterEach, beforeEach, expect, it, vi } from "vitest";
import { reservePublicRouteReload, trackPublicRoutePreloadFailure } from "./publicRouteRecovery";

const expiredChunk = () => new TypeError("Failed to fetch dynamically imported module");

beforeEach(() => {
  window.history.replaceState(null, "", "/login?personal=1#accesso");
  window.sessionStorage.clear();
  vi.spyOn(window.navigator, "onLine", "get").mockReturnValue(true);
});

afterEach(() => {
  delete document.documentElement.dataset.unsavedChanges;
  vi.restoreAllMocks();
});

it("reserves one reload for a missing module and lets a later failure recover again", () => {
  const now = vi.spyOn(Date, "now").mockReturnValue(100_000);
  expect(reservePublicRouteReload(expiredChunk())).toBe(true);
  expect(reservePublicRouteReload(expiredChunk())).toBe(false);
  now.mockReturnValue(160_001);
  expect(reservePublicRouteReload(expiredChunk())).toBe(true);
  expect(window.location.search + window.location.hash).toBe("?personal=1#accesso");
});

it("leaves application errors and other routes to the normal error screen", () => {
  expect(reservePublicRouteReload(new TypeError("Cannot read properties of undefined"))).toBe(false);
  expect(reservePublicRouteReload(new TypeError("Load failed"))).toBe(false);
  window.history.replaceState(null, "", "/forms/circolo/iscrizione");
  expect(reservePublicRouteReload(expiredChunk())).toBe(false);
});

it.each(["/auth/verify?token=legacy&role=member", "/wallet/google/add"])(
  "recovers a stale chunk on the old Google Wallet path %s",
  (path) => {
    window.history.replaceState(null, "", path);
    expect(reservePublicRouteReload(expiredChunk())).toBe(true);
    expect(window.location.pathname + window.location.search).toBe(path);
  },
);

it("recognizes the Safari failure only when Vite reported it during module loading", () => {
  const error = new TypeError("Load failed");
  trackPublicRoutePreloadFailure(Object.assign(new Event("vite:preloadError"), { payload: error }));
  expect(reservePublicRouteReload(error)).toBe(true);
});

it("preserves the form guard even if the boundary already unmounted the form", () => {
  const error = expiredChunk();
  document.documentElement.dataset.unsavedChanges = "true";
  trackPublicRoutePreloadFailure(Object.assign(new Event("vite:preloadError"), { payload: error }));
  delete document.documentElement.dataset.unsavedChanges;
  expect(reservePublicRouteReload(error)).toBe(false);
});

it("keeps the normal retry action while offline or when storage is unavailable", () => {
  vi.spyOn(window.navigator, "onLine", "get").mockReturnValue(false);
  expect(reservePublicRouteReload(expiredChunk())).toBe(false);
  vi.spyOn(window.navigator, "onLine", "get").mockReturnValue(true);
  vi.spyOn(Storage.prototype, "setItem").mockImplementation(() => { throw new Error("Storage blocked"); });
  expect(reservePublicRouteReload(expiredChunk())).toBe(false);
});
