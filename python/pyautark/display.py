from __future__ import annotations

import html
import json
import os
import shutil
import tempfile
import threading
import uuid
from functools import partial
from http import HTTPStatus
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from typing import Any
from urllib.parse import quote, unquote, urlparse, urlsplit
from urllib.request import url2pathname

_WINDOW_SERVERS: list[ThreadingHTTPServer] = []
_FILE_PREFIX = "/__autark_file__/"
_WIDGET_SIDECAR_ASSETS = [
    "duckdb-mvp.wasm",
    "duckdb-browser-mvp.worker.js",
    "duckdb-eh.wasm",
    "duckdb-browser-eh.worker.js",
]


def _script_safe_json(value: Any, **kwargs: Any) -> str:
    """Serialize to JSON that is safe to inline inside a <script> element."""
    return json.dumps(value, **kwargs).replace("</", "<\\/")


def _page_title(spec: Any, title: str | None, default: str = "Autark visualization") -> str:
    """The explicit title, else the spec's metadata title, else ``default``."""
    return title or getattr(spec, "title", None) or default


def to_embedded_html(
    spec: Any,
    *,
    height: str = "640px",
    title: str | None = None,
) -> str:
    """Render a fully self-contained HTML document for a spec.

    The widget runtime bundle is inlined into the page and loaded through a
    blob: URL, so the file works standalone (file://, email attachment, web
    host) with no local server. DuckDB sidecar assets are resolved relative to
    the module URL when the host exposes them; otherwise autk-db falls back to
    its CDN strategy. Data sources must use absolute URLs or inline ``values``.

    @param spec: An AutarkSpec (or an UrbanSpec dict).
    @param height: CSS height of the visualization container.
    @param title: Page title; defaults to the spec's metadata title.
    @returns A complete HTML document as a string.
    """
    from .widget import _read_widget_esm, _warn_on_relative_urls

    spec_dict = spec.to_dict() if hasattr(spec, "to_dict") else spec
    _warn_on_relative_urls(spec_dict)
    bundle_source = _read_widget_esm()

    page_title = html.escape(_page_title(spec, title))
    container_id = f"autark-{uuid.uuid4().hex}"

    return f"""<!DOCTYPE html>
<html>
<head>
<meta charset="UTF-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>{page_title}</title>
<style>
  body {{ margin: 0; font-family: sans-serif; }}
  #{container_id} {{ width: 100%; height: {height}; }}
</style>
</head>
<body>
<div id="{container_id}"></div>
<script type="module">
  const container = document.getElementById("{container_id}");
  try {{
    // The Autark widget runtime is inlined below and imported via a blob: URL.
    const source = {_script_safe_json(bundle_source)};
    const moduleUrl = URL.createObjectURL(new Blob([source], {{ type: "text/javascript" }}));
    const mod = await import(moduleUrl);
    URL.revokeObjectURL(moduleUrl);

    const values = new Map([
      ["spec", {_script_safe_json(spec_dict)}],
      ["height", {_script_safe_json(height)}],
    ]);
    const model = {{
      get: (name) => values.get(name),
      on: () => undefined,
      off: () => undefined,
    }};
    await mod.default.render({{ model, el: container }});
  }} catch (error) {{
    const pre = document.createElement("pre");
    pre.style.whiteSpace = "pre-wrap";
    pre.style.color = "#b00020";
    pre.textContent = error && error.stack ? error.stack : String(error);
    container.replaceChildren(pre);
  }}
</script>
</body>
</html>
"""


def _to_window_html(
    spec: Any,
    *,
    module_url: str,
    height: str = "640px",
    title: str | None = None,
) -> str:
    spec_dict = spec.to_dict() if hasattr(spec, "to_dict") else spec
    page_title = html.escape(_page_title(spec, title))
    container_id = f"autark-{uuid.uuid4().hex}"

    return f"""<!DOCTYPE html>
<html>
<head>
<meta charset="UTF-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>{page_title}</title>
<style>
  body {{ margin: 0; font-family: sans-serif; }}
  #{container_id} {{ width: 100%; height: {height}; }}
</style>
</head>
<body>
<div id="{container_id}"></div>
<script type="module">
  const container = document.getElementById("{container_id}");
  try {{
    const mod = await import({json.dumps(module_url)});
    const values = new Map([
      ["spec", {_script_safe_json(spec_dict)}],
      ["height", {_script_safe_json(height)}],
    ]);
    const model = {{
      get: (name) => values.get(name),
      on: () => undefined,
      off: () => undefined,
    }};
    await mod.default.render({{ model, el: container }});
  }} catch (error) {{
    const pre = document.createElement("pre");
    pre.style.whiteSpace = "pre-wrap";
    pre.style.color = "#b00020";
    pre.textContent = error && error.stack ? error.stack : String(error);
    container.replaceChildren(pre);
  }}
</script>
</body>
</html>
"""


class _WindowRequestHandler(SimpleHTTPRequestHandler):
    """Serves one window's registered files by URL path, and nothing else.

    A window needs its page, the widget runtime and its DuckDB assets, and the local files its spec declares
    (``file://`` URLs). Each is registered when the window opens; any other path, including the rest of the folder
    the page is written to, gets a 404.
    """

    def __init__(self, *args: Any, files: dict[str, Path], **kwargs: Any) -> None:
        self._files = files  # set first: the base class handles the request inside __init__
        super().__init__(*args, **kwargs)

    def _registered(self, path: str) -> Path | None:
        return self._files.get(unquote(urlsplit(path).path))

    def send_head(self) -> Any:
        if self._registered(self.path) is None:
            self.send_error(HTTPStatus.NOT_FOUND)
            return None
        return super().send_head()

    def translate_path(self, path: str) -> str:
        registered = self._registered(path)
        return str(registered) if registered is not None else ""

    def log_message(self, format: str, *args: Any) -> None:
        return


def _window_origin(files: dict[str, Path]) -> tuple[str, ThreadingHTTPServer]:
    """Starts a local server for one window; it serves the files in ``files``, which may be added to later."""
    handler = partial(_WindowRequestHandler, files=files)
    server = ThreadingHTTPServer(("127.0.0.1", 0), handler)
    threading.Thread(target=server.serve_forever, daemon=True).start()
    _WINDOW_SERVERS.append(server)
    port = server.server_address[1]  # bound to 127.0.0.1 above; only the port is chosen by the system
    return f"http://127.0.0.1:{port}", server


def _shutdown_window_server(server: ThreadingHTTPServer) -> None:
    try:
        server.shutdown()
        server.server_close()
    finally:
        if server in _WINDOW_SERVERS:
            _WINDOW_SERVERS.remove(server)


def _window_assets() -> dict[str, Path]:
    """The widget runtime and its DuckDB assets, by the URL path the page loads them from."""
    from .widget import _STATIC_DIR, _WIDGET_ESM

    if not _WIDGET_ESM.exists():
        raise RuntimeError(
            f"Bundled widget runtime not found: {_WIDGET_ESM}. "
            "Build it with: cd autk-runtime && npm run build:widget"
        )
    assets = {f"/{_WIDGET_ESM.name}": _WIDGET_ESM}
    for asset_name in _WIDGET_SIDECAR_ASSETS:
        asset_path = _STATIC_DIR / asset_name
        if not asset_path.exists():
            raise RuntimeError(
                f"Bundled DuckDB asset not found: {asset_path}. "
                "Build it with: cd autk-runtime && npm run build:widget"
            )
        assets[f"/{asset_name}"] = asset_path
    return assets


#: The fields of a data source that name a file to load; the only strings the window serves files for.
_DATA_URL_FIELDS = ("csvFileUrl", "geojsonFileUrl", "geoparquetFileUrl", "geotiffFileUrl", "jsonFileUrl", "pbfFileUrl")


def _serve_local_data(spec: dict[str, Any], origin: str, files: dict[str, Path], base: Path) -> dict[str, Any]:
    """Points each data source's local file at the window's server, and registers that file in ``files``.

    Only the URL fields of ``data`` entries are read; any other string, such as a value in an inline row, is left as
    it is. A ``file://`` URL names a local file, and so does a relative path, which is resolved against ``base``, the
    folder of the page. Each file gets a URL of its own, ``/__autark_file__/<n>/<name>``, keeping its name so its
    extension still tells DuckDB its format. Remote URLs are left alone.

    @raises FileNotFoundError: A declared local dataset is not a regular file.
    """
    data = spec.get("data")
    if not isinstance(data, list):
        return spec
    served = []
    for entry in data:
        if isinstance(entry, dict):
            entry = dict(entry)
            for key in _DATA_URL_FIELDS:
                value = entry.get(key)
                local = _local_path(value, base) if isinstance(value, str) else None
                if local is None:
                    continue
                if not local.is_file():
                    raise FileNotFoundError(f"Data source {entry.get('outputTableName', '')!r}: {key} {value!r} is not a file ({local})")
                entry[key] = f"{origin}{quote(_register(files, local))}"
        served.append(entry)
    return {**spec, "data": served}


def _local_path(value: str, base: Path) -> Path | None:
    """The local file a data URL names, or None for a remote one."""
    parsed = urlparse(value)
    if parsed.scheme == "file":
        return Path(url2pathname((f"//{parsed.netloc}" if parsed.netloc else "") + parsed.path))
    if parsed.scheme or value.startswith("/"):
        # http(s), data:, and the like; a Windows drive letter parses as a one-letter scheme.
        if len(parsed.scheme) == 1 and os.name == "nt":
            return Path(value)
        return None
    return base / url2pathname(value)


def _register(files: dict[str, Path], local: Path) -> str:
    """The URL path a local file is served at, registering it the first time."""
    local = local.resolve()
    for key, path in files.items():
        if key.startswith(_FILE_PREFIX) and path == local:
            return key
    count = sum(key.startswith(_FILE_PREFIX) for key in files)
    key = f"{_FILE_PREFIX}{count}/{local.name}"
    files[key] = local
    return key


def _window_dimensions(height: str) -> tuple[int, int]:
    width = 960
    if height.endswith("px"):
        try:
            content_height = int(float(height[:-2].strip()))
        except ValueError:
            content_height = 640
    else:
        content_height = 640
    return width, max(520, content_height)


def open_window(
    spec: Any,
    *,
    height: str = "640px",
    title: str | None = None,
    path: str | Path | None = None,
) -> Path:
    """Write standalone HTML for a spec and open it in a native webview window.

    Requires the ``desktop`` extra (``pip install pyautark[desktop]``).

    @param spec: An AutarkSpec (or an UrbanSpec dict).
    @param height: CSS height of the visualization container.
    @param title: Window/page title; defaults to the spec's metadata title.
    @param path: Optional output path. If omitted, a temporary HTML file is created.
    @returns: Path to the generated HTML file.
    """
    try:
        import webview
    except ModuleNotFoundError as exc:
        raise RuntimeError(
            "Autark window() requires pywebview. Install it with: pip install pyautark[desktop]"
        ) from exc

    spec_dict = spec.to_dict() if hasattr(spec, "to_dict") else spec
    window_title = _page_title(spec, title)
    temporary_output = path is None
    if path is None:
        staging_dir = Path(tempfile.mkdtemp(prefix="autark-window-"))
        output_path = staging_dir / "index.html"
    else:
        output_path = Path(path)
        output_path.parent.mkdir(parents=True, exist_ok=True)

    # The server sends only these files: the runtime, the spec's local data, and the page.
    files = _window_assets()
    origin, server = _window_origin(files)
    served_spec = _serve_local_data(spec_dict, origin, files, output_path.parent)
    content = _to_window_html(served_spec, module_url=f"{origin}/autark-widget.js", height=height, title=window_title)
    output_path.write_text(content, encoding="utf-8")
    files[f"/{output_path.name}"] = output_path

    width, window_height = _window_dimensions(height)
    window = webview.create_window(window_title, url=f"{origin}/{output_path.name}", width=width, height=window_height)

    def _cleanup() -> None:
        _shutdown_window_server(server)
        if temporary_output:
            shutil.rmtree(staging_dir, ignore_errors=True)

    if window is not None:
        window.events.closed += _cleanup
    webview.start()
    return output_path
