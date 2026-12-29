import { defineConfig } from "@playwright/test";
export default defineConfig({
  testDir: "./tests",
  outputDir: process.env.SUPPORT_TEST_TOKEN ? "/tmp/support-results" : "./test-results",
  workers: 1,
  fullyParallel: false,
  timeout: 65000,
  expect: { timeout: 12000 },
  use: {
    baseURL: process.env.SUPPORT_TEST_URL || "http://localhost:8080",
    trace: "off",
    video: "off",
    screenshot: "off",
  },
  projects: ["chromium", "firefox", "webkit"].map((browserName) => ({
    name: browserName,
    use: { browserName: browserName as "chromium" | "firefox" | "webkit" },
  })),
});
