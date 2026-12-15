// Loads an existing build and uses an externally supplied Playwright installation.
const { existsSync } = require("node:fs");
const { resolve, sep } = require("node:path");
const { performance } = require("node:perf_hooks");

const [distArgument, playwrightModule, sampleArgument = "12"] = process.argv.slice(2);
const samples = Number(sampleArgument);
if (!distArgument || !playwrightModule || !Number.isInteger(samples) || samples < 1) {
  throw new Error("Usage: node scripts/measure_org_admin_navigation.cjs <dist> <playwright-module-dir> [samples]");
}
const { chromium } = require(resolve(playwrightModule));
const dist = resolve(distArgument);
const origin = "https://assonam.test.invalid";
const wait = (ms) => new Promise((done) => setTimeout(done, ms));
const period = { start: "2026-12-01", end: "2026-12-14", points: [] };
const admin = {
  id: 1, org_id: 1, email: "example@example.invalid", role: "org_admin",
  organization: { id: 1, name: "Fixture", slug: "fixture", communications_enabled: true },
};

async function measure(browser, prefetch) {
  const context = await browser.newContext({ serviceWorkers: "block", viewport: { width: 1366, height: 840 } });
  const page = await context.newPage();
  let attendanceChunkRequests = 0;
  const errors = [];
  page.on("pageerror", (error) => errors.push(error.message));
  await context.route("**/*", async (route) => {
    const request = route.request();
    const url = new URL(request.url());
    if (url.origin !== origin) return route.abort();
    if (request.resourceType() === "document") return route.fulfill({ path: resolve(dist, "index.html") });
    if (url.pathname.startsWith("/api/") || url.pathname === "/version") {
      await wait(120);
      if (url.pathname === "/api/org-admin/attendances") return route.fulfill({ json: {
        items: [{ id: 1, member_name: "Presenza di prova", card_no: 123, checked_in_at: "2026-12-14T20:00:00Z" }],
        total: 1,
      } });
      return route.fulfill({ json: url.pathname.endsWith("/auth/me") ? admin : {
        items: [], total: 0, entries: [], available_months: [], active: false, enabled: false,
        unread_count: 0, periods: { day: period, week: period, month: period },
      } });
    }
    const asset = resolve(dist, "." + url.pathname);
    if (!asset.startsWith(dist + sep) || !existsSync(asset)) return route.abort();
    if (/OrgAdminAttendance-.*\.js$/.test(asset)) {
      attendanceChunkRequests++;
      await wait(400);
    }
    return route.fulfill({ path: asset });
  });

  async function visit() {
    const link = page.locator('aside.org-admin-sidebar a[href="/org-admin/presenze"]').first();
    const before = attendanceChunkRequests;
    if (prefetch) {
      await link.focus();
      await wait(500);
    }
    const prefetched = attendanceChunkRequests - before;
    await link.evaluate((node) => {
      const sidebar = node.closest("aside");
      window.navigationSample = { hiddenFrames: 0, started: performance.now(), done: false };
      function frame() {
        const sample = window.navigationSample;
        if (sample.done) return;
        if (!sidebar.offsetWidth) sample.hiddenFrames++;
        if ([...document.querySelectorAll(".org-admin-attendance-live li span")].some((element) =>
          element.offsetWidth && element.textContent.trim() === "Presenza di prova")) {
          sample.elapsedMs = performance.now() - sample.started;
          sample.done = true;
          sample.sameMenu = sidebar === document.querySelector("aside.org-admin-sidebar");
        } else {
          requestAnimationFrame(frame);
        }
      }
      requestAnimationFrame(frame);
      node.click();
    });
    try {
      await page.waitForFunction(() => window.navigationSample.done, undefined, { timeout: 5000 });
    } catch (error) {
      throw new Error(`Navigation did not render the fixture attendance at ${new URL(page.url()).pathname}. ${errors.join(" ")}`, { cause: error });
    }
    return { ...await page.evaluate(() => window.navigationSample), prefetched };
  }

  try {
    await page.goto(origin + "/org-admin");
    await page.getByText("Fixture", { exact: true }).first().waitFor();
    const cold = await visit();
    await page.locator('aside.org-admin-sidebar a[href="/org-admin"]').first().evaluate((node) => node.click());
    await page.getByRole("heading", { name: "Panoramica" }).waitFor();
    const warm = prefetch ? null : await visit();
    if (errors.length) throw new Error(errors.join("\n"));
    return { cold, warm };
  } finally {
    await context.close();
  }
}

function summary(rows) {
  const times = rows.map((row) => row.elapsedMs).sort((a, b) => a - b);
  const percentile = (q) => Math.round(times[Math.ceil(q * times.length) - 1]);
  return {
    samples: rows.length, p75Ms: percentile(0.75), p95Ms: percentile(0.95),
    maxHiddenFrames: Math.max(...rows.map((row) => row.hiddenFrames)),
    sameMenu: rows.every((row) => row.sameMenu),
    focusStartedChunk: rows.filter((row) => row.prefetched > 0).length,
  };
}

async function main() {
  const browser = await chromium.launch();
  const started = performance.now();
  try {
    const rows = { cold: [], warm: [], focus: [] };
    for (let run = 0; run < samples; run++) {
      const { cold, warm } = await measure(browser, false);
      rows.cold.push(cold);
      rows.warm.push(warm);
      rows.focus.push((await measure(browser, true)).cold);
    }
    console.log(JSON.stringify({
      browser: browser.version(), elapsedSeconds: Math.round((performance.now() - started) / 1000),
      ...Object.fromEntries(Object.entries(rows).map(([name, data]) => [name, summary(data)])),
    }, null, 2));
  } finally {
    await browser.close();
  }
}
main().catch((error) => { console.error(error); process.exitCode = 1; });
