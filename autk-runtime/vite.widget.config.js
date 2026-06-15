import { readFileSync } from 'fs';
import { resolve } from 'path';
import { defineConfig } from 'vite';
import glsl from 'vite-plugin-glsl';

function duckdbAssets() {
  const assets = [
    'duckdb-mvp.wasm',
    'duckdb-browser-mvp.worker.js',
    'duckdb-eh.wasm',
    'duckdb-browser-eh.worker.js',
  ];

  return {
    name: 'duckdb-assets',
    generateBundle() {
      for (const fileName of assets) {
        this.emitFile({
          type: 'asset',
          fileName,
          source: readFileSync(resolve(__dirname, '../node_modules/@duckdb/duckdb-wasm/dist', fileName)),
        });
      }
    },
  };
}

/**
 * Builds the anywidget ESM bundle shipped inside the Python package.
 *
 * The bundle is still a single ESM entry file, but DuckDB sidecar assets are
 * emitted next to it in python/autark/static/ for hosts that can resolve
 * sibling files relative to import.meta.url.
 */
export default defineConfig({
  resolve: {
    alias: {
      '@autark-schema': resolve(__dirname, '../schema/autark-spec-v0.1.json'),
    },
  },
  plugins: [glsl(), duckdbAssets()],
  build: {
    lib: {
      entry: resolve(__dirname, 'src/widget.ts'),
      fileName: () => 'autark-widget.js',
      formats: ['es'],
    },
    outDir: resolve(__dirname, '../python/autark/static'),
    copyPublicDir: false,
    emptyOutDir: true,
    sourcemap: false,
    rollupOptions: {
      external: [],
      output: {
        inlineDynamicImports: true,
      },
    },
  },
});
