# Security

## Reporting a vulnerability

Please do not open a public issue for a security problem. Report it privately through GitHub:
on the repository's [Security tab](https://github.com/urban-toolkit/pyautark/security), choose
**Report a vulnerability**. Describe what you found, the pyautark version, and the steps to reproduce it.

Fixes are released for the latest version on [PyPI](https://pypi.org/project/pyautark/).

## What pyautark does on your machine

Knowing this helps to judge a report:

- **`spec.window()` starts a local web server** bound to `127.0.0.1` on a port chosen by the system. It serves the
  page, the bundled widget files and the local data files the spec declares, and answers 404 for anything else.
  It stops when the window closes.
- **The browser bundle contacts third-party services** when a spec asks for them: OpenStreetMap's Overpass API,
  web map tiles, terrain tiles, and a CDN for DuckDB's files where the page cannot read the packaged copies.
  The list is in
  [python/README.md](python/README.md#network-access).
- **`Sql` sources and `Compute.gpgpu` run code the spec's author wrote** (SQL in DuckDB-WASM, WGSL on the GPU), inside
  the browser page. Open a spec or an exported HTML file from someone else as you would any other web page.
