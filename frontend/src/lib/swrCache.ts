export type CacheRole = "member" | "org-admin" | "super-admin";
type Entry<T = unknown> = { value?: T; expiresAt: number; promise?: Promise<T>; scope?: string };
const entries = new Map<string, Entry>();
const listeners = new Set<(key: string) => void>();
const roleScopes = new Map<CacheRole, string>();

function roleForKey(key: string): CacheRole | undefined {
  const match = /^(member|org-admin|super-admin):/.exec(key);
  return match?.[1] as CacheRole | undefined;
}

/** Tie private cache entries to role, identity and association, never just the cookie. */
export function bindCacheScope(role: CacheRole, id: number, orgId?: number | null): void {
  const next = `${role}:${id}:${orgId ?? ""}`;
  const previous = roleScopes.get(role);
  if (previous === next) return;
  if (previous === undefined) {
    for (const [key, entry] of entries) {
      if (roleForKey(key) === role && entry.scope === undefined) entry.scope = next;
    }
  } else {
    for (const key of entries.keys()) if (roleForKey(key) === role) entries.delete(key);
  }
  roleScopes.set(role, next);
}

function entryScope(key: string): string | undefined {
  const role = roleForKey(key);
  return role ? roleScopes.get(role) : undefined;
}

function isEntryForCurrentIdentity(key: string, entry: Entry): boolean {
  const role = roleForKey(key);
  if (!role) return true;
  return entry.scope === roleScopes.get(role);
}

export function readCachedApi<T>(key: string): T | undefined {
  const entry = entries.get(key);
  if (!entry || !isEntryForCurrentIdentity(key, entry)) return undefined;
  return entry.value as T | undefined;
}

export function subscribeApiCache(listener: (key: string) => void): () => void {
  listeners.add(listener);
  return () => { listeners.delete(listener); };
}

export function invalidateSwrCache(prefix = ""): void {
  for (const key of entries.keys()) {
    if (key.startsWith(prefix)) entries.delete(key);
  }
}

/** Deduplicated reads; stale values stay visible while a single refresh runs. */
export async function withSwrCache<T>(key: string, ttlMs: number, fetcher: () => Promise<T>, waitForRefresh = false): Promise<T> {
  let entry = entries.get(key) as Entry<T> | undefined;
  if (entry && !isEntryForCurrentIdentity(key, entry)) {
    entries.delete(key);
    entry = undefined;
  }
  if (entry?.value !== undefined && entry.expiresAt > Date.now()) return entry.value;
  if (!entry) {
    entry = { expiresAt: 0, scope: entryScope(key) };
    if (entries.size >= 128) entries.delete(entries.keys().next().value!);
    entries.set(key, entry);
  }
  const current = entry;
  if (!current.promise) {
    current.promise = Promise.resolve().then(fetcher).then(value => {
      // Invalidated requests cannot repopulate the cache of a newer session/mutation.
      if (entries.get(key) === current && isEntryForCurrentIdentity(key, current)) {
        current.value = value;
        current.expiresAt = Date.now() + ttlMs;
        current.promise = undefined;
        listeners.forEach(listener => listener(key));
      }
      return value;
    }, error => {
      if (entries.get(key) === current && isEntryForCurrentIdentity(key, current)) {
        current.promise = undefined;
        if (current.value === undefined) entries.delete(key);
      }
      throw error;
    });
  }
  if (current.value !== undefined && !waitForRefresh) {
    // A transient refresh failure retains the last value and permits the next retry.
    void current.promise.catch(() => undefined);
    return current.value;
  }
  return current.promise;
}
