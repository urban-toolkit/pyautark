/**
 * anywidget entry point for the Autark runtime.
 *
 * Built as a self-contained ESM bundle (see vite.widget.config.js) that ships
 * inside the Python package (`python/pyautark/static/autark-widget.js`). DuckDB
 * sidecar assets are emitted next to the bundle so hosts that can expose
 * sibling files may resolve them via `import.meta.url`; otherwise autk-db
 * falls back to its CDN strategy.
 *
 * The `spec` trait holds an UrbanSpec (autk-grammar), which `AutkGrammar` runs as it is. Selections made in plots are
 * synced back to the kernel through the `selections` trait: `{ [plotId]: number[] }`.
 *
 * The `hidden` trait hides features without rebuilding the map: `{ [table]: number[] }` lists, per table, the positions in
 * that table's feature order (the row order of the data sent) of the features not to draw (or pick). It is applied to the
 * layer that draws the table, once the map is drawn and again after every new `spec`, since a rebuilt map hides nothing.
 *
 * The `pick` trait lists the tables whose features can be picked (a double click on the map, as autk-map does), and the
 * `picked` trait reports the picked ones the same way `hidden` names them: the positions of the features now highlighted.
 * Picking a feature again takes it out, and a double click away from every feature clears them; setting `picked` from the
 * kernel highlights exactly those features (an empty list clears them), and it is applied again after a new `spec`.
 *
 * The `filters` trait hides, on the layer that draws each table, the features whose rows fail its filters:
 * `{ [table]: [{ column, min?, max?, oneOf? }, ...] }`, every filter of which a row must pass, as a layer's `filter` gives
 * them. The grammar evaluates them in its database, so changing the trait, as a slider does, hides other features
 * without reloading the layer. They hide features with those `hidden` names, and take the place of the layer's own
 * `filter` and `skippedComps`, as `hidden` does. A layer that draws cells of counts below a zoom (pyautark's
 * `Layer.aggregate`) counts them with the same filters.
 *
 * The `feature_tooltip` trait shows a tooltip beside the pointer for the features of a table: `{ [table]: { [field]: label } }`
 * lists the properties to show, in order, under the labels given. The values come from the inline GeoJSON of that table
 * in the `spec` (feature `i` of the table is the `i`th feature drawn), else from the table itself, which the grammar
 * reads once for every feature the layer draws (`rowValues`), so a GeoParquet table has a tooltip too. They are shown
 * as text.
 *
 * A map layer whose spec sets `image` (pyautark's `Layer.image`) shows, beside the map, the picture of each feature
 * picked on it, with its caption: the grammar fills in the layer's templates (`layerImages`), and the panel shows the
 * pictures of the features picked last, until a pick clears them or the panel is closed. It needs no trait, so an HTML
 * export, which carries only the spec, has it too.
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

/** A picked feature's picture, as the grammar's `layerImages` gives it. */
interface LayerImage {
  position: number;
  url: string | null;
  caption?: string;
}

/** The parts of the grammar the runtime leaves on its container: the map layer that draws a table. */
type GrammarHost = HTMLElement & {
  __autarkGrammar?: {
    mapLayer(table: string): unknown;
    highlightOnMap?(table: string, ids: number[], index: number): void;
    maps?: readonly RuntimeMap[];
    setHidden?(table: string, ids: number[]): void;
    rowValues?(table: string, columns: readonly string[]): Promise<Array<Record<string, unknown> | undefined>>;
    filteredOut?(table: string, filters: readonly unknown[]): Promise<number[]>;
    filterCells?(table: string, filters: readonly unknown[]): Promise<void>;
    mapLayers?(table: string, mapId?: string | number): unknown[];
    layerImages?(table: string, positions: readonly number[], mapId?: string | number): Promise<LayerImage[]>;
  };
};

/**
 * The parts of an autk-map the runtime uses: picking, hiding and the tooltip. The runtime does not depend on autk-map
 * directly, so they are written out here.
 */
interface RuntimeMap {
  events: { on(event: string, callback: (data: { selection: number[]; layerId: string }) => void): void };
  updateRenderInfo(layerId: string, info: { isClick?: boolean; isHover?: boolean }): void;
  setSelection?(layerId: string, ids: number[]): void;
  setSkipped?(layerId: string, ids: number[]): void;
  readonly activeHoverLayer?: { layerInfo: { id: string } } | null;
  setTooltip?(layerId: string, provider: ((id: number) => HTMLElement | null) | null): void;
  layerManager: { searchByLayerId(layerId: string): { highlightedIds: number[] } | null };
}
interface LayerHandle {
  map: RuntimeMap;
  layerId: string;
}

/** autk-map's `MapEvent.CLICK`, written out: the runtime does not depend on autk-map directly. */
const CLICK_EVENT = 'click';

const sameIds = (a: readonly number[], b: readonly number[]) => a.length === b.length && a.every((id, i) => id === b[i]);

function layerOf(container: GrammarHost, table: string): LayerHandle | undefined {
  return container.__autarkGrammar?.mapLayer(table) as LayerHandle | undefined;
}

/**
 * Highlights on each table's layer exactly the features `picked` lists (and clears the layer when it lists none),
 * leaving a layer alone when it already shows them, so the change that picking itself makes is not answered again.
 */
function applyPicked(container: GrammarHost, picked: Positions, spec: UrbanSpec): void {
  const maps = Array.isArray(spec.map) ? spec.map : [spec.map];
  for (const [table, ids] of Object.entries(picked)) {
    const layer = layerOf(container, table);
    if (!layer) continue;
    const shown = layer.map.layerManager.searchByLayerId(layer.layerId)?.highlightedIds ?? [];
    if (sameIds(shown, ids)) continue;
    const grammar = container.__autarkGrammar;
    const index = grammar?.maps?.indexOf(layer.map) ?? -1;
    if (grammar?.highlightOnMap && maps[index]?.buildingAnalysis?.buildings === layer.layerId)
      grammar.highlightOnMap(table, ids, index);
    else layer.map.setSelection?.(layer.layerId, ids);
  }
}

/**
 * Hides, on the layer that draws each table, exactly the features listed in `hidden` or `filtered`, and shows the rest.
 * A table that was hidden before and is no longer listed is shown again. Returns the tables it listed, for the next call.
 */
function applyHidden(container: GrammarHost, hidden: Positions, filtered: Positions, previous: ReadonlySet<string>): Set<string> {
  const applied = new Set<string>();
  for (const table of new Set([...previous, ...Object.keys(hidden), ...Object.keys(filtered)])) {
    const layer = layerOf(container, table);
    if (!layer) continue; // the table is not drawn, so there is nothing to hide
    if (typeof layer.map.setSkipped !== 'function') {
      console.warn('autk-map has no setSkipped, so the "hidden" and "filters" traits cannot hide features');
      return applied;
    }
    const both = filtered[table]?.length ? [...new Set([...(hidden[table] ?? []), ...filtered[table]])].sort((a, b) => a - b) : hidden[table] ?? [];
    // The grammar's setHidden keeps the rows a plot's filter link hides; without it, the map's own skipped rows.
    const grammar = container.__autarkGrammar;
    if (grammar?.setHidden) grammar.setHidden(table, both);
    else layer.map.setSkipped(layer.layerId, both);
    if (table in hidden || table in filtered) applied.add(table);
  }
  return applied;
}

// Restore any grammar hover link when the widget removes its tooltip.
const hoverBeforeTooltip = new WeakMap<RuntimeMap, string | undefined>();

type Filters = Record<string, unknown[]>;

/**
 * The positions each table's filters hide, which the grammar evaluates in its database (`filteredOut`). A table whose
 * filters cannot be evaluated, as one no data source loads, hides nothing, with a warning.
 */
async function filteredPositions(container: GrammarHost, filters: Filters): Promise<Positions> {
  const grammar = container.__autarkGrammar;
  const positions: Positions = {};
  for (const [table, list] of Object.entries(filters)) {
    if (!layerOf(container, table)) continue;
    if (typeof grammar?.filteredOut !== 'function') {
      console.warn('this grammar cannot evaluate filters, so the "filters" trait hides nothing');
      return positions;
    }
    try {
      positions[table] = await grammar.filteredOut(table, list ?? []);
    } catch (error) {
      console.warn(`filters: the filters of "${table}" cannot be evaluated, so they hide nothing: ${error instanceof Error ? error.message : String(error)}`);
    }
  }
  return positions;
}

type TooltipFields = Record<string, Record<string, string>>;

/** The features of the inline GeoJSON source of a table, in the order they were sent, or undefined if it has none. */
function inlineFeatures(spec: UrbanSpec, table: string): { properties?: Record<string, unknown> | null }[] | undefined {
  const sources = (spec as { data?: { outputTableName?: string; geojsonObject?: { features?: unknown[] } }[] }).data ?? [];
  const source = sources.find((entry) => entry.outputTableName === table);
  return source?.geojsonObject?.features as { properties?: Record<string, unknown> | null }[] | undefined;
}

/** The values of each feature a table's layer draws, by position, or undefined when none can be read. */
type TooltipRows = ArrayLike<Record<string, unknown> | null | undefined>;

/**
 * The values a tooltip of `table` shows: the properties of its inline GeoJSON in the `spec`, else the `fields` of the
 * table, which the grammar reads for every feature its layer draws.
 */
async function tooltipRows(container: GrammarHost, spec: UrbanSpec, table: string, fields: Record<string, string>): Promise<TooltipRows | undefined> {
  const features = inlineFeatures(spec, table);
  if (features) return features.map((feature) => feature?.properties);
  const grammar = container.__autarkGrammar;
  if (typeof grammar?.rowValues !== 'function') {
    console.warn(`feature_tooltip: "${table}" is not an inline GeoJSON source, and this grammar cannot read its rows, so its features have no properties to show`);
    return undefined;
  }
  try {
    return await grammar.rowValues(table, Object.keys(fields));
  } catch (error) {
    console.warn(`feature_tooltip: the values of "${table}" cannot be read, so its features have no tooltip: ${error instanceof Error ? error.message : String(error)}`);
    return undefined;
  }
}

/** Builds the tooltip content of feature `id`: one `label: value` row per listed field it has, as text. */
function tooltipProvider(rows: TooltipRows, fields: Record<string, string>) {
  const entries = Object.entries(fields);
  return (id: number): HTMLElement | null => {
    const properties = rows[id];
    if (!properties) return null;
    const box = document.createElement('div');
    for (const [field, label] of entries) {
      const value = properties[field];
      if (value === undefined || value === null) continue;
      const row = document.createElement('div');
      const name = document.createElement('span');
      name.style.color = '#666';
      name.textContent = `${label}: `;
      const text = document.createElement('span');
      text.textContent = String(value);
      row.append(name, text);
      box.appendChild(row);
    }
    return box.childElementCount > 0 ? box : null;
  };
}

/**
 * Sets, on the layer that draws each table, the tooltip `fields` ask for, and removes one for a table that had it and no
 * longer does. autk-map shows a layer's tooltip only while the layer is the hovered one, so hover is switched on with
 * the tooltip and restored to the previous layer on removal. The values of a table may be read from the grammar first:
 * `current` says whether the call still stands once they are, and a call that no longer does, as a newer spec or
 * `feature_tooltip` replaced it, changes nothing. Returns the tables it set, for the next call.
 */
async function applyTooltips(container: GrammarHost, spec: UrbanSpec, fields: TooltipFields, previous: ReadonlySet<string>, current: () => boolean): Promise<Set<string>> {
  const applied = new Set<string>();
  for (const table of new Set([...previous, ...Object.keys(fields)])) {
    const layer = layerOf(container, table);
    if (!layer) continue;
    if (typeof layer.map.setTooltip !== 'function') {
      console.warn('autk-map has no setTooltip, so the "feature_tooltip" trait cannot show a tooltip');
      return applied;
    }
    const rows = table in fields ? await tooltipRows(container, spec, table, fields[table]) : undefined;
    if (!current()) return applied;
    const provider = rows ? tooltipProvider(rows, fields[table]) : null;
    const { map, layerId } = layer;
    if (provider) {
      if (!hoverBeforeTooltip.has(map)) hoverBeforeTooltip.set(map, map.activeHoverLayer?.layerInfo.id);
      map.updateRenderInfo(layerId, { isHover: true });
    } else if (map.activeHoverLayer?.layerInfo.id === layerId && hoverBeforeTooltip.has(map)) {
      const restore = hoverBeforeTooltip.get(map);
      hoverBeforeTooltip.delete(map);
      if (restore !== layerId) {
        map.updateRenderInfo(layerId, { isHover: false });
        if (restore !== undefined) map.updateRenderInfo(restore, { isHover: true });
      }
    }
    layer.map.setTooltip(layer.layerId, provider);
    if (provider) applied.add(table);
  }
  return applied;
}

/** The most pictures the panel shows at once; it says how many more were picked. */
const MAX_PICTURES = 24;

/**
 * Whether the panel may show a picture at `url`: an address on the web or on the page's own host, a file beside the page,
 * an image in a `data:` or `blob:` address. Anything else, such as a `javascript:` address, is refused, since the
 * picture is also a link.
 */
function safePictureUrl(url: string): boolean {
  if (/^data:image\//i.test(url)) return true;
  try {
    return ['http:', 'https:', 'blob:', 'file:'].includes(new URL(url, document.baseURI).protocol);
  } catch {
    return false;
  }
}

/** One picture of the panel, a link to it at full size, and its caption; text where there is no picture. */
function pictureFigure(image: LayerImage): HTMLElement {
  const figure = document.createElement('figure');
  figure.style.cssText = 'margin:0 0 10px 0;';
  const note = (text: string) => {
    const span = document.createElement('div');
    span.style.cssText = 'padding:12px;background:#f3f3f3;color:#666;text-align:center;';
    span.textContent = text;
    return span;
  };
  if (image.url === null) figure.appendChild(note('No picture for this feature'));
  else if (!safePictureUrl(image.url)) figure.appendChild(note('Picture address refused'));
  else {
    const link = document.createElement('a');
    link.href = image.url;
    link.target = '_blank';
    link.rel = 'noopener noreferrer';
    const img = document.createElement('img');
    img.src = image.url;
    img.loading = 'lazy';
    img.alt = image.caption ?? '';
    img.style.cssText = 'display:block;width:100%;height:auto;background:#f3f3f3;';
    img.addEventListener('error', () => link.replaceWith(note(`Could not load ${image.url}`)), { once: true });
    link.appendChild(img);
    figure.appendChild(link);
  }
  if (image.caption) {
    const caption = document.createElement('figcaption');
    caption.style.cssText = 'margin-top:4px;color:#333;overflow-wrap:anywhere;';
    caption.textContent = image.caption;
    figure.appendChild(caption);
  }
  return figure;
}

/** Shows `images`, out of `count` picked, in the panel, or hides it when nothing is picked. */
function showPictures(panel: HTMLElement, images: readonly LayerImage[], count: number): void {
  if (count === 0) {
    panel.style.display = 'none';
    panel.replaceChildren();
    return;
  }
  const header = document.createElement('div');
  header.style.cssText = 'display:flex;justify-content:space-between;align-items:center;margin-bottom:8px;font-weight:600;';
  const title = document.createElement('span');
  title.textContent = count === 1 ? '1 picked' : `${count} picked`;
  const close = document.createElement('button');
  close.type = 'button';
  close.textContent = '×';
  close.title = 'Close';
  close.style.cssText = 'border:none;background:none;font-size:18px;line-height:1;cursor:pointer;padding:0 2px;';
  close.addEventListener('click', () => showPictures(panel, [], 0));
  header.append(title, close);
  const figures = images.slice(0, MAX_PICTURES).map(pictureFigure);
  panel.replaceChildren(header, ...figures);
  if (count > MAX_PICTURES) {
    const more = document.createElement('div');
    more.style.color = '#666';
    more.textContent = `and ${count - MAX_PICTURES} more`;
    panel.appendChild(more);
  }
  panel.style.display = 'block';
}

/** The tables of the spec's maps whose layers set `image`, with the index of their map. */
function imageLayers(spec: UrbanSpec): Array<{ table: string; mapIndex: number }> {
  const maps = (spec as { map?: unknown }).map;
  const list = (Array.isArray(maps) ? maps : maps ? [maps] : []) as Array<{ layerRefs?: Array<{ dataRef?: string; image?: unknown }> }>;
  return list.flatMap((map, mapIndex) =>
    (map.layerRefs ?? []).filter((layer) => layer.image !== undefined && typeof layer.dataRef === 'string').map((layer) => ({ table: layer.dataRef!, mapIndex })),
  );
}

function showError(container: HTMLElement, error: unknown): void {
  const pre = document.createElement('pre');
  pre.style.whiteSpace = 'pre-wrap';
  pre.style.color = '#b00020';
  pre.textContent = error instanceof Error ? (error.stack ?? error.message) : String(error);
  container.replaceChildren(pre);
}

async function render({ model, el }: RenderContext) {
  // The panel of pictures sits over the maps, outside the container a new spec empties.
  const frame = document.createElement('div');
  frame.style.position = 'relative';
  const container = document.createElement('div');
  container.style.width = '100%';
  container.style.height = (model.get('height') as string) || '640px';
  const panel = document.createElement('div');
  panel.style.cssText = 'display:none;position:absolute;top:8px;right:8px;width:320px;max-height:calc(100% - 16px);overflow:auto;'
    + 'box-sizing:border-box;padding:8px 10px;background:#fff;border-radius:4px;box-shadow:0 1px 6px rgba(0,0,0,0.3);'
    + 'font:12px system-ui,sans-serif;z-index:10;';
  frame.append(container, panel);
  el.appendChild(frame);

  let generation = 0;
  let stopGrammar: (() => void) | undefined;
  const wiredPicks = new WeakMap<object, Set<string>>();   // per map: the tables whose picks are already forwarded
  let hiddenTables: ReadonlySet<string> = new Set();
  let filtered: Positions = {};
  let filterCall = 0;
  let cellFilterTables: ReadonlySet<string> = new Set();
  let tooltipTables: ReadonlySet<string> = new Set();
  let tooltipCall = 0;
  let pictureCall = 0;

  /** Shows the pictures of the features picked on a layer with `image`; a later pick supersedes one still reading. */
  const showPicked = async (table: string, mapIndex: number, selection: readonly number[]) => {
    const call = ++pictureCall;
    const grammar = (container as GrammarHost).__autarkGrammar;
    try {
      const images = selection.length > 0 && grammar?.layerImages ? await grammar.layerImages(table, selection, mapIndex) : [];
      if (call === pictureCall) showPictures(panel, images, selection.length);
    } catch (error) {
      if (call !== pictureCall) return;
      console.warn(`The pictures of the features picked on "${table}" could not be read:`, error);
      showPictures(panel, [], 0);
    }
  };

  /** Shows the pictures of what is picked on each layer whose spec sets `image`, on the maps of this run. */
  const wireImages = (spec: UrbanSpec) => {
    const grammar = (container as GrammarHost).__autarkGrammar;
    for (const { table, mapIndex } of imageLayers(spec)) {
      const layer = grammar?.mapLayers?.(table, mapIndex).pop() as LayerHandle | undefined;
      if (!layer) continue;
      layer.map.events.on(CLICK_EVENT, ({ selection, layerId }) => {
        if (layerId === layer.layerId) void showPicked(table, mapIndex, selection);
      });
    }
  };

  /** Sets the tooltips `feature_tooltip` asks for; a later call, or a newer spec, supersedes one still reading values. */
  const setTooltips = async (spec: UrbanSpec, previous: ReadonlySet<string>) => {
    const call = ++tooltipCall;
    const tables = await applyTooltips(container as GrammarHost, spec, currentTooltip(), previous, () => call === tooltipCall);
    if (call === tooltipCall) tooltipTables = tables;
  };

  const currentHidden = () => (model.get('hidden') as Positions | undefined) ?? {};
  const currentPickTables = () => (model.get('pick') as string[] | undefined) ?? [];
  const currentPicked = () => (model.get('picked') as Positions | undefined) ?? {};
  const currentTooltip = () => (model.get('feature_tooltip') as TooltipFields | undefined) ?? {};
  const currentFilters = () => (model.get('filters') as Filters | undefined) ?? {};

  /** Evaluates the `filters` trait and hides what it hides with `hidden`; a later call supersedes one still evaluating. */
  const applyFilters = async () => {
    const call = ++filterCall;
    const filters = currentFilters();
    const positions = await filteredPositions(container as GrammarHost, filters);
    if (call !== filterCall) return;
    filtered = positions;
    hiddenTables = applyHidden(container as GrammarHost, currentHidden(), filtered, hiddenTables);
    // A layer that draws cells of counts below a zoom counts them with the same filters; a table left out counts all.
    const grammar = (container as GrammarHost).__autarkGrammar;
    if (!grammar?.filterCells) return;
    const tables = new Set(Object.keys(filters));
    for (const table of new Set([...tables, ...cellFilterTables])) await grammar.filterCells(table, filters[table] ?? []);
    if (call === filterCall) cellFilterTables = tables;
  };

  /** Turns picking on for the listed tables and forwards what is picked to the `picked` trait. */
  const wirePicks = () => {
    for (const table of currentPickTables()) {
      const layer = layerOf(container as GrammarHost, table);
      if (!layer) continue;
      layer.map.updateRenderInfo(layer.layerId, { isClick: true });
      const wired = wiredPicks.get(layer.map) ?? new Set<string>();
      wiredPicks.set(layer.map, wired);
      if (wired.has(table)) continue;
      wired.add(table);
      layer.map.events.on(CLICK_EVENT, ({ selection, layerId }) => {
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
      pictureCall++;
      showPictures(panel, [], 0);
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
      filtered = {};
      cellFilterTables = new Set();
      hiddenTables = applyHidden(container as GrammarHost, currentHidden(), filtered, new Set());
      await applyFilters();
      wirePicks();
      wireImages(spec);
      applyPicked(container as GrammarHost, currentPicked(), spec);
      tooltipTables = new Set();
      await setTooltips(spec, new Set());
    } catch (error) {
      if (current === generation) {
        showError(container, error);
      }
    }
  };

  const onSpecChange = () => {
    void execute();
  };
  const onHiddenChange = () => {
    hiddenTables = applyHidden(container as GrammarHost, currentHidden(), filtered, hiddenTables);
  };
  const onFiltersChange = () => {
    void applyFilters();
  };
  const onPickChange = () => wirePicks();
  const onPickedChange = () => applyPicked(container as GrammarHost, currentPicked(), model.get('spec') as UrbanSpec);
  const onTooltipChange = () => {
    void setTooltips(model.get('spec') as UrbanSpec, tooltipTables);
  };
  const onHeightChange = () => {
    container.style.height = (model.get('height') as string) || '640px';
  };

  model.on('change:spec', onSpecChange);
  model.on('change:height', onHeightChange);
  model.on('change:hidden', onHiddenChange);
  model.on('change:pick', onPickChange);
  model.on('change:picked', onPickedChange);
  model.on('change:feature_tooltip', onTooltipChange);
  model.on('change:filters', onFiltersChange);
  await execute();

  return () => {
    model.off('change:spec', onSpecChange);
    model.off('change:height', onHeightChange);
    model.off('change:hidden', onHiddenChange);
    model.off('change:pick', onPickChange);
    model.off('change:picked', onPickedChange);
    model.off('change:feature_tooltip', onTooltipChange);
    model.off('change:filters', onFiltersChange);
    stopGrammar?.();
  };
}

export default { render };
