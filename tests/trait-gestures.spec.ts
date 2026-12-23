import { expect, test } from '@playwright/test';
import type { Page } from '@playwright/test';

// The widget's map traits, on a map of two squares: zone 0 fills the left half of the view, zone 1 the right half.
const square = (west: number, name: string) => ({
    type: 'Feature',
    properties: { name, population: name === 'West' ? 1200 : 3400 },
    geometry: { type: 'Polygon', coordinates: [[[west, 0], [west + 1, 0], [west + 1, 1], [west, 1], [west, 0]]] },
});
const SPEC = {
    data: [{
        type: 'geojson',
        outputTableName: 'zones',
        coordinateFormat: 'EPSG:4326',
        geojsonObject: { type: 'FeatureCollection', features: [square(0, 'West'), square(1, 'East')] },
    }],
    map: { layerRefs: [{ dataRef: 'zones', title: 'zones_layer', color: '#4a90e2', stroke: '#2c5aa0' }] },
};
const WEST = { x: 0.3, y: 0.5 };
const EAST = { x: 0.7, y: 0.5 };

type Writes = { widget: number; picked?: Record<string, number[]>; selections?: Record<string, number[]> }[];

declare global {
    interface Window {
        ready: boolean;
        writes: Writes;
        runWidget: (spec: unknown, index: number, traits?: Record<string, unknown>) => Promise<{ error: string | null }>;
        setTrait: (index: number, name: string, value: unknown) => void;
    }
}

let problems: string[] = [];

test.beforeEach(async ({ page }) => {
    problems = [];
    page.on('pageerror', (error) => problems.push(error.message));
    page.on('console', (message) => {
        if (message.type() === 'error') problems.push(message.text());
    });
    await page.goto('/harness.html');
    await page.waitForFunction(() => window.ready);
});

test.afterEach(() => {
    expect(problems, 'errors in the page').toEqual([]);
});

async function render(page: Page, traits: Record<string, unknown>) {
    const info = await page.evaluate(([s, t]) => window.runWidget(s, 0, t), [SPEC, traits] as const);
    expect(info.error, 'the widget shows an error').toBeNull();
    await page.waitForTimeout(2500);
}

/** A point of the map's canvas, as fractions of its width and height. */
async function at(page: Page, { x, y }: { x: number; y: number }) {
    const box = (await page.locator('#w0 canvas').first().boundingBox())!;
    return { x: box.x + box.width * x, y: box.y + box.height * y };
}

async function doubleClick(page: Page, where: { x: number; y: number }) {
    const { x, y } = await at(page, where);
    await page.mouse.dblclick(x, y);
    await page.waitForTimeout(600);
}

/** What the zones layer shows: the ids it highlights and the ids it hides. */
async function zonesLayer(page: Page, id = 'zones_layer'): Promise<{ highlighted: number[]; skipped: number[] }> {
    return page.evaluate(id => {
        const grammar = (document.querySelector('#w0 > div') as unknown as {
            __autarkGrammar: { maps: { layerManager: { layers: { layerInfo: { id: string }; highlightedIds?: number[]; skippedIds?: number[] }[] } }[] };
        }).__autarkGrammar;
        const layer = grammar.maps[0].layerManager.layers.find((l) => l.layerInfo.id === id)!;
        return { highlighted: [...(layer.highlightedIds ?? [])].sort(), skipped: [...(layer.skippedIds ?? [])].sort() };
    }, id);
}

/**
 * Sends a new spec and waits until the map it draws is up. The widget destroys the old grammar at once, and leaves it on
 * its container until the new one has run, which takes longer on a busy machine.
 */
async function rebuild(page: Page, spec: unknown) {
    const grammarOf = () => (document.querySelector('#w0 > div') as unknown as { __autarkGrammar: unknown }).__autarkGrammar;
    const previous = await page.evaluateHandle(grammarOf);
    await page.evaluate((s) => window.setTrait(0, 'spec', s), spec);
    await page.waitForFunction((old) => {
        const container = document.querySelector('#w0 > div') as unknown as { __autarkGrammar: unknown };
        return container.__autarkGrammar !== old;
    }, previous, { timeout: 60_000 });
}

const lastPicked = async (page: Page) => (await page.evaluate(() => window.writes)).at(-1)?.picked;

test('pick: a double click on a feature reports it in `picked`, and a second one takes it out', async ({ page }) => {
    await render(page, { pick: ['zones'], picked: {} });
    await doubleClick(page, WEST);
    expect(await lastPicked(page)).toEqual({ zones: [0] });
    expect((await zonesLayer(page)).highlighted).toEqual([0]);
    await doubleClick(page, WEST);
    expect(await lastPicked(page)).toEqual({ zones: [] });
});

test('picked: setting it from the kernel highlights exactly those features, and [] clears them', async ({ page }) => {
    await render(page, { pick: ['zones'], picked: {} });
    await page.evaluate(() => window.setTrait(0, 'picked', { zones: [1] }));
    await page.waitForTimeout(300);
    expect((await zonesLayer(page)).highlighted).toEqual([1]);
    await page.evaluate(() => window.setTrait(0, 'picked', { zones: [] }));
    await page.waitForTimeout(300);
    expect((await zonesLayer(page)).highlighted).toEqual([]);
});

test('picked: a table left out of `pick` is not reported', async ({ page }) => {
    await render(page, { pick: [], picked: {} });
    await doubleClick(page, WEST);
    expect(await lastPicked(page)).toBeUndefined();
});

test('hidden: features listed are not drawn, and a table left out is drawn in full again', async ({ page }) => {
    await render(page, { hidden: { zones: [0] } });
    expect((await zonesLayer(page)).skipped, 'applied when the map is drawn').toEqual([0]);
    await page.evaluate(() => window.setTrait(0, 'hidden', { zones: [1] }));
    await page.waitForTimeout(300);
    expect((await zonesLayer(page)).skipped).toEqual([1]);
    await page.evaluate(() => window.setTrait(0, 'hidden', {}));
    await page.waitForTimeout(300);
    expect((await zonesLayer(page)).skipped).toEqual([]);
});

test('hidden: a hidden feature cannot be picked', async ({ page }) => {
    await render(page, { pick: ['zones'], picked: {}, hidden: { zones: [0] } });
    await doubleClick(page, WEST);
    expect((await lastPicked(page))?.zones ?? [], 'nothing picked on the hidden West').toEqual([]);
    await doubleClick(page, EAST);
    expect(await lastPicked(page)).toEqual({ zones: [1] });
});

test('hidden: a new spec rebuilds the map, and the trait is applied to it again', async ({ page }) => {
    await render(page, { hidden: { zones: [1] } });
    await rebuild(page, SPEC);
    expect((await zonesLayer(page)).skipped).toEqual([1]);
});

/** The tooltip the map shows now, as text, or null. */
async function tooltip(page: Page): Promise<string | null> {
    return page.evaluate(() => {
        const grammar = (document.querySelector('#w0 > div') as unknown as { __autarkGrammar: { maps: { tooltipElement?: HTMLElement | null }[] } }).__autarkGrammar;
        const element = grammar.maps[0].tooltipElement;
        return element && element.isConnected && element.style.display !== 'none' ? element.textContent : null;
    });
}

async function hover(page: Page, where: { x: number; y: number }) {
    const { x, y } = await at(page, where);
    await page.mouse.move(x - 20, y, { steps: 2 });
    await page.mouse.move(x, y, { steps: 4 });
    await page.waitForTimeout(600);
}

test('a filter targets an unnamed plot sharing its table name with a layer', async ({ page }) => {
    const info = await page.evaluate(s => window.runWidget(s, 0), {
        ...SPEC,
        map: { id: 'map1', layerRefs: [{ dataRef: 'zones' }] },
        plot: [
            { id: 'source', dataRef: 'zones', mark: 'scatter', axis: ['population', 'population'], events: ['click'], height: 170 },
            { dataRef: 'zones', mark: 'table', axis: ['name', 'population'] },
        ],
        links: [{ source: 'source', target: 'zones', action: 'filter' }],
    });
    expect(info.error).toBeNull();
    const rows = page.locator('#w0 tr.autkMark');
    await expect(rows).toHaveCount(2);
    await page.locator('#w0 circle.autkMark').nth(1).click({ force: true });
    await expect(rows).toHaveCount(1);
    await expect(rows.first()).toContainText('East');
    expect((await zonesLayer(page, 'zones')).skipped).toEqual([]);
});

test('filtering keeps original plot positions and respects live hidden rows on clear', async ({ page }) => {
    const spec = {
        ...SPEC,
        map: { ...SPEC.map, id: 'm' },
        plot: [
            { id: 'source', dataRef: 'zones', mark: 'scatter', axis: ['population', 'population'], events: ['click'], height: 170 },
            { id: 'detail', dataRef: 'zones', mark: 'table', axis: ['name', 'population'], events: ['click'] },
        ],
        links: [
            { source: 'source', target: 'detail', action: 'filter' },
            { source: 'source', target: 'm', action: 'filter' },
            { source: 'detail', target: 'm' },
        ],
    };
    const info = await page.evaluate(s => window.runWidget(s, 0), spec);
    expect(info.error).toBeNull();
    const rows = page.locator('#w0 tr.autkMark');
    const east = page.locator('#w0 circle.autkMark').nth(1);
    await expect(rows).toHaveCount(2);
    await east.click({ force: true });
    await expect(rows).toHaveCount(1);
    await expect(rows.first()).toContainText('East');
    expect((await zonesLayer(page)).skipped).toEqual([0]);
    await rows.first().click();
    expect((await zonesLayer(page)).highlighted).toEqual([1]);
    const writes = await page.evaluate(() => window.writes);
    expect(writes.at(-1)?.selections).toEqual({ source: [1], detail: [1] });
    await page.evaluate(() => window.setTrait(0, 'hidden', { zones: [1] }));
    expect((await zonesLayer(page)).skipped).toEqual([0, 1]);
    await east.click({ force: true });
    await expect(rows).toHaveCount(2);
    expect((await zonesLayer(page)).skipped).toEqual([1]);
});

test('map parameters stay local to a map and release controls on a new spec', async ({ page }) => {
    const map = {
        ...SPEC.map, params: [
            { name: 'Style', target: 'style', value: 'dark' },
            { name: 'Fill', target: 'opacity', layer: 'zones_layer', value: 0.375 },
            { name: 'Outline', target: 'showBorders', layer: 'zones_layer', value: false },
        ],
    };
    const result = await page.evaluate(s => window.runWidget(s, 0), { ...SPEC, map: [map, map] });
    expect(result.error).toBeNull();
    const fills = page.getByRole('slider', { name: 'Fill' });
    await expect(fills).toHaveCount(2);
    await expect(fills.first()).toHaveValue('0.375');
    const old = await fills.first().elementHandle();
    await fills.first().press('Home');
    await expect(fills.first()).toHaveAttribute('aria-valuetext', '0%');
    await page.getByRole('combobox', { name: 'Style' }).last().selectOption('apple');
    await page.getByRole('checkbox', { name: 'Outline' }).first().check();
    const states = await page.evaluate(() => {
        const grammar = (document.querySelector('#w0 > div') as any).__autarkGrammar;
        return grammar.maps.map((map: any) => {
            const info = map.layerManager.searchByLayerId('zones_layer').layerRenderInfo;
            return [map.style.currentStyle, info.opacity, info.showBorders];
        });
    });
    expect(states).toEqual([['dark', 0, true], ['apple', 0.375, false]]);
    expect(await page.evaluate(() => window.writes)).toEqual([]);
    await page.evaluate(s => window.setTrait(0, 'spec', s), SPEC);
    await expect(fills).toHaveCount(0);
    await expect(page.locator('#w0 canvas')).toHaveCount(1);
    await old.evaluate(node => {
        (node as HTMLInputElement).value = '1';
        node.dispatchEvent(new Event('input'));
    });
    expect(await old.getAttribute('aria-valuetext')).toBe('0%');
});

test('removing a tooltip preserves linked plot hover', async ({ page }) => {
    const linked = {
        ...SPEC,
        plot: { id: 'people', dataRef: 'zones', mark: 'scatter', axis: ['population', 'population'], events: ['hover'], mapRef: 'zones' },
    };
    const info = await page.evaluate(s => window.runWidget(s, 0, { feature_tooltip: { zones: { name: 'Zone' } } }), linked);
    expect(info.error).toBeNull();
    await page.evaluate(() => window.setTrait(0, 'feature_tooltip', {}));
    const { x, y } = await at(page, WEST);
    await page.mouse.move(x, y);
    await expect.poll(() => page.evaluate(() => {
        const grammar = (document.querySelector('#w0 > div') as any).__autarkGrammar;
        return [...grammar._plotRegistry.get('people')._plot._hoverFeatureIds];
    })).toEqual([0]);
    expect(await tooltip(page)).toBeNull();
    expect(await page.evaluate(() => window.writes)).toEqual([]);
});

test('feature_tooltip: hovering a feature shows its listed properties, under their labels, in order', async ({ page }) => {
    await render(page, { feature_tooltip: { zones: { name: 'Zone', population: 'People' } } });
    await hover(page, WEST);
    expect(await tooltip(page)).toBe('Zone: WestPeople: 1200');
    await hover(page, EAST);
    expect(await tooltip(page)).toBe('Zone: EastPeople: 3400');
});

test('feature_tooltip: a table taken out of the trait has no tooltip any more', async ({ page }) => {
    await render(page, { feature_tooltip: { zones: { name: 'Zone' } } });
    await hover(page, WEST);
    expect(await tooltip(page)).toBe('Zone: West');
    await page.evaluate(() => window.setTrait(0, 'feature_tooltip', {}));
    await hover(page, EAST);
    expect(await tooltip(page)).toBeNull();
});

test('feature_tooltip: a hidden feature has no tooltip', async ({ page }) => {
    await render(page, { feature_tooltip: { zones: { name: 'Zone' } }, hidden: { zones: [0] } });
    await hover(page, WEST);
    expect(await tooltip(page)).toBeNull();
    await hover(page, EAST);
    expect(await tooltip(page)).toBe('Zone: East');
});
