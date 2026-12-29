import { test, expect, type Page } from "@playwright/test";
import { randomUUID } from "node:crypto";
import { execFileSync } from "node:child_process";
import { resolve } from "node:path";
import { AxeBuilder } from "@axe-core/playwright";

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
    await page.screenshot({
      path: resolve("../docs/images", name + ".png"),
      animations: "disabled",
    });
  }
}

const prefix = "qa_" + randomUUID().slice(0, 8);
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
    await expect(page.locator("nav")).toBeVisible();
    await fit(page);
    await expect(
      page.getByRole("navigation").getByRole("button", { name: "Tickets" }),
    ).toHaveCount(0);
    await page.locator("main [name=username]").fill(prefix + "lead");
    await page.locator("main [name=password]").fill(password);
    await page.locator("main [name=role]").first().selectOption("supervisor");
    await page.locator("main form button.primary").first().click();
    await expect(
      page.getByText(prefix + "lead", { exact: false }).first(),
    ).toBeVisible();
    await page.getByRole("button", { name: "Knowledge", exact: true }).click();
    await page.getByRole("button", { name: "New document" }).click();
    await page.locator("[name=title]").fill("Shipping policy");
    await page.locator("[name=category]").selectOption("shipping");
    await page.locator("[name=language]").selectOption("en");
    await page
      .locator("textarea[name=body]")
      .fill("Standard shipping is available at checkout.");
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
    await page.locator("main [name=username]").fill(prefix + "lead");
    await page.locator("main [name=password]").fill(password);
    await page.locator("main form button.primary").first().click();
    await expect(
      page.getByText(prefix + "lead", { exact: false }).first(),
    ).toBeVisible();
    await page.getByRole("button", { name: "Sign out" }).click();
    await expect(page.locator("#form")).toBeVisible();
  }
  await user.fill(prefix + "lead");
  await page.locator("[name=password]").fill(password);
  await page.locator("#form .primary").click();
  await expect(page.getByRole("heading", { name: "Overview" })).toBeVisible();
  await fit(page);
  await page.getByRole("button", { name: "New ticket" }).first().click();
  await page.locator("[name=customer]").fill("sample@demo.invalid");
  const subject = "Shipping options for a new purchase";
  await page.locator("[name=subject]").fill(subject);
  await page.locator("[name=body]").fill("Shipping?");
  await page.locator("[name=language]").selectOption("en");
  await page.locator("[name=category]").selectOption("shipping");
  await page.getByRole("button", { name: "Create ticket" }).click();
  await expect(page.getByRole("heading", { name: subject })).toBeVisible();
  await fit(page);
  await page.getByRole("button", { name: "Analyze ticket" }).click();
  await expect(page.locator(".analysis")).toBeVisible();
  const draft = page.locator('textarea[name=body][maxlength="4000"]');
  await expect(draft).toHaveValue(/Standard shipping/);
  await inspectView(page, "review");
  await page.setViewportSize({ width: 390, height: 844 });
  await inspectView(page, "mobile");
  await expect(page.locator("nav button span").first()).toBeVisible();
  await fit(page);
  await page.getByRole("button", { name: "Save revision" }).click();
  await page
    .locator("textarea[name=reason]")
    .fill("Checked the current source");
  await page.getByRole("button", { name: "Approve", exact: true }).click();
  await page.getByRole("button", { name: "Simulate send" }).click();
  await expect(page.getByText("Simulated", { exact: true })).toBeVisible();
  const notes = page
    .locator("details")
    .filter({
      has: page.locator("summary").filter({ hasText: "Internal notes" }),
    });
  await notes.locator("summary").focus();
  await page.keyboard.press("Enter");
  const marker = "<strong>Team only</strong> · Consegna simulata";
  await notes.locator("textarea[name=body]").fill(marker);
  await notes.getByRole("button", { name: "Save note" }).click();
  await expect(notes.locator("summary")).toContainText("(1)");
  if (!(await notes.locator("textarea").isVisible()))
    await notes.locator("summary").click();
  await expect(notes.getByText(marker, { exact: true })).toBeVisible();
  await expect(notes.locator(".note strong")).toHaveCount(0);
  await inspectView(page, "notes");
  await fit(page);
  await page
    .getByRole("button", { name: "Tickets", exact: true })
    .first()
    .click();
  await expect(page.getByText(subject)).toBeVisible();
  await fit(page);
  await page.getByRole("button", { name: "Italiano" }).click();
  await expect(page.locator("html")).toHaveAttribute("lang", "it");
  await expect(page.locator(".demo").first()).toHaveText("Demo locale");
  await fit(page);
  await page.getByRole("button", { name: "Analisi", exact: true }).click();
  await expect(page.locator(".stats")).toBeVisible();
  await inspectView(page, "metrics");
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
