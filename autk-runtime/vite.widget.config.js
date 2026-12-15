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

/** Read the schema from the same package as the engine. */
const installedSchema = resolve(__dirname, '../node_modules/@urban-toolkit/autk-grammar/build/autk-grammar-schema.json');

/**
 * Emits the UrbanSpec schema of the autk-grammar this bundle is built from, so that the schema pyautark validates
 * against always matches the engine it ships.
 */
function grammarSchema() {
  let schema;
  return {
    name: 'grammar-schema',
    buildStart() {
      // Check before Vite empties the Python package's static directory. The local
      // grammar and the incompatible npm release both identify themselves as 5.7.3.
      schema = readFileSync(installedSchema);
      const definitions = JSON.parse(schema.toString()).definitions;
      if (!definitions?.CameraSpec?.properties?.fitBounds || !definitions?.MapLayerSpec?.properties?.pointSizeUnits) {
        this.error('Incompatible autk-grammar. Install the parity build before rebuilding the widget. ' +
          'See README.md, Testing an unreleased grammar.');
      }
    },
    generateBundle() {
      this.emitFile({ type: 'asset', fileName: 'urbanspec.json', source: schema });
    },
  };
}

/**
 * Builds the anywidget ESM bundle shipped inside the Python package.
 *
 * The bundle is still a single ESM entry file, but DuckDB sidecar assets are
 * emitted next to it in python/pyautark/static/ for hosts that can resolve
 * sibling files relative to import.meta.url, with the grammar's schema (urbanspec.json).
 */
export function widgetConfig() {
  return defineConfig({
    plugins: [glsl(), duckdbAssets(), grammarSchema()],
    build: {
      lib: {
        entry: resolve(__dirname, 'src/widget.ts'),
        fileName: () => 'autark-widget.js',
        formats: ['es'],
      },
      outDir: resolve(__dirname, '../python/pyautark/static'),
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
}

export default widgetConfig();
