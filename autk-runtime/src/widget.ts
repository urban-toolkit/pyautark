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
 *
 * The `pick` trait lists the tables whose features can be picked (a double click on the map, as autk-map does), and the
 * `picked` trait reports the picked ones as `{ [table]: number[] }`: the positions in the table's feature order (the row
 * order of the data sent) of the features now highlighted. Picking a feature again takes it out; setting `picked` from the
 * kernel highlights exactly those features (an empty list clears them), and it is applied again after a new `spec`.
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

type Positions = Record<string, number[]>;

/** The parts of the grammar the runtime leaves on its container: the map layer that draws a table. */
type GrammarHost = HTMLElement & { __autarkGrammar?: { mapLayer(table: string): unknown } };

/** The parts of an autk-map the picking code uses; the published typings are narrower than the maps that run. */
interface PickableMap {
  events: { on(event: string, callback: (data: { selection: number[]; layerId: string }) => void): void };
  updateRenderInfo(layerId: string, info: { isPick: boolean }): void;
  setHighlightedIds?(layerId: string, ids: number[]): void;
  clearHighlightedIds?(layerId: string): void;
  layerManager: { searchByLayerId(layerId: string): { highlightedIds: number[] } | null };
}
interface PickLayerHandle {
  map: PickableMap;
  layerId: string;
}

/** autk-map's `MapEvent.PICKING`, written out: the runtime does not depend on autk-map directly. */
const PICKING_EVENT = 'picking';

const sameIds = (a: readonly number[], b: readonly number[]) => a.length === b.length && a.every((id, i) => id === b[i]);

function pickLayer(container: GrammarHost, table: string): PickLayerHandle | undefined {
  return container.__autarkGrammar?.mapLayer(table) as PickLayerHandle | undefined;
}

/**
 * Highlights on each table's layer exactly the features `picked` lists (and clears the layer when it lists none),
 * leaving a layer alone when it already shows them, so the change that picking itself makes is not answered again.
 */
function applyPicked(container: GrammarHost, picked: Positions): void {
  for (const [table, ids] of Object.entries(picked)) {
    const layer = pickLayer(container, table);
    if (!layer) continue;
    const shown = layer.map.layerManager.searchByLayerId(layer.layerId)?.highlightedIds ?? [];
    if (sameIds(shown, ids)) continue;
    if (ids.length === 0) layer.map.clearHighlightedIds?.(layer.layerId);
    else layer.map.setHighlightedIds?.(layer.layerId, ids);
  }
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
  const wiredPicks = new WeakMap<object, Set<string>>();   // per map: the tables whose picks are already forwarded

  const currentPickTables = () => (model.get('pick') as string[] | undefined) ?? [];
  const currentPicked = () => (model.get('picked') as Positions | undefined) ?? {};

  /** Turns picking on for the listed tables and forwards what is picked to the `picked` trait. */
  const wirePicks = () => {
    for (const table of currentPickTables()) {
      const layer = pickLayer(container as GrammarHost, table);
      if (!layer) continue;
      layer.map.updateRenderInfo(layer.layerId, { isPick: true });
      const wired = wiredPicks.get(layer.map) ?? new Set<string>();
      wiredPicks.set(layer.map, wired);
      if (wired.has(table)) continue;
      wired.add(table);
      layer.map.events.on(PICKING_EVENT, ({ selection, layerId }) => {
        if (layerId !== layer.layerId || !currentPickTables().includes(table)) return;
        if (sameIds(currentPicked()[table] ?? [], selection)) return;
        if (typeof model.set === 'function' && typeof model.save_changes === 'function') {
          model.set('picked', { ...currentPicked(), [table]: selection });
          model.save_changes();
        }
      });
    }
  };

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
      wirePicks();
      applyPicked(container as GrammarHost, currentPicked());
    } catch (error) {
      if (current === generation) {
        showError(container, error);
      }
    }
  };

  const onSpecChange = () => {
    void execute();
  };
  const onPickChange = () => wirePicks();
  const onPickedChange = () => applyPicked(container as GrammarHost, currentPicked());
  const onHeightChange = () => {
    container.style.height = (model.get('height') as string) || '640px';
  };

  model.on('change:spec', onSpecChange);
  model.on('change:height', onHeightChange);
  model.on('change:pick', onPickChange);
  model.on('change:picked', onPickedChange);
  await execute();

  return () => {
    model.off('change:spec', onSpecChange);
    model.off('change:height', onHeightChange);
    model.off('change:pick', onPickChange);
    model.off('change:picked', onPickedChange);
    stopGrammar?.();
  };
}

export default { render };
