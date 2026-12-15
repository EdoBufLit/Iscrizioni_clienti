import { afterEach, describe, expect, it, vi } from "vitest";
import { invalidateSwrCache, readCachedApi, subscribeApiCache, withSwrCache } from "./swrCache";
import {
  fetchMemberMembership,
  fetchMemberNotifications,
  fetchOrgAdminMetrics,
  fetchOrgAdminNotifications,
  fetchOrgAdminUnreadNotificationCount,
  markMemberNotificationRead,
  markOrgAdminNotificationRead,
  orgAdminLogout,
} from "./api";

afterEach(() => { invalidateSwrCache(); vi.useRealTimers(); vi.unstubAllGlobals(); });
const deferred = <T,>() => {
  let resolve!: (value: T) => void;
  let reject!: (error: Error) => void;
  const promise = new Promise<T>((yes, no) => { resolve = yes; reject = no; });
  return { promise, resolve, reject };
};

describe("session read cache", () => {
  it("deduplicates concurrent reads, serves warm values, and publishes a background refresh", async () => {
    vi.useFakeTimers();
    const first = deferred<number>();
    const fetcher = vi.fn(() => first.promise);
    const one = withSwrCache("metrics", 30_000, fetcher);
    const two = withSwrCache("metrics", 30_000, fetcher);
    first.resolve(1);
    expect(await one).toBe(1); expect(await two).toBe(1);
    expect(fetcher).toHaveBeenCalledTimes(1);
    expect(readCachedApi("metrics")).toBe(1);
    await withSwrCache("metrics", 30_000, fetcher);
    expect(fetcher).toHaveBeenCalledTimes(1);
    vi.advanceTimersByTime(30_001);
    const fresh = deferred<number>(); fetcher.mockReturnValue(fresh.promise);
    const listener = vi.fn(); const stop = subscribeApiCache(listener);
    expect(await withSwrCache("metrics", 30_000, fetcher)).toBe(1);
    expect(await withSwrCache("metrics", 30_000, fetcher)).toBe(1);
    expect(fetcher).toHaveBeenCalledTimes(2);
    fresh.resolve(2); await fresh.promise; await Promise.resolve();
    expect(readCachedApi("metrics")).toBe(2); expect(listener).toHaveBeenCalledWith("metrics"); stop();
  });

  it("retries failed refreshes and does not swallow initial failures", async () => {
    vi.useFakeTimers();
    await withSwrCache("key", 10, async () => 1);
    vi.advanceTimersByTime(11);
    expect(await withSwrCache("key", 10, async () => { throw Error("offline"); })).toBe(1);
    await vi.runAllTimersAsync();
    expect(await withSwrCache("key", 10, async () => 2)).toBe(1);
    await vi.runAllTimersAsync();
    expect(readCachedApi("key")).toBe(2);
    await expect(withSwrCache("new", 10, async () => { throw Error("offline"); })).rejects.toThrow("offline");
  });

  it("cannot restore invalidated data after a session change or mutation", async () => {
    const old = deferred<number>();
    const request = withSwrCache("org:metrics", 30_000, () => old.promise);
    invalidateSwrCache("org:");
    await withSwrCache("org:metrics", 30_000, async () => 2);
    old.resolve(1); await request;
    expect(readCachedApi("org:metrics")).toBe(2);
  });

  it("invalidates notifications selectively and still clears everything on logout", async () => {
    let total = 1;
    let metricsFetches = 0;
    const fetchMock = vi.fn(async (input: RequestInfo | URL) => {
      const url = String(input);
      if (url.includes("/api/org-admin/metrics")) {
        metricsFetches += 1;
        return new Response(JSON.stringify({ active_members_count: total }), { status: 200 });
      }
      if (url.includes("/api/org-admin/notifications?")) {
        return new Response(JSON.stringify({ items: [], unread_count: 1 }), { status: 200 });
      }
      if (url.includes("/api/org-admin/notifications/unread-count")) {
        return new Response(JSON.stringify({ unread_count: 1 }), { status: 200 });
      }
      return new Response(JSON.stringify({ ok: true }), { status: 200 });
    });
    vi.stubGlobal("fetch", fetchMock);
    expect((await fetchOrgAdminMetrics()).active_members_count).toBe(1);
    expect((await fetchOrgAdminNotifications(20)).unread_count).toBe(1);
    expect((await fetchOrgAdminUnreadNotificationCount()).unread_count).toBe(1);
    total = 2;
    expect((await fetchOrgAdminMetrics()).active_members_count).toBe(1);
    await markOrgAdminNotificationRead(4);
    expect(readCachedApi("org-admin:notifications:20")).toBeUndefined();
    expect(readCachedApi("org-admin:unread-count")).toBeUndefined();
    expect(readCachedApi("org-admin:metrics")).toBeDefined();
    expect((await fetchOrgAdminMetrics()).active_members_count).toBe(1);
    expect(metricsFetches).toBe(1);
    await orgAdminLogout();
    expect(readCachedApi("org-admin:metrics")).toBeUndefined();
  });

  it("does not let a late notification read repopulate an invalidated feed", async () => {
    let finish!: (response: Response) => void;
    const fetchMock = vi.fn((input: RequestInfo | URL) => {
      if (String(input).includes("/api/org-admin/notifications?")) {
        return new Promise<Response>((resolve) => { finish = resolve; });
      }
      return Promise.resolve(new Response(JSON.stringify({ ok: true }), { status: 200 }));
    });
    vi.stubGlobal("fetch", fetchMock);
    const pending = fetchOrgAdminNotifications(20);
    await Promise.resolve();
    await markOrgAdminNotificationRead(4);
    finish(new Response(JSON.stringify({ items: [{ id: 1, title: "old", body: "", type: "x", is_read: false, created_at: null }], unread_count: 1 }), { status: 200 }));
    await pending;
    expect(readCachedApi("org-admin:notifications:20")).toBeUndefined();
  });

  it("invalidates only notifications after reading a member notification", async () => {
    const fetchMock = vi.fn(async (input: RequestInfo | URL) => {
      const url = String(input);
      if (url.includes("/api/member/membership")) return new Response(JSON.stringify({ current: null, renewal: null, can_renew: false }), { status: 200 });
      if (url.includes("/api/member/notifications?")) return new Response(JSON.stringify({ items: [], unread_count: 1 }), { status: 200 });
      return new Response(JSON.stringify({ ok: true }), { status: 200 });
    });
    vi.stubGlobal("fetch", fetchMock);
    await fetchMemberMembership();
    await fetchMemberNotifications({ limit: 20 });
    await markMemberNotificationRead(5);
    expect(readCachedApi("member:notifications:?limit=20")).toBeUndefined();
    expect(readCachedApi("member:membership")).toBeDefined();
  });

  it("deduplicates concurrent bell and dashboard reads of the shared notification feed", async () => {
    let finish!: (response: Response) => void;
    const fetchMock = vi.fn(() => new Promise<Response>((resolve) => { finish = resolve; }));
    vi.stubGlobal("fetch", fetchMock);
    const bell = fetchMemberNotifications({ limit: 20 });
    const home = fetchMemberNotifications({ limit: 20 });
    await Promise.resolve();
    finish(new Response(JSON.stringify({ items: [], unread_count: 0 }), { status: 200 }));
    await Promise.all([bell, home]);
    expect(fetchMock).toHaveBeenCalledTimes(1);
  });
});
