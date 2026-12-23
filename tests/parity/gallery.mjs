import { build } from 'vite';
import { chromium } from 'playwright';
import { execFileSync } from 'node:child_process';
import { mkdirSync } from 'node:fs';
import assert from 'node:assert/strict';
import { fileURLToPath } from 'node:url';
import { resolve } from 'node:path';

const revision = '27750076fdacf02151cc8eb27947717d54d32c59';
const cases = JSON.parse(execFileSync(process.env.PYTHON || 'python3',
    [fileURLToPath(new URL('./gallery.py', import.meta.url))], { maxBuffer: 8 * 1024 * 1024 }));
const vectorCases = ['S01', 'D04', 'D01', 'D02', 'A01', 'A02', 'A03', 'A05', 'A06'];
const tileCases = ['B02', 'B01', 'T01', 'T02', 'T03'];
const linkedCharts = ['P01', 'P03', 'P04', 'P05', 'P06', 'P07'];
const files = {
    S01: 'autk-map/colormap-values', D04: 'autk-map/csv-wkt-vis', I01: 'autk-map/building-picking',
    D01: 'autk-map/standalone-geojson-vis',
    D02: 'autk-map/standalone-geographic-geojson-vis',
    B02: 'autk-map/osm-layers-pbf-imagery',
    A01: 'autk-map/spatial-join',
    A02: 'autk-map/spatial-join-multi',
    A03: 'autk-map/spatial-join-near',
    A05: 'autk-map/compute-function',
    A06: 'autk-map/compute-render-osm-sky-exposure',
    P01: 'autk-plot/barchart-click', P03: 'autk-plot/histogram-brush',
    P04: 'autk-plot/heatmatrix-click', P05: 'autk-plot/table-click',
    P06: 'autk-plot/parallel-coordinates', P07: 'autk-plot/temporal-events-click',
    A07: 'autk-map/compute-render-osm-view-score', A08: 'autk-map/compute-render-osm-visibility',
    A09: 'autk-map/manhattan-taxi-flows',
    B01: 'autk-map/tiles-basemap', T02: 'autk-map/terrain-tiles',
    T01: 'autk-map/osm-layers-pbf-terrain', T03: 'autk-map/osm-layers-pbf-imagery-terrain',
    P11: 'autk-plot/bubble-annotations', P12: 'autk-plot/grouped-bars',
    P08: 'autk-plot/boxplot-district',
    P09: 'autk-plot/two-linked-plots', P10: 'autk-plot/scatterplot-series',
    S03: 'autk-map/map-styles', S04: 'autk-map/layer-opacity',
    B03: 'autk-map/geotiff-vis',
    D06: 'autk-map/osm-layers-pbf',
    D03: 'autk-map/geojson-vis', I02: 'autk-map/building-hiding', I03: 'autk-map/camera-animation-vis',
    T04: 'autk-map/terrain-layers-niteroi', A04: 'autk-map/heatmap-vis', P02: 'autk-plot/scatterplot-brush',
};
const git = path => execFileSync('git', ['-C', process.env.AUTARK_REPO || '../autark',
    'show', revision + ':gallery/' + path], { maxBuffer: 32 * 1024 * 1024 });

// Compile the tagged Gallery modules against the same npm libraries as the widget.
// Replace the surrounding Gallery shell and expose the objects used by the examples.
function reference(id) {
    const source = git('src/' + files[id] + '.ts').toString();
    return source.replace(/import .* from '..\/example';/, `
        const onExampleDispose = () => {};
        const exampleVariant = () => window.variant;
        const exampleChoices = exampleVariant;
    `).replace('void runExample(main);', 'export { main };')
        .replace('void runExample(main, true);', 'export { main };')
        .replace('startPbfBasemap({', 'export const main = () => startPbfBasemap({')
        .replace('const [neighborhoods] = await Promise.all([', 'window.db = db; const [neighborhoods] = await Promise.all([')
        .replace('currentSelectedTrips = rows.map', 'window.matches = currentSelectedTrips = rows.map')
        .replace('currentSelectedTrips = null;', 'window.matches = currentSelectedTrips = null;')
        .replace('const example = new ComputeRenderOsm', 'const example = window.example = new ComputeRenderOsm')
        .replace('this.updateSelectedBuildingInfo(pickedBuilding', 'window.metrics = thematicByWindowId; this.updateSelectedBuildingInfo(pickedBuilding')
        .replace('await this.computeVisibilityFromBuilding(pickedId);', 'await this.computeVisibilityFromBuilding(pickedId); window.done = true;')
        // The D03 and D06 modules construct databases at import time. Expose only the running example's DB.
        .replace('await db.init()', 'window.db = db; await db.init()')
        .replace('const map = new AutkMap(', 'const map = window.map = new AutkMap(')
        .replace("this.map.events.on(MapEvent.CLICK", "this.map.events.on( MapEvent.CLICK")
        .replace("map.events.on(MapEvent.CLICK", "window.clickEvent = MapEvent.CLICK; map.events.on(MapEvent.CLICK")
        .replace('void runExample(async () => onExampleDispose(await main()), true);', 'export { main };')
        .replace('const timeline = new AutkPlot(', 'const timeline = window.timeline = new AutkPlot(')
        .replace('const locations = new AutkPlot(', 'const locations = window.locations = new AutkPlot(')
        .replace('plots = [...scatters, hourly]', 'plots = window.taxiPlots = [...scatters, hourly]')
        .replace('const scatter = new AutkPlot(', 'const scatter = window.scatter = new AutkPlot(')
        .replace('const histogram = new AutkPlot(', 'const histogram = window.histogram = new AutkPlot(')
        .replace('const plot = new AutkPlot(', 'const plot = window.plot = new AutkPlot(')
        .replace('smoothingSigma: cells / 40', 'smoothingSigma: window.raw ? undefined : cells / 40');
}

const modules = Object.fromEntries(Object.keys(files).map(id => [id + '.ts', reference(id)]));
modules['road-length.ts'] = git('src/autk-map/road-length.ts').toString();
modules['corine-palette.ts'] = git('src/autk-map/corine-palette.ts').toString();
modules['reference-data.ts'] = git('src/autk-plot/reference-data.ts').toString();
modules['camera-tour-route.ts'] = git('src/autk-map/camera-tour-route.ts').toString();
for (const key of ['tiles-example', 'terrain-example', 'osm-layers-pbf-example', 'osm-layers-pbf-basemap']) {
    modules[key + '.ts'] = git('src/autk-map/' + key + '.ts').toString()
        .replace(/import .* from '..\/example';/, 'const onExampleDispose = () => {}; const runExample = fn => fn();')
        .replace('void runExample(async', 'return runExample(async')
        .replace('this.db = cityDatabase', 'window.db = this.db = cityDatabase')
        .replace('this.map = new AutkMap', 'window.map = this.map = new AutkMap');
}
modules['bench.ts'] = `
    export { ColorMap } from '@urban-toolkit/autk-core';
    export { AutkGrammar } from '@urban-toolkit/autk-grammar';
    export const load = { ${Object.keys(files).map(id => id + ': () => import("./' + id + '.ts")').join(',')} };
`;
const result = await build({
    configFile: false, logLevel: 'error',
    plugins: [{
        name: 'gallery-modules',
        resolveId(id) {
            const key = id.split('/').pop().replace(/^(road-length|camera-tour-route|reference-data|corine-palette|tiles-example|terrain-example|osm-layers-pbf-example|osm-layers-pbf-basemap)$/, '$1.ts');
            if (Object.hasOwn(modules, key)) return resolve(key);
        },
        load(id) { return modules[id.split('/').pop()]; },
    }],
    build: { write: false, lib: { entry: 'bench.ts', formats: ['es'], fileName: 'bench' },
        rollupOptions: { output: { inlineDynamicImports: true } } },
});
const bundle = result[0].output[0].code;


async function run(name, mode) {
    const id = name.slice(0, 3);
    const page = await browser.newPage({ viewport: { width: 1000, height: ['P09', 'P12'].includes(id) ? 960 : 760 } });
    const errors = [];
    const timeout = setTimeout(() => void page.close(), 120000);
    page.on('pageerror', e => errors.push(e.message));
    try {
        if (tileCases.includes(id)) {
            // Constant Terrarium elevation of 100 m and an opaque imagery tile.
            for (const [host, color] of [['s3.amazonaws.com/elevation-tiles-prod/terrarium', '#806400'],
                [['T03', 'B02'].includes(id) ? 'tile.openstreetmap.org' : 'server.arcgisonline.com', '#c088cc']]) {
                const png = await page.evaluate(color => {
                    const canvas = document.createElement('canvas');
                    canvas.width = canvas.height = 256;
                    const ctx = canvas.getContext('2d');
                    ctx.fillStyle = color;
                    ctx.fillRect(0, 0, 256, 256);
                    return canvas.toDataURL().split(',')[1];
                }, color);
                await page.route('https://' + host + '/**', route => route.fulfill({
                    body: Buffer.from(png, 'base64'), contentType: 'image/png', headers: { 'access-control-allow-origin': '*' },
                }));
            }
        }
        await page.route('http://127.0.0.1:8765/**', route => {
            const path = new URL(route.request().url()).pathname.slice(1);
            if (path === 'bench.js') return route.fulfill({ body: bundle, contentType: 'text/javascript' });
            if (/^data\/[\w.-]+$/.test(path)) return route.fulfill({ body: git('public/' + path) });
            if (path === 'harness.html') return route.fulfill({ path: 'tests/harness.html' });
            if (/^[\w.-]+\.(wasm|js)$/.test(path)) return route.fulfill({ path: 'python/pyautark/static/' + path });
            return route.fulfill({ status: 204 });
        });
        if (mode === 'html') {
            const standalone = structuredClone(cases[name]);
            for (const source of standalone.data) {
                for (const key of ['pbfFileUrl', 'geojsonFileUrl']) {
                    if (source[key]) source[key] = new URL(source[key], 'http://127.0.0.1:8765').href;
                }
            }
            const taxi = id === 'P11' || id === 'P12';
            const html = taxi ? execFileSync(process.env.PYTHON || 'python3', ['-c',
                'import sys; sys.path.insert(0, "python"); from examples.taxi.export import taxi_html; print(taxi_html(sys.argv[1] == "P11"))', id],
            { maxBuffer: 12 * 1024 * 1024 }) : execFileSync(process.env.PYTHON || 'python3', ['-c',
                'import json, sys; sys.path.insert(0, "python"); import pyautark as ak; print(ak.to_embedded_html(json.load(sys.stdin)))'],
            { input: JSON.stringify(standalone), maxBuffer: 8 * 1024 * 1024 });
            await page.route('https://cdn.jsdelivr.net/**/duckdb-*', route => {
                const file = new URL(route.request().url()).pathname.split('/').pop();
                return route.fulfill({ path: 'python/pyautark/static/' + file, headers: { 'access-control-allow-origin': '*' } });
            });
            await page.route('**/standalone.html', route => route.fulfill({ body: html, contentType: 'text/html' }));
            await page.goto('http://127.0.0.1:8765/standalone.html');
            if (taxi) {
                await waitForRoute(page, id === 'P11' ? '0-161' : '237-230');
                await page.evaluate(() => { window.grammar = document.querySelector('#chart > div').__autarkGrammar; });
                const result = await measure(page, id, mode);
                // Pick Midtown Center on the updated map and check the drop-off menu follows it.
                const canvas = page.locator('#map canvas').first();
                const [x, y] = await page.evaluate(() =>
                    document.querySelector('#map > div').__autarkGrammar.maps[0].lonLatToScreen(-73.977432, 40.758226));
                await canvas.dblclick({ position: { x, y }, timeout: 5000 });
                await waitForRoute(page, id === 'P11' ? '0-161' : '87-161');
                assert.equal(await page.locator('#destination').inputValue(), '161');
                assert.deepEqual(errors, []);
                return result;
            }
            await page.waitForFunction(() => document.querySelector('pre') ||
                document.querySelector('body > div > div')?.__autarkGrammar);
        } else await page.goto('http://127.0.0.1:8765/harness.html');
        await page.evaluate(async ({ id, mode, spec, fine, variant, vectorCases }) => {
            // Keep rendering normally but control the timestamps seen by all three camera players.
            if (id === 'I03') {
                window.routeTime = 0;
                const frame = window.requestAnimationFrame.bind(window);
                window.requestAnimationFrame = callback => frame(() => callback(window.routeTime));
            }
            window.variant = [...vectorCases, 'D06', 'B03', 'P07'].includes(id) ? variant : fine ? 'fine' : 'standard';
            if (mode === 'html') {
                const error = document.querySelector('pre');
                if (error) throw Error(error.textContent);
                window.grammar = document.querySelector('body > div > div').__autarkGrammar;
            } else if (mode === 'python') {
                const info = await window.runWidget(spec, 0, { pick: id === 'I02' ? ['table_osm_buildings'] : [] });
                if (info.error) throw Error(info.error);
                window.grammar = document.querySelector('#w0 > div').__autarkGrammar;
            } else {
                const api = await import('/bench.js');
                document.body.insertAdjacentHTML('beforeend', `
                  <div style="position:relative;width:1000px;height:${['P01', 'P02', 'P03', 'P04', 'P05', 'P06', 'P07', 'P08', 'P09'].includes(id) ? 400 : 760}px"><canvas id="map0" style="width:100%;height:100%"></canvas></div>
                  <span id="join-description" hidden></span><div id="plotScatter"></div><div id="plotHistogram"></div>
                  <div id="params"></div><div id="plotBody" style="width:800px"></div><button id="hide-selected"></button>
                  <button id="restore-all"></button><button id="replay"></button><span id="map-status"></span><span id="map-title"></span>
                `);
                // The Python box plot uses the full responsive widget width.
                if (id === 'P08') document.querySelector('#plotBody').style.width = '1000px';
                const taxiHosts = id === 'P11' ? ['taxi-timeline', 'taxi-distribution']
                    : id === 'P12' ? ['taxi-weekday', 'taxi-weekend', 'taxi-hourly'] : null;
                if (taxiHosts) {
                    const canvas = document.querySelector('#map0');
                    canvas.parentElement.hidden = true;
                    if (mode === 'js') canvas.id = 'taxi-map';
                    document.body.insertAdjacentHTML('beforeend', taxiHosts.map(host => `<div id="${host}"></div>`).join('') +
                        `<div hidden><select id="taxi-pickup"></select><select id="taxi-destination"></select>
                        <select id="taxi-role"></select><span id="taxi-map-status"></span><span id="taxi-route-status"></span>
                        <span id="taxi-sample-status"></span><span id="taxi-point-status"></span><span id="taxi-hours-status"></span></div>`);
                }
                if (id === 'P10') {
                    document.querySelector('#map0').parentElement.hidden = true;
                    document.querySelector('#params').innerHTML =
                        '<div id="noiseTimeline"></div><div id="noiseLocations"></div><span data-example-status></span>';
                }
                if (mode === 'grammar') {
                    const maps = ['map0'];
                    if (Array.isArray(spec.map)) for (let i = 1; i < spec.map.length; i++) {
                        const canvas = document.createElement('canvas');
                        canvas.id = 'map' + i;
                        document.body.append(canvas);
                        maps.push(canvas.id);
                    }
                    window.grammar = new api.AutkGrammar({ map: maps.length > 1 ? maps : maps[0], plot: taxiHosts ?? (id === 'P10' ? ['noiseTimeline', 'noiseLocations'] : id === 'P09' ? ['plotScatter', 'plotHistogram'] : ['plotBody']), controls: 'params' });
                    await window.grammar.run(spec);
                } else {
                    if (id === 'B03') document.querySelector('#params').innerHTML = `
                        <input type="range" id="raster-opacity" min="0" max="1" step="0.01">
                        <output id="raster-opacity-value"></output><span id="map-help"></span>`;
                    if (id === 'S03') document.querySelector('#params').innerHTML = `
                        <select id="variant" disabled><option>google</option><option>apple</option>
                        <option>osm</option><option>light</option><option>dark</option></select>`;
                    if (id === 'S04') document.querySelector('#params').innerHTML = `
                        <input type="range" id="opacity" min="0" max="1" step="0.01" value="0.75" disabled>
                        <output id="opacity-value"></output>
                        <input type="range" id="district-opacity" min="0" max="1" step="0.01" value="0.30" disabled>
                        <output id="district-opacity-value"></output><input type="checkbox" id="show-borders" checked disabled>`;
                    if (id === 'T02' || id === 'B01') document.querySelector('#params').innerHTML = `
                        <div class="map-stage"><select id="source-select"><option>esriWorldImagery</option></select>
                        <button id="view-overview"></button><button id="view-tilted"></button>
                        <input id="show-tiles" type="checkbox" checked></div>`;
                    if (id === 'A09') document.querySelector('#params').innerHTML =
                        '<output id="fare-summary"></output><div style="display:grid;grid-template-columns:1fr 1fr;gap:12px;padding:0 10px">' +
                        '<div data-trip-chart="hour" id="hourly-plot"></div><div data-trip-chart="bin" id="duration-plot"></div></div>';
                    if (id === 'I01') document.querySelector('#params').innerHTML =
                        '<button id="clear-selection"></button><span id="agg-count"></span><span id="agg-height-share"></span>' +
                        '<span id="agg-tallest"></span><span id="agg-average"></span>';
                    if (id === 'A02') document.querySelector('#params').innerHTML =
                        '<select id="select"><option>' + variant + '</option></select>';
                    window.raw = mode === 'raw';
                    const gallery = await api.load[id]();
                    if (id === 'D03') {
                        for (const city of ['paris', 'new_york', 'chicago', 'paris']) {
                            window.variant = city;
                            if (window.map) window.map.destroy();
                            await gallery.main();
                        }
                    } else await gallery.main();
                }
            }
            if (window.grammar) {
                window.db = window.grammar.grammarEngine.context;
                window.map = window.grammar.maps[0];
            }
        }, { id, mode, spec: cases[name], fine: name.endsWith('120'), variant: name.slice(4), vectorCases });
        const data = await measure(page, id, mode);
        if (id === 'P02' || id === 'P08') data.images = await linkedImages(page);
        if (process.env.PARITY_SCREENSHOTS) {
            mkdirSync(process.env.PARITY_SCREENSHOTS, { recursive: true });
            await page.screenshot({ path: resolve(process.env.PARITY_SCREENSHOTS, name + '-' + mode + '.png') });
        }
        assert.deepEqual(errors, []);
        return data;
    } finally { clearTimeout(timeout); await page.close(); }
}

// Compare the actual map and chart after the brush or click. Ignore surrounding page layout.
async function linkedImages(page) {
    await page.mouse.move(990, 360);
    await page.evaluate(async () => {
        await document.fonts.ready;
        window.map.requestRender();
        await new Promise(done => requestAnimationFrame(() => requestAnimationFrame(done)));
    });
    const result = {};
    for (const [part, selector] of [['map', 'canvas'], ['plot', 'svg:has(.autkMark)']]) {
        const png = await page.locator(selector).first().screenshot({ timeout: 5000 });
        result[part] = await page.evaluate(async ({ encoded, part }) => {
            const image = new Image();
            image.src = 'data:image/png;base64,' + encoded;
            await image.decode();
            // Keep the map interior free of controls and credits. Include chart labels and axes.
            const pad = part === 'map' ? 60 : 0;
            const w = image.width - 2 * pad, h = image.height - 2 * pad;
            const ctx = new OffscreenCanvas(w, h).getContext('2d');
            ctx.drawImage(image, -pad, -pad);
            // Transfer packed bytes instead of serializing a million integers through Playwright.
            const rgba = ctx.getImageData(0, 0, w, h).data;
            let bytes = '';
            for (let i = 0; i < rgba.length; i += 4) bytes += String.fromCharCode(rgba[i], rgba[i + 1], rgba[i + 2]);
            return { w, h, rgb: btoa(bytes) };
        }, { encoded: png.toString('base64'), part });
        result[part].rgb = Buffer.from(result[part].rgb, 'base64');
    }
    return result;
}

async function waitForRoute(page, route) {
    await page.waitForFunction(key => document.body.dataset.route === key || document.querySelector('#error').textContent,
        route, { timeout: 30000 });
    assert.equal(await page.locator('#error').textContent(), '');
}

async function notebookUpdate(page, id) {
    const selection = await page.evaluate(() => window.writes.at(-1).selections);
    assert(selection.hours.length > 0);
    const updates = JSON.parse(execFileSync(process.env.PYTHON || 'python3', ['tests/parity/taxi.py', id],
        { input: JSON.stringify(selection) }));
    const draw = async (spec, index, traits = {}) => {
        const result = await page.evaluate(args => window.runWidget(...args), [spec, index, traits]);
        assert.equal(result.error, null);
    };
    if (updates.brushed) await draw(updates.brushed, 1);
    await draw(updates.changed, 2);
    await draw(updates.map, 3, { ...updates.traits, height: '400px' });
    const picked = await page.evaluate(() => {
        const grammar = document.querySelector('#w3 > div').__autarkGrammar;
        const { map, layerId } = grammar.mapLayer('choices');
        return [...map.layerManager.searchByLayerId(layerId).highlightedIds];
    });
    assert.equal(picked.length, id === 'P11' ? 3 : 2);
    assert.deepEqual(picked.sort(), updates.traits.picked.choices.sort());
    // Correct IDs can still refer to slivers if an earlier polygon source clipped the zones.
    const canvas = page.locator('#w3 canvas').first();
    if (process.env.PARITY_SCREENSHOTS) mkdirSync(process.env.PARITY_SCREENSHOTS, { recursive: true });
    const path = process.env.PARITY_SCREENSHOTS && resolve(process.env.PARITY_SCREENSHOTS, id + '-map.png');
    const png = await canvas.screenshot({ path });
    const pixels = await page.evaluate(async encoded => {
        const image = new Image();
        image.src = 'data:image/png;base64,' + encoded;
        await image.decode();
        const ctx = new OffscreenCanvas(image.width, image.height).getContext('2d');
        ctx.drawImage(image, 0, 0);
        const rgba = ctx.getImageData(0, 0, image.width, image.height).data;
        let gold = 0;
        for (let i = 0; i < rgba.length; i += 4) {
            if (rgba[i] > 220 && rgba[i + 1] > 150 && rgba[i + 1] < 190 && rgba[i + 2] < 90) gold++;
        }
        return gold;
    }, png.toString('base64'));
    assert(pixels > 100, 'Active taxi zones should be visibly filled');
    const zones = updates.map.data.find(source => source.outputTableName === 'choices').geojsonObject.features;
    const index = zones.findIndex(zone => zone.properties.id === 161);
    const [x, y] = await page.evaluate(center =>
        document.querySelector('#w3 > div').__autarkGrammar.maps[0].lonLatToScreen(...center),
    zones[index].properties.center);
    await canvas.dblclick({ position: { x, y }, timeout: 5000 });
    await page.waitForFunction(i => window.writes.some(write => write.widget === 3 && write.picked?.choices.includes(i)),
        index, { timeout: 5000 });
}

async function measureLinkedChart(page, id) {
    const snapshot = await page.evaluate(async id => {
        const plot = window.plot ?? window.grammar._plotRegistry.values().next().value;
        const key = id === 'P07' ? window.variant : 'neighborhoods';
        const layer = window.map.layerManager.searchByLayerId(key);
        const rows = plot._plot._data;
        const sorted = ids => [...ids].sort((a, b) => a - b);
        window.chartState = () => ({ selected: sorted(layer.highlightedIds), hover: sorted(layer.hoveredIds),
            plot: sorted(plot.selection), plotHover: sorted(plot._plot._hoverFeatureIds) });
        const digest = async data => Array.from(new Uint8Array(await crypto.subtle.digest('SHA-256',
            new TextEncoder().encode(JSON.stringify(data))))).join('-');
        const marks = [...document.querySelectorAll('.autkMark')];
        const table = id === 'P05' ? [...document.querySelectorAll('tr')].map(row => row.innerText) : [];
        const fields = {
            P01: ['ntaname', 'shape_area'], P03: ['label', 'order', 'value', 'count'],
            P04: ['x', 'y', 'xOrder', 'yOrder', 'value', 'count'],
            P05: ['ntaname', 'shape_area', 'shape_leng'], P06: ['shape_area', 'shape_leng', 'cdta2020'],
            P07: ['bucket', 'value', 'count'],
        }[id];
        const values = rows.map(row => [...fields.map(field => row[field]), sorted(row.autkIds)]);
        if (values.some(row => row.some(value => value === undefined))) throw Error('Missing chart field in ' + id);
        const widths = layer.layerRenderInfo.polylinesWidthByComponent;
        if (key === 'roads' && !widths?.length) throw Error('Missing road widths');
        const thematic = id === 'P07' ? await digest(Array.from(layer.thematic)) : undefined;
        return { rows: rows.length, values: await digest(values), marks: marks.length,
            table: await digest(table), widths: widths && await digest(Array.from(widths)), thematic };
    }, id);
    assert.equal(snapshot.rows, { P01: 38, P03: 10, P04: 24, P05: 38, P06: 38, P07: 32 }[id]);
    assert.equal(snapshot.marks, snapshot.rows);
    const current = () => page.evaluate(() => window.chartState());
    if (['P01', 'P04', 'P05'].includes(id)) {
        const mark = page.locator('.autkMark').first();
        await mark.hover({ timeout: 4000 });
        snapshot.hover = (await current()).hover;
        await mark.click({ timeout: 4000 });
    } else {
        const overlay = page.locator('rect.overlay').first();
        await overlay.scrollIntoViewIfNeeded({ timeout: 4000 });
        const box = await overlay.boundingBox();
        const vertical = id === 'P06';
        const x = box.x + (vertical ? box.width / 2 : 1);
        const y = box.y + (vertical ? 1 : box.height / 2);
        await page.mouse.move(x, y);
        await page.mouse.down();
        await page.mouse.move(vertical ? x : box.x + box.width * 0.4,
            vertical ? box.y + box.height * 0.6 : y, { steps: 8 });
        await page.mouse.up();
    }
    const { selected, plot } = await current();
    assert(selected.length > 0, id + ' must select map features');
    assert.deepEqual(plot, selected);
    if (snapshot.hover) assert.deepEqual(snapshot.hover, selected);
    // The map names features by position. Send a pointer hover, a pick and a clear back to the plot.
    const reverse = await page.evaluate(id => {
        const layerId = id === 'P07' ? window.variant : 'neighborhoods';
        const emit = (event, selection) => window.map.events.emit(event, { layerId, selection, source: 'pointer' });
        emit('hover', [2]);
        const hovered = window.chartState().plotHover;
        emit('hover', []);
        emit('click', [2]);
        const picked = window.chartState().plot;
        emit('click', []);
        return [hovered, picked, window.chartState().plot, window.chartState().plotHover];
    }, id);
    assert.deepEqual(reverse, [[2], [2], [], []]);
    return { ...snapshot, selected };
}

async function measure(page, id, mode) {
    if (id === 'I01') return page.evaluate(() => {
        const map = window.map;
        const layerId = 'table_osm_buildings';
        const layer = map.layerManager.searchByLayerId(layerId);
        if (!layer.layerRenderInfo.isHover) throw Error('Building hover is off');
        const tips = Array.from({ length: new Set(layer.components.map(c => c.featureIndex)).size },
            (_, i) => map.tooltip.provider(i));
        const tagged = tips.findIndex(s => s.includes('From OpenStreetMap'));
        const fallback = tips.findIndex(s => s.includes('Display height'));
        if (tagged < 0 || fallback < 0) throw Error('Need both tagged and default heights');
        const clear = document.querySelector(window.grammar ? 'output + button' : '#clear-selection');
        function state() {
            const result = window.grammar?.getBuildingAnalysis();
            const values = result ? [
                String(result.count),
                result.count ? result.measured + ' of ' + result.count + ' (' + Math.round(100 * result.measured / result.count) + '%)' : '—',
                ...[result.tallest, result.average].map(n => n == null ? '—' : n.toFixed(0) + ' m'),
            ] : ['count', 'height-share', 'tallest', 'average'].map(k => document.getElementById('agg-' + k).textContent);
            return [layer.highlightedIds.slice(), clear.disabled, ...values];
        }
        const states = [state()];
        for (const selection of [[tagged], [tagged, fallback], [fallback]]) {
            map.setSelection(layerId, selection);
            map.events.emit('click', { layerId, selection });
            states.push(state());
        }
        clear.click();
        states.push(state());
        return { tips, states };
    });
    if (vectorCases.includes(id)) return page.evaluate(async id => {
        await new Promise(resolve => requestAnimationFrame(() => requestAnimationFrame(resolve)));
        const map = window.map ?? window.example.map;
        const digest = async values => Array.from(new Uint8Array(await crypto.subtle.digest('SHA-256', values))).join('-');
        const layers = [];
        for (const layer of map.layerManager.layers) {
            const info = layer.layerRenderInfo;
            const features = new Set(layer.components.map(c => c.featureIndex)).size;
            if (!features || !(layer.position ?? layer.pointInstances).length) throw Error('Empty vector layer');
            const row = { features, parts: layer.components.length, hidden: !!info.isSkip };
            if (id.startsWith('D')) {
                row.width = info.polylinesWidth;
                row.size = info.pointSize;
                row.opacity = info.opacity;
                // setView can establish the origin before loadCollection in D02.
                // Recover the projected extent from its actual vertex buffer.
                row.bounds = map.layerManager.bounds;
                if (id === 'D02') {
                    const [x, y] = map.layerManager.origin;
                    const p = layer.position;
                    const b = [Infinity, Infinity, -Infinity, -Infinity];
                    for (let i = 0; i < p.length; i += 2) {
                        b[0] = Math.min(b[0], x + p[i]);
                        b[1] = Math.min(b[1], y + p[i + 1]);
                        b[2] = Math.max(b[2], x + p[i]);
                        b[3] = Math.max(b[3], y + p[i + 1]);
                    }
                    row.bounds = b;
                }
            }
            if (id === 'A03' && layer.pointInstances) row.size = info.pointSize;
            if (info.isColorMap || (id === 'D04' && layer.pointInstances)) {
                const data = layer.thematic;
                if (!data.length || !data.some(v => Number.isFinite(v) && v !== 0)) throw Error('Empty thematic data');
                if (id === 'A03') {
                    // The JS map loads before the join. Match by stable IDs, not the database's new draw order.
                    const collection = await window.db.getLayer(layer.layerInfo.id);
                    const counts = new Map(collection.features.map(f => [f.id, f.properties.sjoin.count.noise]));
                    if (counts.size !== features) throw Error('Missing or duplicate join IDs');
                    let start = 0;
                    let empty = 0;
                    for (const { featureId, nPoints } of layer.components) {
                        const count = counts.get(featureId);
                        // Buildings without rendered geometry still have a joined database row.
                        if (nPoints === start) empty++;
                        if (!Number.isFinite(count) || nPoints < start ||
                            !data.subarray(start, nPoints).every(v => v === count) ||
                            !layer.thematicValidity.subarray(start, nPoints).every(v => v === 1))
                            throw Error('Invalid join for ' + featureId + ': ' + data[start] + ' vs ' + count);
                        start = nPoints;
                    }
                    if (start !== data.length) throw Error('Incomplete join coverage');
                    row.empty = empty;
                    row.values = await digest(new TextEncoder().encode(JSON.stringify([...counts].sort())));
                } else {
                    row.values = await digest(data);
                    row.valid = await digest(layer.thematicValidity);
                }
                const { config, computedDomain } = info.colormap;
                if (id === 'S01' || id === 'D04') {
                    // The adapter expands named categorical schemes into an explicit palette.
                    const { ColorMap } = await import('/bench.js');
                    const scale = config.interpolator ?? config;
                    const size = ColorMap.getCategoricalSchemeSize(scale);
                    row.palette = size ? ColorMap.getColorArray(scale, size).map(ColorMap.rgbToHex) : scale;
                    row.domain = computedDomain;
                }
            }
            layers.push(row);
        }
        const { eye, lookAt } = map.camera.saveState();
        return { layers, distance: eye[2] - lookAt[2], center: id === 'D02' ? map.lonLatToScreen(-87.665, 41.855).slice(0, 2).map(Math.round) : null };
    }, id);
    if (linkedCharts.includes(id)) return measureLinkedChart(page, id);
    if (id === 'A07' || id === 'A08') {
        const results = [];
        for (const picked of [0, 1, null]) {
            await page.evaluate(picked => {
                window.metrics = undefined;
                window.done = false;
                window.map ??= window.example.map;
                const layerId = 'table_osm_buildings';
                const selection = picked == null ? [] : [picked];
                window.map.setSelection(layerId, selection);
                window.map.events.emit('click', { layerId, selection });
            }, picked);
            if (picked != null) await page.waitForFunction(() =>
                window.metrics || window.done || window.grammar?.getBuildingAnalysis(), undefined, { timeout: 45000 });
            const state = await page.evaluate(async ({ id, picked }) => {
                const result = window.grammar?.getBuildingAnalysis();
                if (result?.type === 'error') throw Error(result.message);
                const mesh = !!window.map.layerManager.searchByLayerId('selected_building_windows');
                if (picked == null) return { mesh, cleared: !result && (!window.example?.buildingsWithVisibility ||
                    window.example.buildingsWithVisibility.features.every(f => !f.properties.compute.visibilityValue)) };
                const layer = window.map.layerManager.searchByLayerId(mesh ? 'selected_building_windows' : 'table_osm_buildings');
                const data = layer.thematic;
                if (!data?.length) throw Error('Missing rendered scores');
                const hash = await crypto.subtle.digest('SHA-256', data);
                const thematic = Array.from(new Uint8Array(hash)).join('-');
                if (id === 'A08') return { mesh, thematic, scores: result?.scores ??
                    window.example.buildingsWithVisibility.features.map(f => f.properties.compute.visibilityValue) };
                const windows = result ? Object.entries(result.windows) : [...window.metrics];
                return { mesh, thematic, windows: windows.map(([key, w]) => [key, w.parks ?? w.parksVisibility,
                    w.water ?? w.waterVisibility, w.sky ?? w.skyVisibility, w.score ?? w.viewScore]) };
            }, { id, picked });
            results.push(state);
        }
        return results;
    }
    if (id === 'A09') {
        const states = [];
        const charts = () => page.evaluate(() => {
            const summary = document.querySelector('#fare-summary') ?? document.querySelector('section output');
            const bars = [...document.querySelectorAll('[data-trip-chart]')].map(chart => ({
                totals: [...chart.querySelectorAll('rect.autkMark')].map(mark => mark.__data__.trips),
                shares: [...chart.querySelectorAll('[data-autk-units]')].map(mark => mark.dataset.autkUnits),
            }));
            const size = id => window.map.layerManager.searchByLayerId(id)?.components.length ?? 0;
            return { bars, fare: summary.textContent.replace(/^[0-9,]+ trips? · /, ''),
                points: [size('flow-origins') || size('pickup-points'), size('flow-destinations') || size('dropoff-points')] };
        });
        async function brush() {
            const overlay = page.locator('[data-trip-chart="hour"] rect.overlay').first();
            await overlay.scrollIntoViewIfNeeded();
            const box = await overlay.boundingBox();
            const y = box.y + box.height / 2;
            await page.mouse.move(box.x + 1, y);
            await page.mouse.down();
            await page.mouse.move(box.x + box.width / 2 - 1, y, { steps: 8 });
            await page.mouse.up();
            return charts();
        }
        for (const action of ['initial', 'move', 'regions', 'clear']) {
            await page.evaluate(action => {
                const map = window.map;
                const [region, , flow] = map.namedSelections;
                if (action === 'initial') return;
                window.matches = undefined;
                if (action === 'move') {
                    // The editor translates both the place and every arrow attached to its original ring.
                    const ring = region.places[0].ring;
                    for (const selection of [...map.namedSelections].reverse()) selection.moveRegion(ring, [0.01, 0]);
                } else if (action === 'regions') map.removeNamedSelection(flow);
                else for (const selection of [...map.namedSelections]) map.removeNamedSelection(selection);
            }, action);
            if (mode === 'js') await page.waitForFunction(() => window.matches !== undefined);
            states.push(await page.evaluate(async mode => {
                const { map, db, grammar } = window;
                const rows = await db.rawQuery({ query: 'SELECT pickup_lon, pickup_lat, dropoff_lon, dropoff_lat, hour, duration_sec, fare_usd FROM trips',
                    output: { type: 'RETURN_OBJECT' } });
                const selected = mode === 'js' ? window.matches : grammar.getFlowRows()?.map(i => rows[i]);
                const trips = (selected ?? []).map(r => JSON.stringify(
                    [r.pickup_lon, r.pickup_lat, r.dropoff_lon, r.dropoff_lat, r.hour, r.duration_sec, r.fare_usd].map(Number))).sort();
                const hash = await crypto.subtle.digest('SHA-256', new TextEncoder().encode(trips.join('\\n')));
                const layers = mode === 'js' ? ['pickup-points', 'dropoff-points'] : ['flow-origins', 'flow-destinations'];
                return { count: selected?.length ?? null, hash: Array.from(new Uint8Array(hash)).join('-'),
                    layers: layers.map(id => !!map.layerManager.searchByLayerId(id)) };
            }, mode));
            const state = states.at(-1);
            state.charts = await charts();
            if (action === 'initial' || action === 'clear') state.brushed = await brush();
        }
        return states;
    }
    if (tileCases.includes(id)) {
        await page.waitForFunction(id => {
            const imagery = window.map.getTileStats('imagery');
            const terrain = window.map.getTerrainTileStats();
            return (id === 'T01' || (imagery?.visible && imagery.readyTiles && imagery.idle && !imagery.missingTiles))
                && (['B01', 'B02'].includes(id) || (terrain?.idle && terrain.complete));
        }, id);
        return page.evaluate(async () => {
            const { map, db } = window;
            const { eye, lookAt } = map.camera.saveState();
            const vectors = {};
            const hidden = [];
            for (const { name } of db?.getLayersMetadata() ?? []) {
                const layer = map.layerManager.searchByLayerId(name);
                if (!layer) throw Error('Missing layer ' + name);
                if (layer.layerRenderInfo.isSkip) hidden.push(name);
                vectors[name] = (await db.getLayer(name)).features.length;
            }
            return { vectors, hidden, center: map.lonLatToScreen(-43.1, -22.9).slice(0, 2).map(Math.round),
                distance: Math.round(eye[2] - lookAt[2]), zoom: map.getTileStats('imagery')?.zoom,
                terrain: !!map.getTerrainTileStats() };
        });
    }
    if (id === 'S03' || id === 'S04') {
        const controls = page.locator(mode === 'js' || mode === 'grammar' ? '#params' : '[id$="-controls"]');
        const before = await page.evaluate(() => {
            const map = window.map;
            map.setSelection('table_osm_buildings', [0]);
            return [...map.camera.getEye()];
        });
        const states = [];
        if (id === 'S03') {
            const select = controls.locator('select');
            const state = () => page.evaluate(() => [window.map.style.currentStyle, window.map.style.getColor('water')]);
            states.push(await state());
            for (const value of ['apple', 'osm', 'light', 'dark', 'google']) {
                await select.selectOption(value);
                states.push(await state());
            }
        } else {
            const state = () => page.evaluate(() => {
                const info = name => window.map.layerManager.searchByLayerId(name).layerRenderInfo;
                const districts = info('salzburg-districts');
                return [info('table_osm_buildings').opacity, districts.opacity, districts.showBorders];
            });
            const sliders = controls.locator('input[type=range]');
            const borders = controls.locator('input[type=checkbox]');
            states.push(await state());
            await sliders.nth(0).press('Home');
            states.push(await state());
            await sliders.nth(1).press('End');
            await borders.uncheck();
            states.push(await state());
            await sliders.nth(0).press('ArrowRight');
            await borders.check();
            states.push(await state());
            assert.deepEqual(await controls.locator('output').evaluateAll(nodes => nodes.map(n => n.value)), ['1%', '100%']);
        }
        const after = await page.evaluate(() => {
            const map = window.grammar?.maps[0] ?? window.map;
            const buildings = map.layerManager.searchByLayerId('table_osm_buildings');
            return { same: map === window.map, eye: [...map.camera.getEye()], picked: [...buildings.highlightedIds] };
        });
        assert.deepEqual(after, { same: true, eye: before, picked: [0] });
        return { states };
    }
    if (id === 'T04') {
        // Sample the interior, excluding the menu, legend and credits.
        await page.evaluate(() => new Promise(resolve => {
            window.map.requestRender();
            requestAnimationFrame(() => requestAnimationFrame(() => resolve()));
        }));
        const png = await page.screenshot({ clip: { x: 100, y: 100, width: 800, height: 550 } });
        await page.evaluate(async encoded => {
            const image = new Image();
            image.src = 'data:image/png;base64,' + encoded;
            await image.decode();
            const canvas = document.createElement('canvas');
            canvas.width = 80;
            canvas.height = 55;
            const ctx = canvas.getContext('2d');
            ctx.drawImage(image, 0, 0, 80, 55);
            window.sample = Array.from(ctx.getImageData(0, 0, 80, 55).data).filter((_, i) => i % 4 !== 3);
        }, png.toString('base64'));
    }
    if (id === 'B03') {
        const state = () => page.evaluate(async () => {
            const layer = window.map.layerManager.searchByLayerId('land_cover') ??
                window.map.layerManager.searchByLayerId('population');
            const hash = async values => Array.from(new Uint8Array(await crypto.subtle.digest('SHA-256', values)))
                .map(v => v.toString(16).padStart(2, '0')).join('');
            return { categorical: layer.isCategoricalRaster, opacity: layer.layerRenderInfo.opacity,
                cells: layer.rasterValues.length, values: await hash(layer.rasterValues), colors: await hash(layer.rasterData) };
        });
        const result = await state();
        assert(result.cells > 0 && result.opacity === 0.78);
        const slider = page.locator((mode === 'python' ? '[id$="-controls"]' : '#params') + ' input[type=range]');
        await slider.press('Home');
        assert.equal((await state()).opacity, 0);
        await slider.press('End');
        assert.equal((await state()).opacity, 1);
        return result;
    }
    if (id === 'P10') {
        const data = await page.evaluate(async () => {
            const ids = node => [...node.__data__.autkIds].sort((a, b) => a - b);
            const hash = async value => {
                const bytes = new TextEncoder().encode(JSON.stringify(value));
                return Array.from(new Uint8Array(await crypto.subtle.digest('SHA-256', bytes)))
                    .map(v => v.toString(16).padStart(2, '0')).join('');
            };
            const bins = [...document.querySelectorAll('path.autkMark')].map(ids);
            const dots = [...document.querySelectorAll('[data-series] circle.autkMark')].map(node =>
                [node.closest('[data-series]').dataset.series, node.__data__.bucket, node.__data__.value, ids(node)]);
            if (dots.some(([, time, rate]) => !time || !Number.isFinite(rate))) throw new Error('Missing hourly data');
            const annotations = [...document.querySelectorAll('text[data-annotation-id]')].map(node => node.textContent).sort();
            return { bins: bins.length, reports: bins.flat().length, dots: dots.length,
                locations: await hash(bins), timeline: await hash(dots), annotations };
        });
        assert(data.bins > 0 && data.reports > 0 && data.dots === 48, JSON.stringify(data));
        assert.deepEqual(data.annotations, ['Mean hourly rate', 'Overnight', 'Weekend peak']);
        const box = await page.locator('rect.overlay').first().boundingBox({ timeout: 5000 });
        await page.mouse.move(box.x + 1, box.y + 10);
        await page.mouse.down();
        await page.mouse.move(box.x + box.width / 4, box.y + 10, { steps: 5 });
        await page.mouse.up();
        const read = () => page.evaluate(() => {
            const timeline = window.timeline ?? window.grammar._plotRegistry.get('hours');
            const locations = window.locations ?? window.grammar._plotRegistry.get('locations');
            return [timeline, locations].map(plot => [...plot.selection].sort((a, b) => a - b));
        });
        const [hours, locations] = await read();
        assert(hours.length > 0 && hours.length < data.reports);
        assert.deepEqual(hours, locations);
        await page.locator('path.autkMark').first().click({ timeout: 5000 });
        const [clicked, selected] = await read();
        assert(clicked.length > 0);
        assert.deepEqual(clicked, selected);
        assert.notDeepEqual(clicked, hours);
        return { ...data, hours, clicked };
    }
    if (id === 'P09') {
        const state = () => page.evaluate(() => {
            const scatter = window.scatter ?? window.grammar._plotRegistry.get('areas');
            const histogram = window.histogram ?? window.grammar._plotRegistry.get('bins');
            const layer = window.map.layerManager.searchByLayerId('neighborhoods');
            const ids = values => Array.from(values).sort((a, b) => a - b);
            return { map: ids(layer.highlightedIds), scatter: ids(scatter.selection), histogram: ids(histogram.selection),
                mapHover: ids(layer.hoveredIds), scatterHover: ids(scatter._plot._hoverFeatureIds),
                histogramHover: ids(histogram._plot._hoverFeatureIds) };
        });
        const box = await page.locator('svg rect.overlay').first().boundingBox({ timeout: 5000 });
        await page.mouse.move(box.x + 1, box.y + 1);
        await page.mouse.down();
        await page.mouse.move(box.x + box.width * 0.4, box.y + box.height - 1, { steps: 10 });
        await page.mouse.up();
        const brush = await state();
        assert(brush.map.length > 0 && brush.map.length < 38);
        assert.deepEqual(brush.histogram, brush.map);
        const dot = await page.locator('circle.autkMark').first().boundingBox();
        await page.mouse.move(dot.x + dot.width / 2, dot.y + dot.height / 2);
        const point = await state();
        assert.equal(point.mapHover.length, 1);
        assert.deepEqual(point.histogramHover, point.mapHover);
        assert.deepEqual(point.map, brush.map);
        const bar = page.locator('rect.autkMark').filter({ visible: true }).first();
        await bar.hover({ timeout: 5000 });
        const bin = await state();
        assert(bin.mapHover.length > 0);
        assert.deepEqual(bin.scatterHover, bin.mapHover);
        assert.deepEqual(bin.map, brush.map);
        await bar.click();
        await page.mouse.move(999, 955);
        const click = await state();
        assert.deepEqual(click.scatter, click.map);
        // A click toggles a bin against the current brush, whereas hover names only that bin.
        assert.deepEqual(click.map, click.histogram);
        assert.notDeepEqual(click.map, brush.map);
        assert.deepEqual([...click.scatterHover, ...click.histogramHover, ...click.mapHover], []);
        return { brush: brush.map, point: point.mapHover, bin: bin.mapHover, clicked: click.map };
    }
    if (id === 'P11') {
        const data = await page.evaluate(() => ({
            points: [...document.querySelectorAll('[data-series] circle.autkMark')].map(node =>
                [node.closest('[data-series]').dataset.series, node.__data__.bucket, node.__data__.value]),
            shares: [...document.querySelectorAll('rect.autkMark')].map(({ __data__: d }) => [d.airport, d.bin, d.share]),
            labels: [...document.querySelectorAll('text[data-annotation-id]')].map(node => node.textContent),
        }));
        assert.equal(data.points.length, 45);
        assert(data.points.every(([group, hour, value]) => group && hour && Number.isFinite(value)));
        assert.equal(data.shares.length, 16);
        for (const airport of ['JFK', 'LaGuardia']) {
            const total = data.shares.filter(([group]) => group === airport).reduce((sum, item) => sum + item[2], 0);
            assert(Math.abs(total - 1) < 1e-9);
        }
        assert.deepEqual(data.labels, ['Morning rush']);
        if (mode !== 'grammar') {
            // The notebook uses a Python observer. Replay its real widget payload in the kernel-side helper.
            const box = await page.locator('rect.overlay').first().boundingBox({ timeout: 5000 });
            await page.mouse.move(box.x + box.width * 0.24, box.y + 10);
            await page.mouse.down();
            await page.mouse.move(box.x + box.width * 0.45, box.y + 10, { steps: 8 });
            await page.mouse.up();
            const shares = selector => page.locator(selector).evaluateAll(nodes =>
                nodes.map(({ __data__: d }) => [d.airport, d.bin, d.share]));
            if (mode === 'js') {
                data.brushed = await shares('rect.autkMark');
                await page.locator('#taxi-destination').selectOption('162', { force: true });
                data.changed = await shares('rect.autkMark');
            } else if (mode === 'html') {
                await page.waitForFunction(() => !document.querySelector('#status').textContent.startsWith('All pickup hours'));
                // A zero-share bin is a valid zero-height rectangle.
                const last = page.locator('#bars rect.autkMark').nth(15);
                await last.waitFor({ state: 'attached' });
                data.brushed = await shares('#bars rect.autkMark');
                await page.mouse.click(box.x + 12, box.y + 10);
                await page.waitForFunction(() => document.querySelector('#status').textContent.startsWith('All pickup hours'));
                await last.waitFor({ state: 'attached' });
                assert.deepEqual(await shares('#bars rect.autkMark'), data.shares);
                await page.locator('#destination').selectOption('162');
                await waitForRoute(page, '0-162');
                data.changed = await shares('#bars rect.autkMark');
                assert.match(await page.locator('#status').textContent(), /^All pickup hours/);
            } else {
                await notebookUpdate(page, id);
                data.brushed = await shares('#w1 rect.autkMark');
                data.changed = await shares('#w2 rect.autkMark');
            }
            assert.equal(data.brushed.length, 16);
            assert.notDeepEqual(data.brushed, data.shares);
            assert.notDeepEqual(data.changed, data.shares);
        }
        return data;
    }
    if (id === 'P12') {
        const data = await page.evaluate(async () => {
            const points = [...document.querySelectorAll('circle.autkMark')].map(({ __data__: d }) =>
                [d.cohort, d.minutes, d.fare, d.hourLabel]);
            const bytes = new TextEncoder().encode(JSON.stringify(points));
            const digest = [...new Uint8Array(await crypto.subtle.digest('SHA-256', bytes))];
            const bins = [...document.querySelectorAll('rect.autkMark')].map(({ __data__: d }) =>
                [d.label, d.value, [...d.autkIds].sort((a, b) => a - b)]);
            return { digest, bins, counts: ['Weekday', 'Weekend'].map(label => points.filter(p => p[0] === label).length),
                labels: [...document.querySelectorAll('text[data-annotation-id]')].map(node => node.textContent).sort() };
        });
        assert.deepEqual(data.counts, [400, 400]);
        assert.deepEqual(data.labels, ['Centroid', 'Centroid', 'Fit', 'Fit']);
        assert.equal(data.bins.length, 22);
        assert(data.bins.every(([label, count, ids]) => /^\d{2}:00$/.test(label) && count === ids.length));
        assert.equal(data.bins.reduce((n, [, count]) => n + count, 0), 800);
        const index = data.bins.findIndex(([, , ids]) => ids.some(i => i < 400) && ids.some(i => i >= 400));
        assert(index >= 0);
        await page.locator('rect.autkMark').nth(index).click({ timeout: 5000 });
        const selected = await page.evaluate(() => {
            const plots = window.taxiPlots ?? ['weekday', 'weekend', 'hours'].map(name => window.grammar._plotRegistry.get(name));
            return plots.map((plot, i) => [...plot.selection].map(n => window.taxiPlots && i === 1 ? n + 400 : n)
                .filter(n => i === 2 || Math.floor(n / 400) === i).sort((a, b) => a - b));
        });
        assert.deepEqual(selected[2], data.bins[index][2]);
        assert.deepEqual([...selected[0], ...selected[1]], selected[2]);
        if (mode !== 'grammar') {
            if (mode === 'js') await page.locator('#taxi-pickup').selectOption('87', { force: true });
            else if (mode === 'html') {
                await page.locator('#pickup').selectOption('87');
                await waitForRoute(page, '87-230');
                assert.doesNotMatch(await page.locator('#status').textContent(), /selected/);
            } else await notebookUpdate(page, id);
            const points = page.locator(mode === 'python' ? '#w2 circle.autkMark' : 'circle.autkMark');
            data.changed = await points.evaluateAll(nodes => nodes.map(({ __data__: d }) =>
                [d.cohort, d.minutes, d.fare, d.hourLabel]));
            assert.equal(data.changed.length, 257);
        }
        return { ...data, selected };
    }
    if (id === 'P08') {
        const marks = page.locator('rect.autkMark');
        const boxes = await marks.evaluateAll(nodes => nodes.map(node => {
            const { category, count, q1, median, q3, whiskerLow, whiskerHigh, outliers, autkIds } = node.__data__;
            return { category, count, q1, median, q3, whiskerLow, whiskerHigh, outliers, autkIds };
        }));
        assert.equal(boxes.length, 13);
        assert(boxes.every(b => Number.isFinite(b.median) && b.autkIds.length === b.count));
        const index = boxes.findIndex(b => b.q3 > b.q1 && b.count > 1);
        assert(index >= 0);
        const selected = [...boxes[index].autkIds].sort();
        const box = marks.nth(index);
        await box.hover({ timeout: 5000 });
        const state = () => page.evaluate(() => {
            const layer = window.map.layerManager.searchByLayerId('neighborhoods');
            const plot = window.plot ?? window.grammar._plotRegistry.get('districts');
            return { hover: [...layer.hoveredIds].sort(), map: [...layer.highlightedIds].sort(), plot: [...plot.selection].sort() };
        });
        assert.deepEqual((await state()).hover, selected);
        await box.click({ timeout: 5000 });
        const clicked = await state();
        assert.deepEqual(clicked.map, selected);
        assert.deepEqual(clicked.plot, selected);
        return { boxes, selected };
    }
    if (id === 'P02') {
        const box = await page.locator('svg rect.overlay').first().boundingBox({ timeout: 5000 });
        assert(box);
        await page.mouse.move(box.x + 1, box.y + 1);
        await page.mouse.down();
        await page.mouse.move(box.x + box.width * 0.4, box.y + box.height - 1, { steps: 10 });
        await page.mouse.up();
        await page.waitForTimeout(300);
        const state = () => page.evaluate(() => {
            const layer = window.map.layerManager.searchByLayerId('neighborhoods');
            const plot = window.plot ?? window.grammar._plotRegistry.get('brush');
            return {
                ids: Array.from(layer.highlightedIds).sort(),
                writes: window.writes.length,
                mapHover: Array.from(layer.hoveredIds),
                plotHover: Array.from(plot._plot._hoverFeatureIds),
            };
        });
        const leave = async () => {
            await page.mouse.move(990, 730);
            await page.waitForTimeout(150);
        };
        await leave();
        const before = await state();
        assert.deepEqual(before.mapHover, []);
        assert.deepEqual(before.plotHover, []);
        const dot = await page.evaluate(() => {
            const marks = [...document.querySelectorAll('svg circle.autkMark')];
            const mark = marks.find(el => {
                const r = el.getBoundingClientRect();
                return r.top > 410 && r.bottom < 750;
            });
            const r = mark.getBoundingClientRect();
            return { x: r.x + r.width / 2, y: r.y + r.height / 2, dots: marks.length };
        });
        await page.mouse.move(dot.x, dot.y);
        const fromPlot = await state();
        assert.equal(fromPlot.mapHover.length, 1, mode + ' plot to map');
        assert.deepEqual(fromPlot, { ...before, mapHover: fromPlot.mapHover });
        await leave();
        assert.deepEqual(await state(), before);

        const canvas = await page.locator('canvas').first().boundingBox();
        let fromMap;
        for (const fraction of [0.5, 0.4, 0.6]) {
            await page.mouse.move(canvas.x + canvas.width * fraction, canvas.y + canvas.height / 2);
            await page.waitForTimeout(300);
            fromMap = await state();
            if (fromMap.plotHover.length) break;
        }
        assert.equal(fromMap.plotHover.length, 1, mode + ' map to plot');
        assert.deepEqual(fromMap, { ...before, mapHover: fromMap.plotHover, plotHover: fromMap.plotHover });
        await leave();
        assert.deepEqual(await state(), before);
        return { dots: dot.dots, ids: before.ids, fromPlot: fromPlot.mapHover, fromMap: fromMap.plotHover };
    }
    if (id === 'I03') {
        const replay = mode === 'js' ? page.locator('#replay')
            : mode === 'python' ? page.getByRole('button', { name: 'Replay' }) : null;
        const sample = time => page.evaluate(async ms => {
            window.routeTime = ms;
            await new Promise(resolve => requestAnimationFrame(() => requestAnimationFrame(resolve)));
            const camera = window.map.camera;
            return [...camera.getEye(), ...camera.getLookAt()];
        }, time);
        const runs = [];
        for (const offset of [0, 70000]) {
            if (offset) {
                if (replay) await replay.click({ timeout: 5000 });
                else await page.evaluate(() => { window.grammar.tours[0].replay(); });
            }
            if (replay) assert(await replay.isDisabled());
            const poses = [];
            for (const seconds of [0, 10, 21, 35, 42, 46, 50, 60, 70]) {
                poses.push(await sample(offset + seconds * 1000));
            }
            if (replay) assert(await replay.isEnabled());
            runs.push(poses);
        }
        assert.deepEqual(runs[1], runs[0], mode + ' replay');
        const count = await page.evaluate(async () => (await window.db.getLayer('table_osm_roads')).features.length);
        return { count, poses: runs[0] };
    }
    return page.evaluate(async ({ id, mode }) => {
        const { db, map } = window;
        const digest = async buffer => Array.from(new Uint8Array(await crypto.subtle.digest('SHA-256', buffer)))
            .map(v => v.toString(16).padStart(2, '0')).join('');
        if (id === 'D06') {
            const tables = {};
            for (const { name } of db.getLayersMetadata()) {
                const { features } = await db.getLayer(name);
                const rows = features.map(f => JSON.stringify([f.geometry, f.properties?.amenity])).sort();
                tables[name] = { count: rows.length, hash: await digest(new TextEncoder().encode(rows.join('\n'))),
                    drawn: Boolean(map.layerManager.searchByLayerId(name)) };
            }
            return tables;
        }
        if (id === 'D03') {
            const cities = {};
            for (const city of ['paris', 'new_york', 'chicago', 'paris']) {
                await db.setWorkspace(city);
                const names = db.getLayersMetadata().map(l => l.name);
                if (names.length !== 1) throw Error(JSON.stringify(names));
                const { features } = await db.getLayer(names[0]);
                const shapes = features.map(f => JSON.stringify(f.geometry)).sort();
                cities[city] = [names[0], features.length, db.getWorkspaceConfiguration(), await digest(new TextEncoder().encode(shapes.join('\n')))];
            }
            return cities;
        }
        if (id === 'A04' || id === 'T04') {
            const raster = await db.getRaster(id === 'A04' ? 'heatmap' : 'niteroi_elevation');
            const band = raster.features[0].properties.band_1;
            if (id === 'A04') return Array.from(band);
            return { cells: band.length, hash: await digest(new Float64Array(band)), bbox: raster.bbox,
                terrain: map.hasTerrain, sample: window.sample,
                distance: map.camera.getEye()[2] - map.camera.getLookAt()[2] };
        }
        const count = (await db.getLayer('table_osm_buildings')).features.length;
        const key = 'table_osm_buildings';
        const layer = map.layerManager.layers.find(l => l.layerInfo.id === key);
        const state = () => [...(layer.skippedIds ?? [])];
        const states = [state()];
        for (const ids of [[0], []]) {
            if (mode === 'python') window.setTrait(0, 'hidden', { [key]: ids });
            else if (mode === 'js') {
                if (ids.length) map.events.emit(window.clickEvent, { layerId: key, selection: ids });
                document.querySelector(ids.length ? '#hide-selected' : '#restore-all').click();
            } else map.setSkipped(key, ids);
            states.push(state());
        }
        return { count, states };
    }, { id, mode });
}
function compare(name, { js, grammar, python, raw, html }) {
    if (name === 'I01') {
        assert.deepEqual(grammar, js);
        assert.deepEqual(python, js);
        assert.deepEqual(js.states.map(s => s[2]), ['0', '1', '2', '1', '0']);
        assert.deepEqual(js.states[0], js.states.at(-1));
        console.log(name, js.tips.length, js.states[2]);
        return;
    }
    if (vectorCases.includes(name.slice(0, 3))) {
        assert(js.layers.length);
        assert(js.distance > 0);
        for (const result of [grammar, python]) {
            assert(Math.abs(result.distance - js.distance) < 0.1, result.distance + ' vs ' + js.distance);
            delete result.distance;
        }
        delete js.distance;
        if (js.center) assert.deepEqual(js.center, [500, 380]);
        // Database imports snap to a centimetre grid. Standalone maps retain source precision.
        for (const [index, layer] of js.layers.entries()) {
            if (!layer.bounds) continue;
            for (const result of [grammar, python]) {
                const actual = result.layers[index].bounds;
                layer.bounds.forEach((v, i) => assert(Math.abs(actual[i] - v) <= 0.01, actual[i] + ' vs ' + v));
                delete result.layers[index].bounds;
            }
            delete layer.bounds;
        }
        if (name.startsWith('A') || name.startsWith('S01') || name === 'D04') assert(js.layers.some(l => l.values));
        assert.deepEqual(grammar, js);
        assert.deepEqual(python, js);
        console.log(name, js.layers.map(l => l.features));
        return;
    }
    if (linkedCharts.includes(name.slice(0, 3))) {
        assert.deepEqual(grammar, js);
        assert.deepEqual(python, js);
        console.log(name, js.rows, js.selected.length);
        return;
    }
    const id = name.slice(0, 3);
    if (tileCases.includes(id)) {
        assert.equal(js.terrain, !['B01', 'B02'].includes(id));
        assert.deepEqual(js.hidden, ['T03', 'B02'].includes(id) ? ['table_osm_surface'] : []);
        assert.deepEqual(js.center, [500, 380]);
        assert.equal(Object.keys(js.vectors).length, ['T01', 'T03', 'B02'].includes(id) ? 5 : 0);
    }
    if (id === 'A07' || id === 'A08') {
        for (const [picked, state] of js.slice(0, 2).entries()) {
            assert.equal(state.mesh, id === 'A07');
            const values = state.scores ?? state.windows.map(row => row[4]);
            assert(values.every(Number.isFinite) && values.some(v => v > 0));
            if (state.scores) assert.equal(values[picked], 0);
        }
        assert.deepEqual(js[2], { mesh: false, cleared: true });
        assert.deepEqual(grammar, js);
        assert.deepEqual(python, js);
        console.log(name, js.slice(0, 2).map(state => state.scores?.filter(v => v > 0).length ?? state.windows.length));
        return;
    }
    if (id === 'A09') {
        assert.deepEqual(js.map(state => state.count), [338, 217, 7871, null]);
        const [initial, moved, regions, cleared] = js;
        assert.deepEqual(initial.charts.bars.map(chart => chart.totals.length), [24, 7]);
        for (const chart of initial.charts.bars) {
            assert.equal(chart.totals.reduce((a, b) => a + b, 0), 15000);
            assert.equal(chart.shares.reduce((sum, share) => sum + parseInt(share), 0), 338);
        }
        assert(initial.brushed.points[0] > 0 && initial.brushed.points[0] < 338);
        assert.notEqual(initial.charts.fare, initial.brushed.fare);
        assert.deepEqual(moved.charts.points, [217, 217]);
        assert.deepEqual(regions.charts.points, [2500, 2500]);
        assert.deepEqual(cleared.brushed.points, [0, 0]);
        assert.notEqual(cleared.charts.fare, cleared.brushed.fare);
        assert.deepEqual(js.map(state => state.layers), [[true, true], [true, true], [true, true], [false, false]]);
    }
    if (id === 'A04') {
        const cells = Number(name.split('-')[1]) ** 2;
        for (const array of [js, raw, grammar, python]) {
            assert.equal(array.length, cells);
            assert(array.every(Number.isFinite) && Math.max(...array) > 0);
        }
        const mismatch = (a, b) => a.filter((v, i) => Math.abs(v - b[i]) > 1e-6).length;
        const changed = mismatch(raw, js);
        assert(changed > 0, 'The reference must exercise smoothing');
        assert.equal(mismatch(js, grammar), 0, 'Grammar must reproduce the smoothed JS grid');
        assert.equal(mismatch(js, python), 0, 'The packaged widget must reproduce the smoothed JS grid');
        console.log(name, { cells, changedBySmoothing: changed, differentFromSmoothed: mismatch(js, python) });
        return;
    }
    if (id === 'I03') {
        assert(js.count > 0 && js.count === grammar.count && js.count === python.count);
        const [start, , middle, , end, turn, , , overview] = js.poses;
        assert(start[2] === 12 && middle[1] > start[1] && end[1] > middle[1]);
        assert(turn[2] === end[2] && turn[3] !== end[3] && overview[2] > end[2]);
        for (const view of [grammar, python]) {
            view.poses.forEach((pose, i) => pose.forEach((v, j) => {
                assert(Math.abs(v - js.poses[i][j]) < 0.1,
                    `Pose ${i} component ${j}: ${v} vs Gallery ${js.poses[i][j]}`);
            }));
        }
        console.log(name, { roads: js.count, poses: js.poses.length, replay: true, overview });
        return;
    }
    if (id === 'T04') {
        for (const { sample } of [js, grammar, python]) {
            assert(new Set(sample).size > 10, 'Expected a rendered terrain scene');
        }
        const error = (a, b) => a.reduce((sum, v, i) => sum + Math.abs(v - b[i]), 0) / a.length;
        const galleryGrammar = error(js.sample, grammar.sample);
        const galleryWidget = error(js.sample, python.sample);
        const grammarWidget = error(grammar.sample, python.sample);
        console.log('Terrain mean channel difference (0–255)', { galleryGrammar, galleryWidget, grammarWidget });
        console.log('Terrain camera distances', [js.distance, grammar.distance, python.distance]);
        assert(Math.max(galleryGrammar, galleryWidget) < 2 && grammarWidget < 0.5, 'Terrain framing changed');
        for (const view of [grammar, python]) {
            assert(Math.abs(view.distance - js.distance) < 0.1, 'Terrain zoom differs from AutkMap.setView');
        }
        for (const view of [js, grammar, python]) {
            delete view.sample;
            delete view.distance;
        }
    }
    if (id === 'P02' || id === 'P08') {
        for (const part of ['map', 'plot']) {
            const { w, h, rgb } = js.images[part];
            assert(new Set(rgb).size > 10, part + ' is blank');
            for (const [mode, output] of Object.entries({ grammar, python })) {
                const actual = output.images[part];
                assert.deepEqual([actual.w, actual.h], [w, h], mode + ' ' + part + ' dimensions');
                const error = rgb.reduce((sum, v, i) => sum + Math.abs(v - actual.rgb[i]), 0) / rgb.length;
                console.log(id, mode, part, w, h, 'mean RGB error', error);
                assert(error < 2, mode + ' ' + part + ' differs from Gallery');
            }
        }
        for (const output of [js, grammar, python]) delete output.images;
    }
    if (id === 'P11' || id === 'P12') {
        // Route changes and recalculation need notebook callbacks. Grammar covers the initial views.
        const initial = { ...python };
        delete initial.changed;
        delete initial.brushed;
        assert.deepEqual(grammar, initial);
    } else assert.deepEqual(grammar, python);
    assert.deepEqual(js, python);
    if (html) assert.deepEqual(html, python);
    if (id === 'S03') {
        assert.deepEqual(js.states.map(s => s[0]), ['google', 'apple', 'osm', 'light', 'dark', 'google']);
    } else if (id === 'S04') {
        assert.deepEqual(js.states, [[0.75, 0.3, true], [0, 0.3, true], [0, 1, false], [0.01, 1, true]]);
    } else if (id === 'D03') {
        assert.deepEqual(Object.values(js).map(city => city[1]), [20, 38, 77]);
    } else if (id === 'I02') {
        assert(js.count > 0);
        assert.deepEqual(js.states, [[], [0], []]);
    } else if (id === 'P02') {
        assert(js.ids.length > 0 && js.ids.length < js.dots);
    } else if (id === 'T04') {
        assert(js.terrain && js.cells > 0);
    }
    if (id === 'B03') assert.equal(js.categorical, name.endsWith('rgb'));
    if (id === 'D06') {
        const expected = name.endsWith('tags') ? 'cafes_points' : 'buildings';
        for (const layer of ['surface', 'roads', expected]) {
            const table = js['table_osm_' + layer];
            assert(table?.drawn && table.count > 0, layer + ' should be visible');
        }
        console.log(name, Object.fromEntries(Object.entries(js).map(([key, value]) => [key, value.count])));
    } else if (id === 'P11') console.log(name, { points: js.points.length, shares: js.shares.length });
    else if (id === 'P12') console.log(name, { counts: js.counts, bins: js.bins.length, selected: js.selected[2].length });
    else if (id === 'P08') console.log(name, { districts: js.boxes.length, selected: js.selected });
    else if (id === 'P10') console.log(name, { ...js, hours: js.hours.length, clicked: js.clicked.length });
    else if (id === 'A09') console.log(name, js.map(state => ({
        selected: state.count, fare: state.charts.fare, brushed: state.brushed?.fare, points: state.brushed?.points,
    })));
    else console.log(name, js);
}

assert.deepEqual(new Set(Object.keys(cases).map(name => name.slice(0, 3))), new Set(Object.keys(files)),
    'Every Gallery module needs at least one matching Python case');
const selected = process.argv.slice(2);
for (const id of selected) assert(Object.hasOwn(files, id), 'Unknown Gallery ID ' + id);
const names = Object.keys(cases).filter(name => !selected.length || selected.includes(name.slice(0, 3)));
const browser = await chromium.launch({ channel: 'chrome', args: ['--enable-unsafe-webgpu'] });
try {
    assert(names.length, 'No matching Gallery IDs');
    for (const name of names) {
        const outputs = {};
        try {
            for (const mode of ['js', 'grammar', 'python', ...(name.startsWith('A04') ? ['raw'] : []),
                ...(['S03', 'S04', 'P11', 'P12'].includes(name) ? ['html'] : [])]) {
                outputs[mode] = await run(name, mode);
            }
            compare(name, outputs);
        } catch (error) {
            console.error(name, error);
            process.exitCode = 1;
        }
    }
} finally { await browser.close(); }
