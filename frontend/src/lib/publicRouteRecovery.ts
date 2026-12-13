const recoveryKey = "assonam-public-route-recovery-at";
const recoveryWindow = 60_000;
const dirtyFailures = new WeakSet<Error>();
const viteFailures = new WeakSet<Error>();
const publicRoutes = /^\/(?:affiliazione|login|associazioni|auth\/verify|wallet\/google\/add)(?:\/|$)/i;
const routeLoadError = /failed to fetch dynamically imported module|error loading dynamically imported module|importing a module script failed|unable to preload css|loading (?:css )?chunk .+ failed/i;

export function trackPublicRoutePreloadFailure(event: Event) {
  const error = (event as Event & { payload?: unknown }).payload;
  if (!(error instanceof Error)) return;
  viteFailures.add(error);
  // The form guard can be unmounted before React reports the error to the boundary.
  if (document.documentElement.dataset.unsavedChanges === "true") dirtyFailures.add(error);
}

export function reservePublicRouteReload(error: Error) {
  if (!publicRoutes.test(window.location.pathname) || !navigator.onLine) return false;
  if (dirtyFailures.has(error) || document.documentElement.dataset.unsavedChanges === "true") return false;

  const isLoadError = error.name === "ChunkLoadError"
    || routeLoadError.test(error.message)
    || (viteFailures.has(error) && error.name === "TypeError" && error.message === "Load failed");
  if (!isLoadError) return false;

  // If the browser will not keep the retry marker, leave recovery to the visible retry action.
  try {
    const now = Date.now();
    const previous = window.sessionStorage.getItem(recoveryKey);
    if (previous !== null) {
      const elapsed = now - Number(previous);
      if (elapsed >= 0 && elapsed < recoveryWindow) return false;
    }
    window.sessionStorage.setItem(recoveryKey, String(now));
    return true;
  } catch {
    return false;
  }
}
