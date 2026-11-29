/**
 * Renders an UrbanSpec (autk-grammar) into a container.
 *
 * The spec is run as it is by `AutkGrammar`; this file only creates the DOM the grammar draws into (one canvas per
 * map, one div per plot) and reports plot selections back to the host.
 */

import { AutkGrammar } from '@urban-toolkit/autk-grammar';
import type { UrbanSpec } from '@urban-toolkit/autk-grammar';

export type { UrbanSpec };

/**
 * Draws `spec` into `container`.
 *
 * @param onSelection Called with the plot's table name and the selected feature ids when a plot selection changes.
 * @returns A function that stops reporting selections and empties the container.
 */
export async function renderUrbanSpec(
  container: HTMLElement,
  spec: UrbanSpec,
  onSelection?: (plot: string, ids: number[]) => void,
): Promise<() => void> {
  // The ids are looked up in the whole document, where other widgets (a notebook has many, and a re-run keeps the old
  // ones until they are replaced) may use the same names, so each run gets ids of its own.
  const prefix = `autark-${Math.random().toString(36).slice(2)}${Date.now().toString(36)}`;

  const layout = spec.layout ?? {};
  const kind = layout.type ?? 'vertical';
  const root = document.createElement('div');
  root.style.cssText = `display:${kind === 'grid' ? 'grid' : 'flex'};gap:${layout.gap ?? 10}px;width:100%;height:100%`;
  if (kind === 'grid') root.style.gridTemplateColumns = `repeat(${layout.columns ?? 2}, 1fr)`;
  else root.style.flexDirection = kind === 'horizontal' ? 'row' : 'column';
  container.replaceChildren(root);

  const maps = spec.map === undefined ? [] : Array.isArray(spec.map) ? spec.map : [spec.map];
  const mapIds = maps.map((_, i) => `${prefix}-map-${i}`);
  for (const id of mapIds) {
    const frame = document.createElement('div');
    frame.style.cssText = 'position:relative;flex:1 1 0;min-height:400px;min-width:0';
    const canvas = document.createElement('canvas');
    canvas.id = id;
    canvas.style.cssText = 'display:block;position:absolute;inset:0;width:100%;height:100%';
    frame.appendChild(canvas);
    root.appendChild(frame);
  }

  const plots = spec.plot === undefined ? [] : Array.isArray(spec.plot) ? spec.plot : [spec.plot];
  const plotIds = plots.map((_, i) => `${prefix}-plot-${i}`);
  for (const id of plotIds) {
    const frame = document.createElement('div');
    frame.id = id;
    frame.style.cssText = 'flex:0 0 auto;min-width:0';
    root.appendChild(frame);
  }

  const grammar = new AutkGrammar({
    ...(mapIds.length > 0 && { map: Array.isArray(spec.map) ? mapIds : mapIds[0] }),
    ...(plotIds.length > 0 && { plot: plotIds }),
  });
  await grammar.run(spec);
  // Exposed for tests and debugging.
  (container as HTMLElement & { __autarkGrammar?: AutkGrammar }).__autarkGrammar = grammar;

  const stop = onSelection
    ? grammar.interactions.on('plot:selection', ({ plotId: table, selection }) => onSelection(table, selection))
    : () => undefined;

  return () => {
    stop();
    // Release the maps' GPU devices: a notebook shows many widgets, and a re-run replaces them.
    grammar.destroy();
    container.replaceChildren();
  };
}
