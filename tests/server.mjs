// Serves the widget bundle (python/pyautark/static), the example data and specs, and the specs built from the Python
// examples, for the browser tests, and a web map tile source (/tiles/{z}/{x}/{y}.png) whose every tile is magenta.
// No dependencies: `node tests/server.mjs`.
import { createServer } from 'node:http';
import { deflateSync } from 'node:zlib';
import { readFile, stat } from 'node:fs/promises';
import { dirname, extname, join, normalize, resolve } from 'node:path';
import { fileURLToPath } from 'node:url';

const root = resolve(dirname(fileURLToPath(import.meta.url)), '..');
const port = Number(process.env.PORT ?? 8765);
const types = {
    '.html': 'text/html', '.js': 'text/javascript', '.json': 'application/json', '.geojson': 'application/geo+json',
    '.csv': 'text/csv', '.wasm': 'application/wasm', '.tif': 'image/tiff', '.pbf': 'application/octet-stream',
};

/** A PNG of one color, `size` pixels square. */
function solidPng(size, [r, g, b]) {
    const crcTable = Array.from({ length: 256 }, (_, n) => {
        let c = n;
        for (let k = 0; k < 8; k++) c = c & 1 ? 0xedb88320 ^ (c >>> 1) : c >>> 1;
        return c >>> 0;
    });
    const crc = (bytes) => {
        let c = 0xffffffff;
        for (const byte of bytes) c = crcTable[(c ^ byte) & 0xff] ^ (c >>> 8);
        return (c ^ 0xffffffff) >>> 0;
    };
    const chunk = (type, data) => {
        const body = Buffer.concat([Buffer.from(type, 'ascii'), data]);
        const out = Buffer.alloc(body.length + 8);
        out.writeUInt32BE(data.length, 0);
        body.copy(out, 4);
        out.writeUInt32BE(crc(body), body.length + 4);
        return out;
    };
    const header = Buffer.alloc(13);
    header.writeUInt32BE(size, 0);
    header.writeUInt32BE(size, 4);
    header.set([8, 2, 0, 0, 0], 8);   // 8 bits, RGB
    const row = Buffer.concat([Buffer.from([0]), Buffer.from(Array.from({ length: size }, () => [r, g, b]).flat())]);
    const pixels = Buffer.concat(Array.from({ length: size }, () => row));
    return Buffer.concat([Buffer.from([137, 80, 78, 71, 13, 10, 26, 10]), chunk('IHDR', header), chunk('IDAT', deflateSync(pixels)), chunk('IEND', Buffer.alloc(0))]);
}
const TILE = solidPng(256, [255, 0, 255]);

/** Where a URL path lives on disk, or undefined. */
function locate(pathname) {
    const rewrites = [
        ['/examples/', join(root, 'examples')],
        ['/specs/', join(root, 'tests', '.specs')],
        ['/harness.html', join(root, 'tests', 'harness.html')],
    ];
    for (const [prefix, dir] of rewrites) {
        if (pathname === prefix) return dir;
        if (pathname.startsWith(prefix)) return join(dir, pathname.slice(prefix.length));
    }
    return join(root, 'python', 'pyautark', 'static', pathname);
}

createServer(async (request, response) => {
    const pathname = normalize(decodeURIComponent(new URL(request.url, 'http://x').pathname));
    if (/^\/tiles\/\d+\/\d+\/\d+\.png$/.test(pathname)) {
        response.writeHead(200, { 'Content-Type': 'image/png', 'Access-Control-Allow-Origin': '*' });
        response.end(TILE);
        return;
    }
    const file = locate(pathname);
    try {
        if (!(await stat(file)).isFile()) throw new Error('not a file');
        response.writeHead(200, { 'Content-Type': types[extname(file)] ?? 'application/octet-stream' });
        response.end(await readFile(file));
    } catch {
        response.writeHead(pathname === '/favicon.ico' ? 204 : 404);
        response.end();
    }
}).listen(port, '127.0.0.1', () => console.log(`serving on http://127.0.0.1:${port}`));
