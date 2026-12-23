import { expect, test } from '@playwright/test';
import type { Page } from '@playwright/test';

// Map features of autk-grammar on autk 5, checked by the pixels drawn, on a map of two squares: West fills the left half of the
// view, East the right half.
const square = (west: number, name: string) => ({
    type: 'Feature',
    properties: { name },
    geometry: { type: 'Polygon', coordinates: [[[west, 0], [west + 1, 0], [west + 1, 1], [west, 1], [west, 0]]] },
});
const ZONES = {
    type: 'geojson',
    outputTableName: 'zones',
    coordinateFormat: 'EPSG:4326',
    geojsonObject: { type: 'FeatureCollection', features: [square(0, 'West'), square(1, 'East')] },
};

declare global {
    interface Window {
        ready: boolean;
        runWidget: (spec: unknown, index: number) => Promise<{ error: string | null }>;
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

async function render(page: Page, spec: unknown) {
    const info = await page.evaluate((s) => window.runWidget(s, 0), spec);
    expect(info.error, 'the widget shows an error').toBeNull();
    await page.waitForTimeout(2500);
}

/** The color drawn at a point of the map's canvas, given as fractions of its width and height. */
async function colorAt(page: Page, x: number, y: number): Promise<[number, number, number]> {
    const canvas = page.locator('#w0 canvas').first();
    const box = (await canvas.boundingBox())!;
    const png = await canvas.screenshot();
    return page.evaluate(async ([base64, px, py]) => {
        const image = new Image();
        image.src = `data:image/png;base64,${base64}`;
        await image.decode();
        const context = Object.assign(document.createElement('canvas'), { width: image.width, height: image.height }).getContext('2d')!;
        context.drawImage(image, 0, 0);
        const [r, g, b] = context.getImageData(Math.round(px * image.width), Math.round(py * image.height), 1, 1).data;
        return [r, g, b] as [number, number, number];
    }, [png.toString('base64'), x, y, box.width] as const);
}

/** Whether a color is mostly the given channel: red 0, green 1, blue 2. */
const leans = (color: [number, number, number], channel: number) =>
    color[channel] > 120 && color.every((value, i) => i === channel || value < color[channel] - 60);

for (const hide of ['menu', 'legend']) {
    test(`map controls hide only the ${hide}`, async ({ page }) => {
        await render(page, {
            data: [ZONES],
            map: {
                showUi: { [hide]: false },
                layerRefs: [{
                    dataRef: 'zones', title: 'zones_layer', getFnv: 'name', isColorMap: true,
                    colorMapDomain: ['West', 'East'], colorMapCategoryColors: ['#ff0000', '#00ff00'],
                }],
            },
        });
        await expect(page.locator('#w0 [id*="autkMapUi"]')).toBeVisible({ visible: hide !== 'menu' });
        await expect(page.locator('#w0 [id*="autkMapLegend"]')).toBeVisible({ visible: hide !== 'legend' });
    });
}

test('colorMapCategoryColors gives each category its own color', async ({ page }) => {
    await render(page, {
        data: [ZONES],
        map: { layerRefs: [{
            dataRef: 'zones', title: 'zones_layer', getFnv: 'name', isColorMap: true, opacity: 1,
            colorMapDomain: ['West', 'East'], colorMapCategoryColors: ['#ff0000', '#00ff00'],
        }] },
    });
    const west = await colorAt(page, 0.3, 0.5);
    const east = await colorAt(page, 0.7, 0.5);
    expect(leans(west, 0), `West is red, got ${west}`).toBe(true);
    expect(leans(east, 1), `East is green, got ${east}`).toBe(true);
});

test('basemap draws web map tiles under the layers and shows their attribution', async ({ page }) => {
    const tiles: string[] = [];
    page.on('request', (request) => {
        if (request.url().includes('/tiles/')) tiles.push(request.url());
    });
    await render(page, {
        data: [ZONES],
        map: {
            layerRefs: [{ dataRef: 'zones', title: 'zones_layer', color: '#4a90e2', opacity: 0 }],
            // The test server answers every tile with magenta.
            basemap: { source: { urlTemplate: '/tiles/{z}/{x}/{y}.png', attribution: 'Test tiles' }, title: 'Magenta' },
        },
    });
    expect(tiles.length, 'tiles were requested').toBeGreaterThan(0);
    const center = await colorAt(page, 0.5, 0.5);
    expect(center[0] > 200 && center[1] < 60 && center[2] > 200, `the tiles show through the transparent layer, got ${center}`).toBe(true);
    await expect(page.locator('#w0').getByText('Test tiles')).toBeVisible();
});
