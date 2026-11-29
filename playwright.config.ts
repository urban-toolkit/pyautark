import { defineConfig } from '@playwright/test';

// Runs every example in the system Chrome, which has WebGPU. `npm test` builds the Python examples' specs first.
const PORT = 8765;

export default defineConfig({
    testDir: 'tests',
    testMatch: '*.spec.ts',
    timeout: 120_000,
    workers: 1,
    reporter: [['list']],
    outputDir: 'tests/results',
    use: {
        baseURL: `http://127.0.0.1:${PORT}`,
        channel: 'chrome',
        headless: true,
        launchOptions: { args: ['--enable-unsafe-webgpu'] },
        viewport: { width: 1000, height: 760 },
    },
    webServer: {
        command: `node tests/server.mjs`,
        url: `http://127.0.0.1:${PORT}/harness.html`,
        env: { PORT: String(PORT) },
        reuseExistingServer: !process.env.CI,
    },
});
