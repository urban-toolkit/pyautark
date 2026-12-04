// The widget's map traits (hidden, pick, picked, feature_tooltip) and a categorical layer's own colors, checked on the
// autk-map the bundle carries: each trait reaches the map, and a change from the kernel is applied at once.
import { expect, test } from '@playwright/test';

const square = (x: number, name: string, use: string) => ({
    type: 'Feature', properties: { name, use },
    geometry: { type: 'Polygon', coordinates: [[[-73.99 + x * 0.004, 40.75], [-73.987 + x * 0.004, 40.75], [-73.987 + x * 0.004, 40.753], [-73.99 + x * 0.004, 40.753], [-73.99 + x * 0.004, 40.75]]] },
});
const spec = {
    data: [{ type: 'geojson', outputTableName: 'sq', geojsonObject: { type: 'FeatureCollection', features: [square(0, 'a', 'park'), square(1, 'b', 'home'), square(2, 'c', 'park')] } }],
    map: { layerRefs: [{ dataRef: 'sq', getFnv: 'use', colorMapDomain: ['park', 'home'], colorMapCategoryColors: ['#2ca02c', '#d62728'] }] },
};

declare global {
    interface Window { ready: boolean }
}

test('hidden, pick, picked and feature_tooltip reach the map, and a layer keeps its own category colors', async ({ page }) => {
    const problems: string[] = [];
    page.on('pageerror', (error) => problems.push(error.message));
    page.on('console', (message) => (message.type() === 'error' || message.type() === 'warning') && problems.push(message.text()));
    await page.goto('/harness.html');
    await page.waitForFunction(() => window.ready);
    const result = await page.evaluate(async (s) => {
        const el = document.createElement('div');
        el.style.cssText = 'width:800px;height:600px';
        document.body.appendChild(el);
        const mod = await import('/autark-widget.js?traits');
        const values = new Map<string, unknown>([['spec', s], ['height', '600px'], ['selections', {}],
            ['hidden', { sq: [1] }], ['pick', ['sq']], ['picked', {}], ['feature_tooltip', { sq: { name: 'Name' } }]]);
        const handlers = new Map<string, () => void>();
        const model = {
            get: (name: string) => values.get(name), set: (name: string, value: unknown) => values.set(name, value),
            save_changes() {}, on: (event: string, handler: () => void) => handlers.set(event, handler), off() {},
        };
        const change = (name: string, value: unknown) => { values.set(name, value); handlers.get(`change:${name}`)!(); };
        await mod.default.render({ model, el });
        const { map, layerId } = (el.firstElementChild as any).__autarkGrammar.mapLayer('sq');
        const layer = () => map.layerManager.searchByLayerId(layerId);
        const out: Record<string, unknown> = {
            colors: layer().layerRenderInfo.colormap.config.colors,
            skipped: layer().skippedIds,
            isClick: layer().layerRenderInfo.isClick,
            isHover: layer().layerRenderInfo.isHover,
            tooltip: map.tooltip?.layerId === layerId ? map.tooltip.provider(0)?.textContent : null,
        };
        map.events.emit('click', { selection: [0], layerId });         // a pick, as autk-map reports it
        out.picked = values.get('picked');
        change('picked', { sq: [2] });
        out.highlighted = [...layer().highlightedIds];
        change('picked', { sq: [] });
        out.cleared = [...layer().highlightedIds];
        change('hidden', { sq: [0, 2] });
        out.skippedAfter = layer().skippedIds;
        change('hidden', {});
        out.shownAgain = layer().skippedIds;
        change('feature_tooltip', {});
        out.tooltipGone = !map.tooltip;
        out.isHoverAfter = layer().layerRenderInfo.isHover;
        return out;
    }, spec);
    expect(result).toEqual({
        colors: ['#2ca02c', '#d62728'], skipped: [1], isClick: true, isHover: true, tooltip: 'Name: a',
        picked: { sq: [0] }, highlighted: [2], cleared: [], skippedAfter: [0, 2], shownAgain: [],
        tooltipGone: true, isHoverAfter: false,
    });
    expect(problems).toEqual([]);
});
