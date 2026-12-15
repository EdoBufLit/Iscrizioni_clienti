import { useEffect, useRef } from "react";

const DEFAULT_THRESHOLD_MS = 5 * 60_000;

/** Revalidate an authenticated session on reconnect, foreground and periodic checks. */
export function useSessionRevalidation(
  revalidate: () => void,
  options: { thresholdMs?: number; intervalMs?: number } = {},
): void {
  const callbackRef = useRef(revalidate);
  callbackRef.current = revalidate;
  const thresholdMs = options.thresholdMs ?? DEFAULT_THRESHOLD_MS;
  const intervalMs = options.intervalMs ?? DEFAULT_THRESHOLD_MS;

  useEffect(() => {
    let lastCheck = Date.now();
    const run = () => {
      lastCheck = Date.now();
      callbackRef.current();
    };
    const onForeground = () => {
      if (Date.now() - lastCheck >= thresholdMs) run();
    };
    const onVisibility = () => {
      if (!document.hidden) onForeground();
    };
    const timer = window.setInterval(() => {
      if (!document.hidden) run();
    }, intervalMs);

    window.addEventListener("focus", onForeground);
    window.addEventListener("online", run);
    document.addEventListener("visibilitychange", onVisibility);
    return () => {
      window.clearInterval(timer);
      window.removeEventListener("focus", onForeground);
      window.removeEventListener("online", run);
      document.removeEventListener("visibilitychange", onVisibility);
    };
  }, [thresholdMs, intervalMs]);
}
