import { defineConfig } from "@playwright/test";

const baseURL = "http://127.0.0.1:4319";

export default defineConfig({
  testDir: "./tests/browser",
  workers: 2,
  reporter: "list",
  use: {
    baseURL,
    browserName: "chromium",
    trace: "retain-on-failure",
  },
  webServer: {
    command: "python tests/serve_site.py",
    url: baseURL + "/Hyperbolic_Blog_Post/index.html",
    reuseExistingServer: false,
  },
});
