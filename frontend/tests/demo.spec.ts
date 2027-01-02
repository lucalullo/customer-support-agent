import { mkdirSync } from "node:fs";
import { test, expect, type Page } from "@playwright/test";
import { randomUUID } from "node:crypto";
import { execFileSync } from "node:child_process";
import { resolve } from "node:path";
import { AxeBuilder } from "@axe-core/playwright";

async function ticketView(
  page: Page,
  name: string,
  width: number,
  height: number,
) {
  await page.setViewportSize({ width, height });
  await page.evaluate(() => document.fonts.ready.then(() => true));
  const size = await page.evaluate(() => document.documentElement.scrollWidth);
  expect.soft(size, name).toBeLessThanOrEqual(width);
  if (name.endsWith("-ticket") || name.endsWith("-review")) {
    const meta = page.locator(".focusCase .meta");
    expect(await meta.evaluate((e) => getComputedStyle(e).display)).toBe(
      "flex",
    );
    expect(await meta.evaluate((e) => e.scrollWidth <= e.clientWidth)).toBe(
      true,
    );
  }
  if (process.env.SUPPORT_CAPTURE === "1" && process.env.SUPPORT_TEST_PROJECT) {
    mkdirSync(resolve("../docs/images/focus-app"), { recursive: true });
    await page.screenshot({
      path: resolve("../docs/images/focus-app", name + ".png"),
      fullPage: true,
      animations: "disabled",
    });
  }
}

async function inspectView(page: Page, name: string) {
  await page.evaluate(() => document.fonts.ready.then(() => true));
  const { violations } = await new AxeBuilder({ page })
    .withTags(["wcag2a", "wcag2aa", "wcag21a", "wcag21aa"])
    .analyze();
  for (const violation of violations) {
    console.log(
      name,
      violation.id,
      violation.nodes[0]?.target,
      violation.nodes[0]?.failureSummary,
    );
  }
  expect.soft(violations, name).toHaveLength(0);
  if (process.env.SUPPORT_CAPTURE === "1" && process.env.SUPPORT_TEST_PROJECT) {
    mkdirSync(resolve("../docs/images/focus-app"), { recursive: true });
    await page.screenshot({
      path: resolve("../docs/images/focus-app", name + ".png"),
      animations: "disabled",
    });
  }
}

const prefix =
  process.env.SUPPORT_CAPTURE === "1"
    ? "support.admin"
    : "qa_" + randomUUID().slice(0, 8);
const reviewerName =
  process.env.SUPPORT_CAPTURE === "1" ? "elisa.greco" : prefix + "lead";
const password = randomUUID();
const project = process.env.SUPPORT_TEST_PROJECT;
const widths = [1440, 1024, 768, 375, 320];
function token() {
  if (process.env.SUPPORT_TEST_TOKEN) return process.env.SUPPORT_TEST_TOKEN;
  if (!project || !/^csa-v1-ui[0-9]+$/.test(project))
    throw Error("Use a fresh, isolated csa-v1-ui project");
  return execFileSync(
    "docker",
    [
      "compose",
      "-p",
      project,
      "exec",
      "-T",
      "api",
      "python",
      "-m",
      "support.bootstrap",
    ],
    { cwd: resolve(".."), encoding: "utf8" },
  ).trim();
}
async function fit(page: Page) {
  for (const width of widths) {
    await page.setViewportSize({ width, height: width < 700 ? 830 : 900 });
    await page.evaluate(() => document.fonts.ready.then(() => true));
    expect(
      await page.evaluate(() => document.documentElement.scrollWidth),
      String(width),
    ).toBeLessThanOrEqual(width);
  }
  await page.setViewportSize({ width: 1360, height: 840 });
}

test("Italian and English keyboard access on synthetic tickets", async ({
  page,
  browserName,
}) => {
  const errors: string[] = [];
  page.on("pageerror", (e) => errors.push(e.name));
  page.on("response", (r) => {
    if (r.status() >= 400 && !r.url().endsWith("/auth/me"))
      errors.push(r.status() + " " + r.url().split("?")[0]);
  });
  page.on("dialog", (dialog) => dialog.accept());
  page.setDefaultTimeout(10000);
  await page.emulateMedia({ reducedMotion: "reduce" });
  await page.goto("/");
  const user = page.locator("input[name=username]").first();
  await expect(user).toBeVisible();
  await inspectView(page, "access");
  await ticketView(page, "desktop-access", 1440, 960);
  await ticketView(page, "mobile-access", 390, 844);
  await fit(page);
  await page.keyboard.press("Tab");
  await expect(page.locator(".skip")).toBeFocused();
  await page.getByRole("button", { name: "English" }).click();
  await expect(page.locator("html")).toHaveAttribute("lang", "en");
  const setup = await page.locator("input[name=token]").count();
  if (setup) {
    await page.locator("input[name=token]").fill(token());
    await user.fill(prefix);
    await page.locator("[name=password]").fill(password);
    await page.locator("#form .primary").click();
    await expect(page.getByRole("navigation")).toBeVisible();
    await fit(page);
    await expect(
      page.getByRole("navigation").getByRole("button", { name: "Tickets" }),
    ).toHaveCount(0);
    await page.locator("main [name=username]").fill(reviewerName);
    await page.locator("main [name=password]").fill(password);
    await page.locator("main [name=role]").first().selectOption("supervisor");
    await page.locator("main form button.primary").first().click();
    await expect(
      page.getByText(reviewerName, { exact: false }).first(),
    ).toBeVisible();
    await page.getByRole("button", { name: "Knowledge", exact: true }).click();
    await page.getByRole("button", { name: "New document" }).click();
    await page.locator("[name=title]").fill("Standard delivery in Italy");
    await page.locator("[name=category]").selectOption("shipping");
    await page.locator("[name=language]").selectOption("en");
    await page
      .locator("textarea[name=body]")
      .fill(
        "Standard shipping within Italy costs €4.90 and takes 3 to 5 working days. The total is displayed at checkout.",
      );
    await page.getByRole("button", { name: "Save draft" }).click();
    await page.getByRole("button", { name: "Publish", exact: true }).click();
    await expect(page.getByText("Published", { exact: true })).toBeVisible();
    await page.getByRole("button", { name: "Sign out" }).click();
    await expect(page.locator("#form")).toBeVisible();
  } else {
    const admin = process.env.SUPPORT_TEST_ADMIN;
    if (!admin || !project?.startsWith("csa-v1-ui"))
      throw Error(
        "Use a fresh test deployment or the explicit synthetic fixture",
      );
    await user.fill(admin);
    await page
      .locator("[name=password]")
      .fill(process.env.SUPPORT_TEST_PASSWORD ?? "");
    await page.locator("#form .primary").click();
    await page.locator("main [name=username]").fill(reviewerName);
    await page.locator("main [name=password]").fill(password);
    await page.locator("main form button.primary").first().click();
    await expect(
      page.getByText(reviewerName, { exact: false }).first(),
    ).toBeVisible();
    await page.getByRole("button", { name: "Sign out" }).click();
    await expect(page.locator("#form")).toBeVisible();
  }
  await user.fill(reviewerName);
  await page.locator("[name=password]").fill(password);
  await page.locator("#form .primary").click();
  await expect(page.getByRole("heading", { name: "Overview" })).toBeVisible();
  const capture = process.env.SUPPORT_CAPTURE === "1";
  if (capture) {
    // Fresh, fictional contacts and requests for the local gallery only.
    for (const [email, subject, body, lang, level] of [
      [
        "giulia.ferri@atelier.invalid",
        "Return window for an unopened item",
        "How long do I have to return an unopened item purchased online?",
        "en",
        "normal",
      ],
      [
        "stefano.riva@studio.invalid",
        "Controllo di un doppio addebito",
        "Ho ricevuto due addebiti identici per lo stesso acquisto. Potete verificare prima di procedere?",
        "it",
        "high",
      ],
      [
        "olivia.hayes@north.invalid",
        "Account access from a new device",
        "A sign-in from an unfamiliar device just appeared on my account. Can your security team check this?",
        "en",
        "urgent",
      ],
      [
        "valeria.rossi@bottega.invalid",
        "Ritiro presso il punto vendita",
        "Vorrei ritirare un acquisto in negozio. Quali orari sono disponibili il sabato?",
        "it",
        "normal",
      ],
    ]) {
      await page.getByRole("button", { name: "New ticket" }).first().click();
      await page.locator("[name=customer]").fill(email);
      await page.locator("[name=subject]").fill(subject);
      await page.locator("[name=body]").fill(body);
      await page.locator("[name=language]").selectOption(lang);
      await page.locator("[name=priority]").selectOption(level);
      await page.getByRole("button", { name: "Create ticket" }).click();
      await expect(page.getByRole("heading", { name: subject })).toBeVisible();
      await page
        .getByRole("navigation")
        .getByRole("button", { name: "Overview" })
        .click();
      await expect(
        page.getByRole("heading", { name: "Overview" }),
      ).toBeVisible();
    }
  }
  await ticketView(page, "desktop-overview", 1440, 960);
  await ticketView(page, "mobile-overview", 390, 844);
  await page.setViewportSize({ width: 1360, height: 840 });
  await fit(page);
  await page.getByRole("button", { name: "New ticket" }).first().click();
  await page.locator("[name=customer]").fill("andrea.mancini@officina.invalid");
  const subject = "Standard shipping to Bologna";
  await page.locator("[name=subject]").fill(subject);
  await page.locator("[name=body]").fill("Standard shipping within Italy?");
  await page.locator("[name=language]").selectOption("en");
  await page.locator("[name=category]").selectOption("shipping");
  await page.getByRole("button", { name: "Create ticket" }).click();
  await expect(page.getByRole("heading", { name: subject })).toBeVisible();
  await fit(page);
  await page.getByRole("button", { name: "Analyze ticket" }).click();
  await expect(page.locator(".analysis")).toBeVisible();
  const guidance = page.locator(".analysis .nextStep");
  await expect(guidance).toContainText("save the revision for approval");
  await expect(page.locator(".analysis .estimate")).toContainText("Risk · Low");
  const draft = page.locator('textarea[name=body][maxlength="4000"]');
  await expect(draft).toHaveValue(/Standard shipping/);
  for (const width of [1440, 1024, 390, 320]) {
    await page.setViewportSize({ width, height: 900 });
    const grid = await page
      .locator(".focusCase .ticket-grid")
      .evaluate((el) => {
        const area = (cls: string) =>
          el.querySelector(cls)!.getBoundingClientRect();
        const request = area(".customerPart"),
          source = area(".sourcePart"),
          reply = area(".reply-column");
        return {
          display: getComputedStyle(el).display,
          columns: getComputedStyle(el).gridTemplateColumns.split(" ").length,
          paired:
            reply.left >= request.right &&
            Math.abs(request.top - reply.top) < 3,
          stacked: source.bottom <= reply.top + 1,
          fits: document.documentElement.scrollWidth <= window.innerWidth,
        };
      });
    expect(grid.display).toBe("grid");
    expect(grid.columns).toBe(width >= 1024 ? 2 : 1);
    expect(width >= 1024 ? grid.paired : grid.stacked).toBe(true);
    expect(grid.fits).toBe(true);
  }
  await page.setViewportSize({ width: 1360, height: 840 });
  await inspectView(page, "review");
  await ticketView(page, "desktop-ticket", 1440, 960);
  await ticketView(page, "mobile-ticket", 390, 844);
  await ticketView(page, "tablet-ticket", 768, 1024);
  await ticketView(page, "wide-ticket", 1920, 1080);
  await ticketView(page, "small-ticket", 320, 740);
  await page.setViewportSize({ width: 1360, height: 840 });
  await page.setViewportSize({ width: 390, height: 844 });
  await inspectView(page, "mobile");
  const menu = page.locator("button.openMenu");
  await menu.click();
  await expect(page.locator("dialog[open] nav button").first()).toBeVisible();
  await page.keyboard.press("Escape");
  await expect(menu).toBeFocused();
  await page.locator(".queueBtn").click();
  await expect(page.getByRole("dialog")).toBeVisible();
  await page.keyboard.press("Escape");
  await expect(page.locator(".queueBtn")).toBeFocused();
  await fit(page);
  await page
    .getByRole("combobox", { name: "Human triage" })
    .selectOption("checked");
  await page.getByRole("button", { name: "Save revision" }).click();
  await expect(guidance).toHaveCount(0);
  await page
    .locator("textarea[name=reason]")
    .fill("Verified the delivery window and the price shown at checkout.");
  const approve = page.getByRole("button", { name: "Approve", exact: true });
  await expect(approve).toBeDisabled();
  await page
    .locator('form:has([name="reason"]) input[type="checkbox"]')
    .check();
  await expect(approve).toBeEnabled();
  const saved = await draft.inputValue();
  await draft.fill(saved + " Edited");
  await expect(approve).toHaveCount(0);
  await draft.fill(saved);
  await expect(approve).toBeDisabled();
  await page
    .locator('form:has([name="reason"]) input[type="checkbox"]')
    .check();
  await page
    .locator('textarea[name="reason"]')
    .fill(
      "Verified the delivery estimate against the published shipping policy.",
    );
  await ticketView(page, "desktop-review", 1440, 960);
  await ticketView(page, "mobile-review", 390, 844);
  await page.setViewportSize({ width: 1360, height: 840 });
  await approve.click();
  await page.getByRole("button", { name: "Simulate send" }).click();
  await expect(page.locator("main .badge.SENT").first()).toHaveText(
    "Simulated",
  );
  const notes = page.locator("details").filter({
    has: page.locator("summary").filter({ hasText: "Internal notes" }),
  });
  await notes.locator("summary").focus();
  await page.keyboard.press("Enter");
  const marker =
    process.env.SUPPORT_CAPTURE === "1"
      ? "Shipping terms verified with the logistics team."
      : "<strong>Team only</strong> · Consegna simulata";
  await notes.locator("textarea[name=body]").fill(marker);
  await notes.getByRole("button", { name: "Save note" }).click();
  await expect(notes.locator("summary")).toContainText("(1)");
  if (!(await notes.locator("textarea").isVisible()))
    await notes.locator("summary").click();
  await expect(notes.getByText(marker, { exact: true })).toBeVisible();
  await expect(notes.locator(".note strong")).toHaveCount(0);
  await inspectView(page, "notes");
  await fit(page);
  await page.setViewportSize({ width: 390, height: 844 });
  await menu.click();
  await page
    .locator("dialog[open]")
    .getByRole("button", { name: "Tickets", exact: true })
    .first()
    .click();
  await expect(page.getByText(subject, { exact: true }).first()).toBeVisible();
  await expect(
    page.getByText(capture ? "5 results" : "1 result", { exact: true }),
  ).toBeVisible();
  await ticketView(page, "mobile-tickets", 390, 844);
  await expect(page.locator(".search button")).toHaveCSS(
    "white-space",
    "nowrap",
  );
  await ticketView(page, "desktop-tickets", 1440, 960);
  await fit(page);
  if (!capture && setup) {
    await page.getByRole("button", { name: "New ticket" }).first().click();
    await page.locator("[name=customer]").fill("review@support.invalid");
    await page.locator("[name=subject]").fill("Manual review of a return");
    await page.locator("[name=body]").fill("Which return label should I use?");
    await page.locator("[name=language]").selectOption("en");
    await page.locator("[name=category]").selectOption("returns");
    await page.getByRole("button", { name: "Create ticket" }).click();
    const screening = page.getByRole("combobox", { name: "Human triage" });
    const check = page.locator(".assistedPanel .reviewStatus");
    await screening.selectOption("refer");
    await page.getByRole("button", { name: "Refer without a draft" }).click();
    await expect(check).toHaveText("Supervisor review required");
    await expect(screening).toHaveValue("");
    await screening.selectOption("checked");
    await page.getByRole("button", { name: "Record without a reply" }).click();
    await expect(check).toHaveText("Checked by supervisor");
    await expect(approve).toHaveCount(0);
    await expect(page.getByRole("button", { name: "Simulate send" })).toHaveCount(0);
    await page.locator("summary").filter({ hasText: "Ticket details" }).click();
    await page.locator("select[name=status]").selectOption("RESOLVED");
    await page.getByRole("button", { name: "Save details" }).click();
    await expect(page.locator(".focusCase .badge.RESOLVED")).toBeVisible();
    await fit(page);
  }
  await page.getByRole("button", { name: "Italiano" }).click();
  await expect(page.locator("html")).toHaveAttribute("lang", "it");
  await expect(page.locator(".demo:visible").first()).toHaveText("Demo locale");
  await fit(page);
  await page.setViewportSize({ width: 390, height: 844 });
  await menu.click();
  await page
    .locator("dialog[open]")
    .getByRole("button", { name: "Analisi", exact: true })
    .click();
  await expect(page.locator(".stats")).toBeVisible();
  await inspectView(page, "metrics");
  await ticketView(page, "desktop-analytics", 1440, 960);
  await ticketView(page, "mobile-analytics", 390, 844);
  if (process.env.SUPPORT_LOAD === "1" && project?.match(/^csa-v1-ui[0-9]+$/)) {
    const durations: number[] = [];
    const failures: number[] = [];
    const began = performance.now();
    const concurrency = 8;
    await Promise.all(
      Array.from({ length: concurrency }, async () => {
        for (let n = 0; n < 25; n++) {
          const start = performance.now();
          const response = await page.request.get("/api/v1/tickets?size=25", {
            timeout: 5000,
          });
          const data = await response.json();
          if (response.status() !== 200 || data.total < 1)
            failures.push(response.status());
          durations.push(performance.now() - start);
          await response.dispose();
        }
      }),
    );
    const elapsed = performance.now() - began;
    durations.sort((a, b) => a - b);
    console.log(
      JSON.stringify({
        concurrency,
        count: durations.length,
        errors: failures.length,
        p50_ms: durations[99],
        p95_ms: durations[189],
        p99_ms: durations[197],
        elapsed_ms: elapsed,
        requests_per_second: (durations.length * 1000) / elapsed,
      }),
    );
    expect(failures).toEqual([]);
  }
  expect(errors).toEqual([]);
});
