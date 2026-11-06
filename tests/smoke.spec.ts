import { expect, test } from '@playwright/test';
import type { Page } from '@playwright/test';
import { readFileSync, readdirSync } from 'node:fs';
import { join } from 'node:path';

const ROOT = join(__dirname, '..');
// The Overpass example needs the network.
const NEEDS_NETWORK = new Set(['osm_api_spec', 'osm_api']);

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

test.beforeEach(async ({ page }) => {
    problems = [];
    page.on('pageerror', (error) => problems.push(error.message));
    page.on('console', (message) => message.type() === 'error' && problems.push(message.text()));
    await page.goto('/harness.html');
    await page.waitForFunction(() => window.ready);
});

test.afterEach(() => {
    expect(problems, 'errors in the page').toEqual([]);
});

/** The share of a widget's pixels that differ from its background, outside the menu button and the legend. */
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
