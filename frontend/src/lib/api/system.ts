// API domain module: system. Generated from the Phase 4 api.ts surface without semantic changes.
import { fetch } from "./http";
import { withSwrCache } from "../swrCache";

// ── Version ─────────────────────────────────────────────────────

export type VersionInfo = {
  version: string;
  git_sha: string | null;
  build_time: string | null;
};

export async function fetchVersion(): Promise<VersionInfo> {
  return withSwrCache("app:version", 5 * 60_000, async () => {
    const res = await fetch("/version");
    if (!res.ok) throw new Error("Failed to fetch version");
    return res.json();
  });
}
