import { expect, test } from '@playwright/test';
import type { Page } from '@playwright/test';
import { readFileSync, readdirSync } from 'node:fs';
import { join } from 'node:path';

const ROOT = join(__dirname, '..');
// The Overpass examples need the network: they run only with AUTARK_NETWORK=1.
const NEEDS_NETWORK = new Set(process.env.AUTARK_NETWORK === '1' ? [] : ['osm_api_spec', 'osm_api']);

const spec = (dir: string, file: string) => JSON.parse(readFileSync(join(dir, file), 'utf8'));
const files = (dir: string) => readdirSync(dir).filter((f) => f.endsWith('.json')).sort();
const SPEC_FILES = files(join(ROOT, 'examples', 'specs')).filter((f) => !NEEDS_NETWORK.has(f.replace('.json', '')));
const PYTHON_FILES = files(join(ROOT, 'tests', '.specs')).filter((f) => !NEEDS_NETWORK.has(f.replace('.json', '')));

declare global {
    interface Window {
        ready: boolean;
        writes: { widget: number; selections: Record<string, number[]> }[];
        runWidget: (spec: unknown, index: number) => Promise<{ canvases: number; svgs: number; error: string | null }>;
    }
}

let problems: string[] = [];

test('lisbon_raster preserves RGB channels without a category palette', async ({ page }) => {
    const example = spec(join(ROOT, 'tests', '.specs'), 'lisbon_raster.json');
    const layer = example.map.layerRefs[0];
    delete layer.colorMapDomain;
    delete layer.colorMapCategoryColors;
    await render(page, example);
    const stats = await page.evaluate(async () => {
        type Raster = { features: { properties: Record<string, ArrayLike<number>> }[] };
        type Layer = { rasterMode: string; rasterData: Float32Array };
        type Host = { __autarkGrammar: {
            grammarEngine: { context: { getRaster(name: string): Promise<Raster> } };
            maps: { layerManager: { searchByLayerId(name: string): Layer } }[];
        } };
        const grammar = (document.querySelector('#w0 > div') as unknown as Host).__autarkGrammar;
        const { rasterMode, rasterData } = grammar.maps[0].layerManager.searchByLayerId('land_cover');
        const source = await grammar.grammarEngine.context.getRaster('land_cover');
        const { band_1: r, band_2: g, band_3: b } = source.features[0].properties;
        let opaque = 0;
        let different = 0;
        for (let i = 0; i < r.length; i++) {
            if (!rasterData[i * 4 + 3]) continue;
            opaque++;
            if (rasterData[i * 4] !== r[i] || rasterData[i * 4 + 1] !== g[i] || rasterData[i * 4 + 2] !== b[i]) different++;
        }
        return { rasterMode, opaque, different };
    });
    expect(stats.rasterMode).toBe('rgb');
    expect(stats.opaque).toBeGreaterThan(0);
    expect(stats.different).toBe(0);
});

test('heatmap smoothing and normalization operate on the raster values', async ({ page }) => {
    const example = spec(join(ROOT, 'tests', '.specs'), 'heatmap_geojson.json');
    const raw = example.data.find((entry: { type: string }) => entry.type === 'heatmap');
    example.data.push({
        ...raw, outputTableName: 'normalized', groupBy: [{ ...raw.groupBy[0], normalize: true }],
    }, { ...raw, outputTableName: 'smoothed', smoothingSigma: 1.5 },
    { ...raw, outputTableName: 'zero', smoothingSigma: 0 });
    const result = await page.evaluate((input) => window.runWidget(input, 0), example);
    expect(result.error).toBeNull();
    const [counts, normalized, smoothed, zero] = await page.evaluate(async () => {
        // Read the raster before the map applies its own color scale.
        type Raster = { features: { properties: { band_1: ArrayLike<number> } }[] };
        type Db = { getRaster(name: string): Promise<Raster> };
        type Host = { __autarkGrammar: { grammarEngine: { context: Db } } };
        const host = document.querySelector('#w0 > div') as unknown as Host;
        const db = host.__autarkGrammar.grammarEngine.context;
        const values = async (name: string) => Array.from((await db.getRaster(name)).features[0].properties.band_1);
        return [await values('heatmap'), await values('normalized'), await values('smoothed'), await values('zero')];
    });
    expect(counts).toHaveLength(raw.grid.rows * raw.grid.columns);
    expect(zero).toEqual(counts);
    expect(smoothed).toHaveLength(counts.length);
    expect(Math.max(...smoothed)).toBeLessThan(Math.max(...counts));
    expect(smoothed.some(value => !Number.isInteger(value))).toBe(true);
    expect(normalized).toHaveLength(counts.length);
    const min = Math.min(...counts);
    const range = Math.max(...counts) - min;
    expect(range).toBeGreaterThan(1);
    const errors = counts.map((value, i) => Math.abs((value - min) / range - normalized[i]));
    expect(Math.max(...errors)).toBeLessThan(1e-6);
});

test.beforeEach(async ({ page }) => {
    problems = [];
    page.on('pageerror', (error) => problems.push(error.message));
    page.on('console', (message) => {
        if (message.type() !== 'error') return;
        // Overpass answers a busy moment with a 502 to 504, which autk-db retries; the browser still logs each one.
        if (process.env.AUTARK_NETWORK === '1' && /status of 50[234]/.test(message.text())) return;
        problems.push(message.text());
    });
    await page.goto('/harness.html');
    await page.waitForFunction(() => window.ready);
});

test.afterEach(() => {
    expect(problems, 'errors in the page').toEqual([]);
});

/** The share of a widget's pixels that differ from its background, outside the menu button, the legend and the credit. */
async function paintedFraction(page: Page, index: number): Promise<number> {
    const png = await page.locator(`#w${index}`).screenshot();
    return page.evaluate(async (base64) => {
        const image = new Image();
        image.src = `data:image/png;base64,${base64}`;
        await image.decode();
        const canvas = document.createElement('canvas');
        canvas.width = image.width;
        canvas.height = image.height;
        const context = canvas.getContext('2d')!;
        context.drawImage(image, 0, 0);
        const { data } = context.getImageData(0, 0, image.width, image.height);
        const counts = new Map<number, number>();
        for (let i = 0; i < data.length; i += 4) {
            const key = (data[i] << 16) | (data[i + 1] << 8) | data[i + 2];
            counts.set(key, (counts.get(key) ?? 0) + 1);
        }
        const background = [...counts.entries()].sort((a, b) => b[1] - a[1])[0][0];
        let other = 0;
        let total = 0;
        for (let y = 0; y < image.height; y++) {
            for (let x = 0; x < image.width; x++) {
                if ((x < 70 && y < 70) || (x > image.width - 280 && y > image.height - 100)) continue;
                if (x < 120 && y > image.height - 30) continue; // "Made with Autark", drawn on an empty map too
                const i = (y * image.width + x) * 4;
                total++;
                if (((data[i] << 16) | (data[i + 1] << 8) | data[i + 2]) !== background) other++;
            }
        }
        return other / total;
    }, png.toString('base64'));
}

async function render(page: Page, spec: unknown, index = 0) {
    const info = await page.evaluate(([s, i]) => window.runWidget(s, i as number), [spec, index] as const);
    expect(info.error, 'the widget shows an error').toBeNull();
    // The maps and plots draw after the promise resolves.
    await page.waitForTimeout(2500);
    return info;
}

for (const file of SPEC_FILES) {
    test(`draws examples/specs/${file}`, async ({ page }) => {
        const info = await render(page, spec(join(ROOT, 'examples', 'specs'), file));
        expect(info.canvases + info.svgs, 'the widget draws something').toBeGreaterThan(0);
        if (info.canvases > 0) expect(await paintedFraction(page, 0), 'the map is blank').toBeGreaterThan(0.00005);
    });
}

for (const file of PYTHON_FILES) {
    test(`draws the Python example ${file.replace('.json', '')}`, async ({ page }) => {
        const info = await render(page, spec(join(ROOT, 'tests', '.specs'), file));
        expect(info.canvases + info.svgs, 'the widget draws something').toBeGreaterThan(0);
        if (info.canvases > 0) expect(await paintedFraction(page, 0), 'the map is blank').toBeGreaterThan(0.00005);
    });
}

test('several widgets in one page each draw their own map', async ({ page }) => {
    // A notebook shows many widgets in one page. Canvas ids once repeated from widget to widget, so every map was
    // drawn into the first canvas and the others stayed blank.
    const names = ['geojson_lines_vis', 'standalone_geojson_vis', 'standalone_points_geojson_vis', 'layer_opacity'];
    for (const [index, name] of names.entries()) await render(page, spec(join(ROOT, 'tests', '.specs'), `${name}.json`), index);
    for (const index of names.keys()) expect(await paintedFraction(page, index), `widget ${index} is blank`).toBeGreaterThan(0.00005);
    const ids = await page.evaluate(() => [...document.querySelectorAll('canvas')].map((c) => c.id));
    expect(new Set(ids).size, 'canvas ids are unique').toBe(ids.length);
});

test('brushing a histogram with the mouse selects features and highlights them on the map', async ({ page }) => {
    await render(page, spec(join(ROOT, 'examples', 'specs'), '14-linked-map-histogram.json'));
    const area = page.locator('#w0 svg').first();
    await expect(area).toBeVisible();
    const box = (await page.locator('#w0 svg rect.overlay').first().boundingBox())!;
    expect(box, 'the histogram has a brush area').not.toBeNull();

    await page.mouse.move(box.x + box.width * 0.05, box.y + box.height / 2);
    await page.mouse.down();
    await page.mouse.move(box.x + box.width * 0.4, box.y + box.height / 2, { steps: 8 });
    await page.mouse.up();
    await page.waitForTimeout(500);

    const writes = await page.evaluate(() => window.writes);
    const ids = writes.at(-1)?.selections['height_brush'] ?? [];
    expect(ids.length, 'the brush selected features').toBeGreaterThan(0);

    const highlighted = await page.evaluate(() => {
        const grammar = (document.querySelector('#w0 > div') as unknown as { __autarkGrammar: { maps: { layerManager: { layers: { layerInfo: { id: string }; highlightedIds?: number[] }[] } }[] } }).__autarkGrammar;
        const layer = grammar.maps[0].layerManager.layers.find((l) => l.layerInfo.id === 'buildings_layer');
        return layer?.highlightedIds ?? [];
    });
    expect([...highlighted].sort()).toEqual([...ids].sort());
});

/** The ids each layer of the first widget's first map highlights, by layer id. */
async function highlightedByLayer(page: Page): Promise<Record<string, number[]>> {
    return page.evaluate(() => {
        const grammar = (document.querySelector('#w0 > div') as unknown as { __autarkGrammar: { maps: { layerManager: { layers: { layerInfo: { id: string }; highlightedIds?: number[] }[] } }[] } }).__autarkGrammar;
        return Object.fromEntries(grammar.maps[0].layerManager.layers.map((l) => [l.layerInfo.id, [...(l.highlightedIds ?? [])]]));
    });
}

for (const name of ['scatterplot_click', 'table_click']) {
    test(`clicking a mark of ${name} selects its feature and highlights it on the map`, async ({ page }) => {
        await render(page, spec(join(ROOT, 'tests', '.specs'), `${name}.json`));
        await expect(page.locator('#w0 .autkMark').nth(3)).toBeVisible();
        // The element itself, not its position: a table moves its rows when the selection changes.
        const mark = (await page.locator('#w0 .autkMark').nth(3).elementHandle())!;
        const expected = await mark.evaluate((element) => [...((element as unknown as { __data__: { autkIds: number[] } }).__data__.autkIds)]);
        expect(expected.length, 'the mark stands for features').toBeGreaterThan(0);

        await mark.click({ force: true });
        await page.waitForTimeout(500);
        expect(await mark.evaluate((element) => element.isConnected), 'the mark is still drawn').toBe(true);
        const ids = (await page.evaluate(() => window.writes)).at(-1)?.selections['picked'] ?? [];
        expect([...ids].sort(), 'the click selected the mark\'s features').toEqual([...expected].sort());
        expect(Object.values(await highlightedByLayer(page)).map((l) => l.sort()), 'the map highlights them')
            .toContainEqual([...expected].sort());

        await mark.click({ force: true });
        await page.waitForTimeout(500);
        const cleared = (await page.evaluate(() => window.writes)).at(-1)?.selections['picked'] ?? [];
        expect(cleared, 'a second click clears the selection').toEqual([]);
    });
}
