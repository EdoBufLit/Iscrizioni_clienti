import { useSyncExternalStore } from "react";
import { annualEditionStartsAt, platformEdition } from "./annualEdition";

const retryInterval = 5 * 60 * 1000;
const listeners = new Set<() => void>();
let active = false;
let loading = false;
let nextCheck: ReturnType<typeof setTimeout> | undefined;

async function checkEdition() {
  if (import.meta.env.MODE === "test" || active || loading || nextCheck !== undefined) return;

  loading = true;
  let delay = retryInterval;
  try {
    const response = await fetch("/api/public/annual-edition", { cache: "no-store" });
    if (response.ok) {
      const state = await response.json();
      active = state?.year === platformEdition.year && state.active === true;
      const serverTime = Date.parse(response.headers.get("Date") ?? "");
      if (Number.isFinite(serverTime) && serverTime < annualEditionStartsAt) {
        delay = Math.min(annualEditionStartsAt - serverTime + 1_000, 2_147_483_647);
      }
    }
  } catch {
    // Keep using the currently available theme while the release endpoint is unreachable.
  } finally {
    loading = false;
  }
  if (active) {
    listeners.forEach(listener => listener());
  } else if (listeners.size) {
    nextCheck = setTimeout(() => {
      nextCheck = undefined;
      void checkEdition();
    }, delay);
  }
}

function subscribe(listener: () => void) {
  listeners.add(listener);
  void checkEdition();
  return () => {
    listeners.delete(listener);
    if (listeners.size === 0) {
      clearTimeout(nextCheck);
      nextCheck = undefined;
    }
  };
}

const getSnapshot = () => active;

export function usePublicAnnualEdition() {
  return useSyncExternalStore(subscribe, getSnapshot, getSnapshot);
}
