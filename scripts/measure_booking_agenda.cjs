// Compare production builds with deterministic API delays using external Playwright.
const { existsSync } = require("node:fs");
const { resolve, sep } = require("node:path");
const { performance } = require("node:perf_hooks");

const [distArgument, playwrightModule] = process.argv.slice(2);
if (!distArgument || !playwrightModule) {
  throw new Error("Usage: node scripts/measure_booking_agenda.cjs <dist> <playwright-module-dir>");
}
const { chromium } = require(resolve(playwrightModule));
const dist = resolve(distArgument);
const origin = "https://assonam.test.invalid";
const wait = (ms) => new Promise((done) => setTimeout(done, ms));
const date = "2026-12-14";
const booking = { id: 1, status: "pending", booking_date: date, booking_time: "20:00",
  party_size: 2, customer_name: "Prenotazione di prova", room_id: null, table_id: null };
const room = { id: 1, name: "Sala di prova", is_active: true, tables_count: 0 };
const admin = { id: 1, org_id: 1, email: "example@example.invalid", role: "org_admin",
  organization: { id: 1, name: "Fixture", slug: "fixture", communications_enabled: true } };

const endpoints = {
  "/api/org-admin/forms/summary": ["forms", 100, { items: [] }],
  "/api/org-admin/rooms": ["rooms", 100, { items: [room] }],
  "/api/org-admin/booking-event-series": ["events", 100, { items: [] }],
  "/api/org-admin/bookings/agenda/day": ["day", 100, { items: [booking], total: 201, date }],
  "/api/org-admin/bookings/agenda/summary": ["summary", 450, {
    days: [{ date, total: 201, pending: 201, request_pending: 201, confirmed: 0, completed: 0, party_size: 402 }],
  }],
  "/api/org-admin/rooms/1/tables": ["tables", 100, { items: [] }],
  "/api/org-admin/rooms/1/map": ["map", 100, { room, tables: [], totals: { tables: 0 } }],
};

async function measure(browser, width) {
  const context = await browser.newContext({ serviceWorkers: "block", viewport: { width, height: 900 } });
  const page = await context.newPage();
  const started = performance.now();
  const calls = [];
  const errors = [];
  page.on("pageerror", (error) => errors.push(error.message));
  await context.route("**/*", async (route) => {
    const request = route.request();
    const url = new URL(request.url());
    if (url.origin !== origin) return route.abort();
    if (request.resourceType() === "document") return route.fulfill({ path: resolve(dist, "index.html") });
    const fixture = endpoints[url.pathname];
    if (fixture) {
      const [name, delay, json] = fixture;
      const call = { name, started: Math.round(performance.now() - started), finished: 0 };
      calls.push(call);
      await wait(delay);
      await route.fulfill({ json });
      call.finished = Math.round(performance.now() - started);
      return;
    }
    if (url.pathname.startsWith("/api/") || url.pathname === "/version") {
      return route.fulfill({ json: url.pathname.endsWith("/auth/me") ? admin : {
        items: [], total: 0, unread_count: 0, seen: true, should_show: false,
      } });
    }
    const asset = resolve(dist, "." + url.pathname);
    if (!asset.startsWith(dist + sep) || !existsSync(asset)) return route.abort();
    return route.fulfill({ path: asset });
  });
  try {
    await page.goto(origin + "/org-admin/prenotazioni?date=" + date);
    await page.getByText(booking.customer_name, { exact: true }).first().waitFor({ timeout: 8000 });
    const firstRow = Math.round(performance.now() - started);
    await page.waitForResponse(response => response.url().includes("/agenda/summary"), { timeout: 800 }).catch(() => {});
    await wait(200);
    const initial = calls.slice();
    await page.getByRole("button", { name: "Successiva" }).click();
    await page.waitForFunction(() => document.body.textContent.includes("Pagina 2"));
    await wait(600);
    const afterPage = calls.slice(initial.length);
    await page.getByRole("button", { name: "Mappa sala", exact: true }).click();
    await wait(300);
    return { width, firstRow, initial, afterPage, afterMap: calls.slice(initial.length + afterPage.length), errors };
  } finally {
    await context.close();
  }
}

(async () => {
  const browser = await chromium.launch();
  try {
    for (const width of [1366, 390]) console.log(JSON.stringify(await measure(browser, width)));
  } finally {
    await browser.close();
  }
})().catch((error) => { console.error(error); process.exitCode = 1; });
