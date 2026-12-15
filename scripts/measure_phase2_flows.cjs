// Compare production builds in Chromium with deterministic fixtures. Uses externally supplied Playwright.
const { existsSync, statSync } = require("node:fs");
const { resolve, sep } = require("node:path");
const { performance } = require("node:perf_hooks");

const [distArgument, playwrightModule] = process.argv.slice(2);
if (!distArgument || !playwrightModule) {
  throw new Error("Usage: node scripts/measure_phase2_flows.cjs <dist> <playwright-module-dir>");
}
const { chromium } = require(resolve(playwrightModule));
const dist = resolve(distArgument);
const origin = "https://assonam.test.invalid";
const wait = (ms) => new Promise((done) => setTimeout(done, ms));
const date = "2026-12-14";

const member = {
  id: 1,
  account: { id: 10, email: "member@example.invalid" },
  first_name: "Socio",
  last_name: "Prova",
  email: "member@example.invalid",
  phone: null,
  fiscal_code: null,
  status: "active",
  card_no: 123,
  card_status: "active",
  card_year: 2026,
  membership_type: "annual",
  valid_until: "2027-01-01T00:00:00Z",
  card_verification_url: "https://assonam.test.invalid/v/123",
  apple_wallet_available: false,
  joined_at: "2026-07-01",
  organization: { id: 2, name: "Circolo", slug: "circolo" },
};
const admin = {
  id: 1,
  org_id: 1,
  email: "admin@example.invalid",
  role: "org_admin",
  organization: { id: 1, name: "Fixture", slug: "fixture", accounting_enabled: false, communications_enabled: true },
};
const memberRegistry = {
  id: 77,
  full_name: "Socio Riservato",
  first_name: "Socio",
  last_name: "Riservato",
  status: "active",
  workflow_status: "active",
  organization_name: "Fixture",
  organization: { name: "Fixture", slug: "fixture" },
  email: "privato@example.invalid",
  phone: null,
  fiscal_code: null,
  joined_at: "2026-07-01",
  card_no: 123,
  card_year: 2026,
};
const period = { start: "2026-12-01", end: "2026-12-14", points: [] };
const notifications = Array.from({ length: 20 }, (_, index) => ({
  id: index + 1,
  type: "info",
  title: `Notifica ${index + 1}`,
  body: "Dettaglio",
  href: "/dashboard",
  is_read: false,
  created_at: "2026-12-14T10:00:00Z",
}));

function json(pathname, search) {
  if (pathname === "/version") return { version: "test", git_sha: "abcdef1", build_time: null };
  if (pathname === "/api/org-admin/auth/me") return admin;
  if (pathname === "/api/member/auth/me" || pathname === "/api/auth/me") return member;
  if (pathname === "/api/member/membership") return { current: { valid_through: "2027-01-01" }, renewal: null, can_renew: false };
  if (pathname === "/api/member/notifications") return { items: notifications, unread_count: 20 };
  if (pathname === "/api/org-admin/metrics") return {
    members_count: 0, total_members: 0, active_members_count: 0, cards_total: null, cards_used: null,
    cards_remaining: null, pending_requests_count: 0, documents_pending_review: 0,
  };
  if (pathname === "/api/org-admin/analytics/membership") return { periods: { day: period, week: period, month: period } };
  if (pathname === "/api/org-admin/analytics/attendance") return { enabled: false, available_months: [], entries: [] };
  if (pathname === "/api/org-admin/members") return {
    items: [],
    total: 0,
    kpis: { total: 0, active: 0, pending: 0, expired: 0, rejected: 0, documents_pending: 0, documents_rejected: 0 },
  };
  if (pathname === "/api/org-admin/membership-settings") return { card_style: {}, standard_card_design_variant: "standard" };
  if (pathname === "/api/org-admin/quotes") return {
    year: 2026, items: [], total: 0,
    kpis: { due: 0, renewed: 0, payment_pending: 0, unpaid: 0, paid_waiting_card: 0, approved_waiting_card: 0, theoretical_total: 0, collected_total: 0, outstanding_total: 0, currency: "EUR" },
  };
  if (pathname === "/api/org-admin/attendances") return { items: [], total: 0 };
  if (pathname === "/api/org-admin/communications/settings") return {
    communications_enabled: true, whatsapp_enabled: false, whatsapp_evolution_enabled: false,
    mail_from_domain: "example.invalid", sender_email_local_part: "org-1", sender_email_domain: "example.invalid",
    system_email_sender: { from_email: "noreply@assonam.invalid", from_header: "ASSONAM", reply_to: null },
  };
  if (pathname === "/api/org-admin/communications/usage") return { used: 12, included_limit: 5000, extra: 0, extra_cost_cents: 0, period_label: "dicembre 2026" };
  if (pathname === "/api/org-admin/communications/campaigns") return { items: [], total: 0 };
  if (pathname === "/api/org-admin/forms/summary") return { items: [], total: 0, field_types: [], visibility_options: [] };
  if (pathname === "/api/org-admin/notifications/unread-count") return { unread_count: 0 };
  if (pathname === "/api/org-admin/notifications") return { items: [], unread_count: 0 };
  if (pathname === "/api/org-admin/rooms") return { items: [{ id: 1, name: "Sala", is_active: true, tables_count: 0 }], total: 1 };
  if (pathname === "/api/org-admin/booking-event-series") return { items: [], total: 0 };
  if (pathname === "/api/org-admin/bookings/agenda/day") return { date, items: [], total: 0 };
  if (pathname === "/api/org-admin/bookings/agenda/summary") return { days: [] };
  if (pathname === "/api/super-admin/auth/me") return { id: 1, email: "super@example.invalid", role: "super_admin" };
  if (pathname === "/api/super-admin/organizations") return {
    items: [{ id: 1, name: "Fixture", slug: "fixture", city: null, province: null, is_active: true }],
    total: 1, page: 1, page_size: 200, total_pages: 1,
  };
  if (pathname === "/api/super-admin/members") return {
    items: [memberRegistry], total: 1, kpis: { total: 1, active: 1, pending: 0, expired: 0, rejected: 0 },
  };
  if (pathname === `/api/super-admin/members/${memberRegistry.id}`) return memberRegistry;
  if (pathname === "/api/onboarding/status") return { should_show: false };
  return { items: [], total: 0, entries: [], available_months: [], active: false, enabled: false, unread_count: 0 };
}

function delaysFor(pathname) {
  if (pathname === "/api/org-admin/communications/campaigns") return 800;
  if (pathname === "/api/super-admin/auth/me") return 250;
  if (pathname.startsWith("/api/") || pathname === "/version") return 120;
  return 0;
}

async function createContext(browser, width) {
  const context = await browser.newContext({ serviceWorkers: "block", viewport: { width, height: 900 } });
  const page = await context.newPage();
  const requests = [];
  const errors = [];
  const started = performance.now();
  page.on("pageerror", (error) => errors.push(error.message));
  page.on("request", (request) => {
    const url = new URL(request.url());
    if (url.origin !== origin) return;
    const asset = resolve(dist, "." + url.pathname);
    let bytes = null;
    if (!url.pathname.startsWith("/api/") && url.pathname !== "/version" && existsSync(asset) && statSync(asset).isFile()) bytes = statSync(asset).size;
    requests.push({ path: url.pathname, search: url.search, started: Math.round(performance.now() - started), bytes });
  });
  await context.route("**/*", async (route) => {
    const request = route.request();
    const url = new URL(request.url());
    if (url.origin !== origin) return route.abort();
    if (request.resourceType() === "document") return route.fulfill({ path: resolve(dist, "index.html") });
    if (url.pathname.startsWith("/api/") || url.pathname === "/version") {
      const delay = delaysFor(url.pathname);
      if (delay) await wait(delay);
      return route.fulfill({ json: json(url.pathname, url.search) });
    }
    const asset = resolve(dist, "." + url.pathname);
    if (!asset.startsWith(dist + sep) || !existsSync(asset)) return route.abort();
    return route.fulfill({ path: asset });
  });
  return { context, page, requests, errors, started };
}

const apiCalls = (requests, pathname) => requests.filter((request) => request.path === pathname);

async function measureOrgAdminNavigation(browser, width) {
  const { context, page, requests, errors } = await createContext(browser, width);
  try {
    await page.goto(origin + "/org-admin");
    await page.getByText("Fixture", { exact: true }).first().waitFor({ timeout: 8000 });
    await wait(250);
    const paths = ["/org-admin/presenze", "/org-admin/soci", "/org-admin/quote", "/org-admin", "/org-admin/presenze"];
    for (const path of paths) {
      const link = page.locator(`aside.org-admin-sidebar a[href="${path}"]`).first();
      if (await link.count()) await link.evaluate((node) => node.click());
      else await page.goto(origin + path);
      await page.waitForURL((url) => url.pathname === path, { timeout: 5000 }).catch(() => {});
      await wait(260);
    }
    return {
      width,
      profileRequests: apiCalls(requests, "/api/org-admin/auth/me").length,
      versionRequests: apiCalls(requests, "/version").length,
      errors,
    };
  } finally {
    await context.close();
  }
}

async function measureSuperAdmin(browser, width) {
  const { context, page, requests, errors } = await createContext(browser, width);
  try {
    await page.goto(origin + "/super-admin/soci");
    await wait(60);
    const earlyNavVisible = await page.locator("nav.sa-nav").isVisible().catch(() => false);
    const earlyGlobalLoading = await page.getByText("Caricamento...", { exact: true }).count();
    const earlyPrivateContent = await page.locator(".sa-page").count();
    await page.locator(".sa-page").waitFor({ timeout: 8000 });
    await page.getByText("Socio Riservato").first().waitFor({ timeout: 8000 });
    for (const path of ["/super-admin/associazioni", "/super-admin/soci"]) {
      await page.locator(`nav.sa-nav a[href="${path}"]`).first().evaluate((node) => node.click());
      await page.waitForURL((url) => url.pathname === path, { timeout: 5000 }).catch(() => {});
      await wait(260);
    }
    return {
      width,
      earlyNavVisible,
      earlyGlobalLoading,
      earlyPrivateContent,
      profileRequests: apiCalls(requests, "/api/super-admin/auth/me").length,
      versionRequests: apiCalls(requests, "/version").length,
      errors,
    };
  } finally {
    await context.close();
  }
}

async function measureMemberDashboard(browser, width) {
  const { context, page, requests, errors } = await createContext(browser, width);
  try {
    await page.goto(origin + "/dashboard");
    await page.getByText("Notifica 1", { exact: true }).first().waitFor({ timeout: 8000 });
    await wait(300);
    const notificationCalls = apiCalls(requests, "/api/member/notifications");
    const visibleNotifications = await page.locator(".member-home__notifications article").count();
    return {
      width,
      notificationRequests: notificationCalls.length,
      notificationSearch: notificationCalls.map((call) => call.search),
      visibleNotifications,
      profileRequests: apiCalls(requests, "/api/auth/me").length,
      errors,
    };
  } finally {
    await context.close();
  }
}

async function measureCommunications(browser, width) {
  const { context, page, requests, errors, started } = await createContext(browser, width);
  try {
    await page.goto(origin + "/org-admin/comunicazioni?tab=panoramica");
    const progress = page.getByRole("progressbar");
    await progress.waitFor({ timeout: 4000 });
    const progressAt = Math.round(performance.now() - started);
    await wait(900);
    return {
      width,
      settingsRequests: apiCalls(requests, "/api/org-admin/communications/settings").length,
      progressAtMs: progressAt,
      errors,
    };
  } finally {
    await context.close();
  }
}

async function measureOnboardingAssets(browser) {
  const { context, page, requests, errors } = await createContext(browser, 1366);
  try {
    await page.goto(origin + "/org-admin");
    await page.getByText("Fixture", { exact: true }).first().waitFor({ timeout: 8000 });
    await wait(300);
    const beforeStart = requests.filter((request) => /OnboardingTour/.test(request.path) && request.path.endsWith(".js"));
    await page.getByRole("button", { name: "Rivedi guida" }).first().click();
    await wait(1000);
    const afterStart = requests.filter((request) => /OnboardingTour/.test(request.path) && request.path.endsWith(".js"));
    return {
      beforeStart: beforeStart.map((request) => ({ path: request.path, bytes: request.bytes })),
      afterStart: afterStart.map((request) => ({ path: request.path, bytes: request.bytes })),
      errors,
    };
  } finally {
    await context.close();
  }
}

(async () => {
  const browser = await chromium.launch();
  try {
    const result = {
      browser: browser.version(),
      orgAdminNavigation: [await measureOrgAdminNavigation(browser, 1366), await measureOrgAdminNavigation(browser, 390)],
      superAdmin: [await measureSuperAdmin(browser, 1366), await measureSuperAdmin(browser, 390)],
      memberDashboard: [await measureMemberDashboard(browser, 1366), await measureMemberDashboard(browser, 390)],
      communications: [await measureCommunications(browser, 1366), await measureCommunications(browser, 390)],
      onboardingAssets: await measureOnboardingAssets(browser),
    };
    console.log(JSON.stringify(result, null, 2));
  } finally {
    await browser.close();
  }
})().catch((error) => { console.error(error); process.exitCode = 1; });
