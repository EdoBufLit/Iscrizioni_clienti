// Playwright is a test tool, never imported by the production SPA.
const { chromium } = require("playwright");
const fs = require("node:fs");
const assert = require("node:assert/strict");
const { url, cookies } = JSON.parse(fs.readFileSync(0, "utf8"));
const out = "test-results/modulistica";
fs.mkdirSync(out, { recursive: true });
const sizes = [
  [360, 800],
  [390, 844],
  [430, 932],
  [768, 1024],
  [820, 1180],
  [1024, 768],
  [1180, 820],
  [1366, 768],
  [1440, 900],
  [1920, 1080],
];
(async () => {
  const browser = await chromium.launch();
  const ctx = await browser.newContext({
    viewport: { width: 1440, height: 900 },
    locale: "it-IT",
    serviceWorkers: "block",
  });
  await ctx.addCookies([cookies[0]]);
  await ctx.addInitScript(() =>
    localStorage.setItem("onboarding_tour_org_admin", "completed"),
  );
  const page = await ctx.newPage();
  page.setDefaultTimeout(9000);
  const errors = [];
  page.on("pageerror", (err) => errors.push(err.message));
  page.on("response", (r) => {
    if (r.status() >= 400 && r.url().includes("modulistica"))
      console.log(r.status(), r.url());
  });
  const btn = (name) => page.getByRole("button", { name, exact: true });
  const base = url + "/org-admin/modulistica";
  const ready = () => page.locator(".md-page").waitFor();
  async function shots(view) {
    for (const [width, height] of sizes) {
      await page.setViewportSize({ width, height });
      await page.evaluate(() => document.fonts.ready);
      await page.waitForTimeout(view === "picker" ? 350 : 120);
      if (view === "empty" && width <= 430) {
        assert.ok(
          await btn("Scegli modello").evaluate((button) => {
            const r = button.getBoundingClientRect();
            return button.contains(document.elementFromPoint(r.x + r.width / 2, r.bottom - 4));
          }),
          "Scegli modello coperto " + width,
        );
      }
      if (view === "picker") {
        const confirm = await btn("Conferma (0)").boundingBox();
        assert.ok(
          confirm && confirm.y + confirm.height <= height,
          "Conferma fuori schermo " + width,
        );
      }
      const layout = await page.evaluate(() => {
        const mount = document.querySelector(".md-page");
        const problem = [
          ...mount.querySelectorAll("button,input,select"),
        ].filter((e) => {
          const box = e.getBoundingClientRect();
          return box.width && (box.x < -1 || box.right > innerWidth + 1);
        });
        return [
          document.documentElement.scrollWidth - innerWidth,
          problem.map((e) => e.textContent.slice(0, 35)),
        ];
      });
      await page.screenshot({
        path: out + "/" + view + "-" + width + ".png",
        animations: "disabled",
      });
      if (layout[0] > 1 || layout[1].length)
        errors.push(view + " " + width + " " + JSON.stringify(layout));
    }
  }
  try {
    await page.goto(base);
    await page.getByText("Ancora nessun documento").waitFor();
    await shots("empty");
    await btn("Modelli").click();
    await page.locator(".md-list").waitFor();
    await shots("catalog");
    await btn("Opzioni Attestazione di iscrizione").click();
    await btn("Duplica").click();
    await btn("Opzioni Copia di Attestazione di iscrizione").click();
    await btn("Modifica").click();
    await page.getByLabel("Nome modello").fill("Attestazione per il socio");
    await btn("Grassetto").click();
    await page.locator(".md-paper").waitFor();
    await page.locator(".md-flash").waitFor({ state: "hidden" });
    await shots("editor");
    const block = page.getByLabel("Testo del blocco");
    const original = await block.inputValue();
    await block.fill(
      "Attestazione per attività culturali e associative ".repeat(8),
    );
    for (const [width, height] of [
      [390, 844],
      [1024, 768],
      [1440, 900],
    ]) {
      await page.setViewportSize({ width, height });
      await page.waitForFunction(() => {
        const field = document.querySelector(".md-block textarea");
        return field && field.scrollHeight <= field.clientHeight + 1;
      });
    }
    await block.fill(original);
    await btn("Salva").click();
    await page.getByLabel("Cerca modelli").fill("Attestazione per il socio");
    await btn("Opzioni Attestazione per il socio").click();
    await btn("Versioni").click();
    await btn("Ripristina").click();
    await page.getByRole("dialog").waitFor({ state: "hidden" });
    await page.goto(base + "?tab=genera&model=2");
    await btn("Seleziona soci").click();
    await btn("Seleziona risultati (36)").waitFor();
    await shots("picker");
    await btn("Seleziona risultati (36)").click();
    await btn("Conferma (36)").click();
    await btn("Anteprima campione").click();
    await page.locator("canvas").waitFor();
    await shots("preview");
    await btn("Ingrandisci").click();
    await page.getByText("150%").waitFor();
    await btn("Riduci").click();
    const start = performance.now();
    await btn("Conferma e genera 36 PDF").click();
    await page.getByText("Completato · 36/36").waitFor({ timeout: 30000 });
    console.log(
      "36 individual PDF, UI including polling (ms)",
      Math.round(performance.now() - start),
    );
    const download = page.waitForEvent("download");
    await btn("Scarica ZIP").click();
    assert.equal(await (await download).failure(), null);
    await btn("Apri archivio").click();
    await page.locator(".md-list").waitFor();
    await shots("archive");
    await btn("Avanti").click();
    await page.getByText("13–24 di 36").waitFor();
    await btn("Panoramica").click();
    await page.getByText("Ultimi documenti").waitFor();
    await shots("overview");
    await page.goto(url + "/org-admin/soci/1?tab=documents");
    await page
      .getByRole("link", { name: "Genera documento", exact: true })
      .click();
    await page.getByLabel("Modello", { exact: true }).selectOption("2");
    await btn("Salva bozza").click();
    await page.getByText("Bozza salvata").waitFor();
    await btn("Anteprima").click();
    await page.locator("canvas").waitFor();
    await btn("Conferma e genera").click();
    await btn("Scarica PDF").waitFor();
    await page.setViewportSize({ width: 390, height: 844 });
    await btn("Apri archivio").click();
    await page
      .getByRole("button", { name: /Dettagli/ })
      .first()
      .click();
    await page.keyboard.press("Tab");
    assert.ok(
      await page
        .getByRole("dialog")
        .evaluate((el) => el.contains(document.activeElement)),
    );
    await page.keyboard.press("Escape");
    await page.getByRole("dialog").waitFor({ state: "hidden" });
    await page.goto(base + "?tab=genera&model=16");
    await btn("Seleziona soci").click();
    await btn("Seleziona risultati (36)").click();
    await btn("Conferma (36)").click();
    await page.getByLabel("Data assemblea").fill("2026-12-21");
    await page.getByLabel("Sede").fill("Bologna");
    await btn("Anteprima").click();
    await page.locator("canvas").waitFor();
    await btn("Conferma e genera").click();
    await btn("Scarica PDF").waitFor();
    await page.goto(base + "?tab=modelli");
    await btn("+ Nuovo modello").click();
    await page.getByLabel("Nome modello").fill("Documento da smartphone");
    await page.locator(".md-paper").waitFor();
    await page.screenshot({ path: out + "/mobile-editor.png" });
    await btn("Variabili").click();
    await page.getByLabel("Cerca variabile").fill("denominazione");
    await page.locator(".md-variable button").first().click();
    await btn("Salva").click();
    await btn("Opzioni Documento da smartphone").waitFor();
    const touch = await browser.newContext({
      isMobile: true,
      hasTouch: true,
      viewport: { width: 360, height: 800 },
      serviceWorkers: "block",
    });
    await touch.addCookies([cookies[0]]);
    await touch.addInitScript(() =>
      localStorage.setItem("onboarding_tour_org_admin", "completed"),
    );
    const mobile = await touch.newPage();
    mobile.on("pageerror", (err) => errors.push(err.message));
    await mobile.goto(base + "?tab=genera&model=2");
    const tap = (name) =>
      mobile.getByRole("button", { name, exact: true }).tap();
    await tap("Seleziona soci");
    await mobile.getByText("Filtri · stato, anno, tessera e periodo").tap();
    await mobile.getByLabel("Anno associativo").fill("2026");
    await mobile.getByLabel("Cerca socio").fill("Giulia Esempio 1");
    await tap("Seleziona risultati (3)");
    await tap("Conferma (3)");
    await tap("Anteprima campione");
    await mobile.locator("canvas").waitFor();
    await tap("Modifica");
    await mobile.getByText("3 soci", { exact: true }).waitFor();
    await touch.close();
    await ctx.clearCookies();
    await ctx.addCookies([cookies[1]]);
    await page.goto(url + "/super-admin/modulistica");
    await ready();
    await page.getByLabel("Cerca modelli").fill("Attestazione di iscrizione");
    await btn("Opzioni Attestazione di iscrizione").click();
    await btn("Anteprima").click();
    await page.locator("canvas").waitFor();
    await page.screenshot({
      path: out + "/super-catalog.png",
      animations: "disabled",
    });
    assert.deepEqual(errors, []);
    console.log("PASS Modulistica · 10 viewport · 7 viste · PostgreSQL");
  } catch (e) {
    console.log(
      "Page",
      page.url(),
      (await page.locator("body").innerText()).slice(-900),
      errors,
    );
    await page.screenshot({ path: out + "/error.png" });
    throw e;
  } finally {
    await browser.close();
  }
})().catch((e) => {
  console.error(e);
  process.exitCode = 1;
});
