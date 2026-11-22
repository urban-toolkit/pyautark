/**
 * anywidget entry point for the Autark runtime.
 *
 * Built as a self-contained ESM bundle (see vite.widget.config.js) that ships
 * inside the Python package (`python/autark/static/autark-widget.js`). DuckDB
 * sidecar assets are emitted next to the bundle so hosts that can expose
 * sibling files may resolve them via `import.meta.url`; otherwise autk-db
 * falls back to its CDN strategy.
 *
 * The `spec` trait holds an UrbanSpec (autk-grammar), which `AutkGrammar` runs as it is. Selections made in plots are
 * synced back to the kernel through the `selections` trait: `{ [plotId]: number[] }`.
 */

import { renderUrbanSpec } from './grammar-widget.js';
import type { UrbanSpec } from './grammar-widget.js';

interface AnyModel {
  get(name: string): unknown;
  on(event: string, callback: () => void): void;
  off(event: string, callback: () => void): void;
  // Present on real anywidget models; absent in the static fake model used by
  // embedded HTML exports (see python/pyautark/display.py).
  set?(name: string, value: unknown): void;
  save_changes?(): void;
}

interface RenderContext {
  model: AnyModel;
  el: HTMLElement;
}

function showError(container: HTMLElement, error: unknown): void {
  const pre = document.createElement('pre');
  pre.style.whiteSpace = 'pre-wrap';
  pre.style.color = '#b00020';
  pre.textContent = error instanceof Error ? (error.stack ?? error.message) : String(error);
  container.replaceChildren(pre);
}

async function render({ model, el }: RenderContext) {
  const container = document.createElement('div');
  container.style.width = '100%';
  container.style.height = (model.get('height') as string) || '640px';
  el.appendChild(container);

  let generation = 0;
  let stopGrammar: (() => void) | undefined;

  const execute = async () => {
    const current = ++generation;
    try {
      stopGrammar?.();
      stopGrammar = undefined;
      container.replaceChildren();
      const spec = model.get('spec') as UrbanSpec;
      const stop = await renderUrbanSpec(container, spec, (plot, ids) => {
        if (typeof model.set === 'function' && typeof model.save_changes === 'function') {
          model.set('selections', { ...(model.get('selections') as object), [plot]: ids });
          model.save_changes();
        }
      });
      if (current !== generation) {
        // A newer spec arrived while this one was loading.
        stop();
        return;
      }
      stopGrammar = stop;
    } catch (error) {
      if (current === generation) {
        showError(container, error);
      }
    }
  };

  const onSpecChange = () => {
    void execute();
  };
  const onHeightChange = () => {
    container.style.height = (model.get('height') as string) || '640px';
  };

  model.on('change:spec', onSpecChange);
  model.on('change:height', onHeightChange);
  await execute();

  return () => {
    model.off('change:spec', onSpecChange);
    model.off('change:height', onHeightChange);
    stopGrammar?.();
  };
}

export default { render };
