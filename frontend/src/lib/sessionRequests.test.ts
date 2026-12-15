import { afterEach, expect, it, vi } from "vitest";
import { fetchMe, fetchOrgAdminMe, fetchVersion, fetchWhoAmI, type MemberProfile } from "./api";
import { invalidateSwrCache } from "./swrCache";

const profile = {
  id: 1,
  first_name: "Anna",
  last_name: "Rossi",
  email: "anna@example.test",
  phone: null,
  fiscal_code: null,
  status: "active",
  card_no: 1,
  joined_at: null,
  organization: { id: 2, name: "Club", slug: "club" },
} as MemberProfile;

afterEach(() => {
  invalidateSwrCache();
  vi.restoreAllMocks();
  vi.unstubAllGlobals();
});

it("shares one in-flight whoami request across layout and login", async () => {
  let finish!: (response: Response) => void;
  const fetchMock = vi.fn(() => new Promise<Response>((resolve) => { finish = resolve; }));
  vi.stubGlobal("fetch", fetchMock);
  const layout = fetchWhoAmI();
  const login = fetchWhoAmI();
  await Promise.resolve();
  finish(new Response(JSON.stringify({ authenticated: true, role: "member", redirect_to: "/dashboard" }), { status: 200 }));
  expect(await layout).toEqual({ authenticated: true, role: "member", redirect_to: "/dashboard" });
  expect(await login).toEqual({ authenticated: true, role: "member", redirect_to: "/dashboard" });
  expect(fetchMock).toHaveBeenCalledTimes(1);
});

it("shares one in-flight member and org-admin profile read", async () => {
  let finishMember!: (response: Response) => void;
  const fetchMock = vi.fn((input: RequestInfo | URL) => {
    const url = String(input);
    if (url.endsWith("/api/auth/me")) return new Promise<Response>((resolve) => { finishMember = resolve; });
    return Promise.resolve(new Response(JSON.stringify({ ok: true }), { status: 200 }));
  });
  vi.stubGlobal("fetch", fetchMock);
  const first = fetchMe();
  const second = fetchMe();
  await Promise.resolve();
  finishMember(new Response(JSON.stringify(profile), { status: 200 }));
  expect((await first).id).toBe(1);
  expect((await second).id).toBe(1);
  expect(fetchMock).toHaveBeenCalledTimes(1);

  let finishAdmin!: (response: Response) => void;
  const adminMock = vi.fn(() => new Promise<Response>((resolve) => { finishAdmin = resolve; }));
  vi.stubGlobal("fetch", adminMock);
  const adminFirst = fetchOrgAdminMe();
  const adminSecond = fetchOrgAdminMe();
  await Promise.resolve();
  finishAdmin(new Response(JSON.stringify({ id: 8, org_id: 2, email: "a@example.test", role: "org_admin", organization: null }), { status: 200 }));
  expect((await adminFirst).id).toBe(8);
  expect((await adminSecond).id).toBe(8);
  expect(adminMock).toHaveBeenCalledTimes(1);
});

it("shares the version during the SPA lifecycle and refreshes after invalidation", async () => {
  const fetchMock = vi.fn(async () => new Response(JSON.stringify({ version: "1.0", git_sha: "abcdef1", build_time: null }), { status: 200 }));
  vi.stubGlobal("fetch", fetchMock);
  expect((await fetchVersion()).version).toBe("1.0");
  expect((await fetchVersion()).version).toBe("1.0");
  expect(fetchMock).toHaveBeenCalledTimes(1);
  invalidateSwrCache();
  await fetchVersion();
  expect(fetchMock).toHaveBeenCalledTimes(2);
});
