import { defineConfig } from "@playwright/test";
export default defineConfig({
  testDir: "./tests",
  outputDir: "test-results/pages",
  use: {
    baseURL: "http://127.0.0.1:5173",
    ...(process.env.CHROME_BIN ? {launchOptions:{executablePath:process.env.CHROME_BIN}} : {channel:"chrome"}),
    viewport: { width: 1440, height: 1000 },
  },
  webServer: {
    command: "npm run dev",
    url: "http://127.0.0.1:5173",
    reuseExistingServer: true,
  },
  reporter: "list",
});
