import { defineConfig } from '@playwright/test';
export default defineConfig({
  testDir: './tests',
  outputDir: 'test-results/verification',
  use: {baseURL: 'http://127.0.0.1:5194', channel: 'chrome', viewport: {width: 1440, height: 1000}},
  webServer: {command: 'npm run dev -- --config vite.verify-temp.config.js --port 5194 --strictPort', url: 'http://127.0.0.1:5194', reuseExistingServer: false},
  reporter: 'list',
});
