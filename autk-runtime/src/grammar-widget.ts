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
  const controlIds = mapIds.map(id => id + '-controls');
  for (const [index, id] of mapIds.entries()) {
    const frame = document.createElement('div');
    frame.style.cssText = 'position:relative;flex:1 1 0;min-height:400px;min-width:0';
    const canvas = document.createElement('canvas');
    canvas.id = id;
    canvas.style.cssText = 'display:block;position:absolute;inset:0;width:100%;height:100%';
    frame.appendChild(canvas);
    if (maps[index].params?.length || maps[index].buildingAnalysis || maps[index].flowData?.tripSummary) {
      const panel = document.createElement('div');
      panel.style.cssText = 'display:flex;flex-direction:column;flex:1 1 0;min-width:0';
      const controls = document.createElement('div');
      controls.id = controlIds[index];
      panel.append(controls, frame);
      root.appendChild(panel);
    } else root.appendChild(frame);
  }

  const plots = spec.plot === undefined ? [] : Array.isArray(spec.plot) ? spec.plot : [spec.plot];
  const plotIds = plots.map((_, i) => `${prefix}-plot-${i}`);
  for (const [index, id] of plotIds.entries()) {
    const frame = document.createElement('div');
    frame.id = id;
    // A responsive plot needs a share of the row before the grammar measures its container.
    const flexible = kind === 'horizontal' && plots[index].width === 'auto';
    frame.style.cssText = flexible ? 'flex:1 1 0;min-width:0' : 'flex:0 0 auto;min-width:0';
    // The map fits its camera before the charts draw. Reserve autk-plot's configured
    // height (500px by default) so a vertical stack doesn't squash the canvas later.
    const height = (plots[index].height ?? 500) + 'px';
    if (kind === 'vertical' && maps.length) frame.style.minHeight = height;
    // HTML tables fill their host. Give them a definite height so long tables scroll inside the widget.
    if (plots[index].mark === 'table') frame.style.height = height;
    root.appendChild(frame);
  }

  const grammar = new AutkGrammar({
    controls: controlIds,
    ...(mapIds.length > 0 && { map: Array.isArray(spec.map) ? mapIds : mapIds[0] }),
    ...(plotIds.length > 0 && { plot: plotIds }),
  });
  await grammar.run(spec);
  grammar.tours.forEach((tour, index) => {
    const replay = tour?.replay;
    if (!tour || !replay) return;
    const button = document.createElement('button');
    button.type = 'button';
    button.textContent = 'Replay';
    button.style.cssText = 'position:absolute;bottom:12px;left:12px;z-index:2;padding:6px 12px';
    document.getElementById(mapIds[index])!.parentElement!.appendChild(button);
    const watch = (done: Promise<void>) => {
      button.disabled = true;
      void done.then(() => { button.disabled = false; });
    };
    watch(tour.done);
    button.onclick = () => watch(replay().done);
  });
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
