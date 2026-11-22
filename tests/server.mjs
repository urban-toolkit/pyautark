// Serves the widget bundle (python/pyautark/static), the example data and specs, and the specs built from the Python
// examples, for the browser tests. No dependencies: `node tests/server.mjs`.
import { createServer } from 'node:http';
import { readFile, stat } from 'node:fs/promises';
import { dirname, extname, join, normalize, resolve } from 'node:path';
import { fileURLToPath } from 'node:url';

const root = resolve(dirname(fileURLToPath(import.meta.url)), '..');
const port = Number(process.env.PORT ?? 8765);
const types = {
    '.html': 'text/html', '.js': 'text/javascript', '.json': 'application/json', '.geojson': 'application/geo+json',
    '.csv': 'text/csv', '.wasm': 'application/wasm', '.tif': 'image/tiff', '.pbf': 'application/octet-stream',
};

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
