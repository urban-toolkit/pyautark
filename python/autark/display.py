from __future__ import annotations

import html
import json
import os
import shutil
import tempfile
import threading
import uuid
from functools import partial
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from typing import Any
from urllib.parse import unquote, urlparse

DEFAULT_RUNTIME_URL = "http://localhost:8000/autk-runtime/dist/autk-runtime.js"
_WINDOW_SERVERS: list[ThreadingHTTPServer] = []
_WIDGET_SIDECAR_ASSETS = [
    "duckdb-mvp.wasm",
    "duckdb-browser-mvp.worker.js",
    "duckdb-eh.wasm",
    "duckdb-browser-eh.worker.js",
]


def _script_safe_json(value: Any, **kwargs: Any) -> str:
    """Serialize to JSON that is safe to inline inside a <script> element."""
    return json.dumps(value, **kwargs).replace("</", "<\\/")


def _resolve_data_urls(spec_dict: dict[str, Any], runtime_url: str) -> dict[str, Any]:
    """Rewrite root-relative data URLs against the runtime server's origin.

    The page displaying the visualization (e.g. Jupyter on :8888) is usually a
    different origin than the server hosting the runtime and data (:8000), so
    URLs like ``/examples/data/foo.geojson`` would otherwise 404 against the
    page's own origin.
    """
    parsed = urlparse(runtime_url)
    if parsed.scheme not in ("http", "https") or not parsed.netloc:
        return spec_dict
    origin = f"{parsed.scheme}://{parsed.netloc}"
    data = spec_dict.get("data")
    if not isinstance(data, list):
        return spec_dict
    rewritten = []
    changed = False
    for entry in data:
        url = entry.get("url") if isinstance(entry, dict) else None
        if isinstance(url, str) and url.startswith("/") and not url.startswith("//"):
            entry = {**entry, "url": f"{origin}{url}"}
            changed = True
        rewritten.append(entry)
    if not changed:
        return spec_dict
    return {**spec_dict, "data": rewritten}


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

    @param spec: An AutarkSpec (or plain dict spec).
    @param height: CSS height of the visualization container.
    @param title: Page title; defaults to the spec's metadata title.
    @returns A complete HTML document as a string.
    """
    from .widget import _read_widget_esm, _warn_on_relative_urls

    spec_dict = spec.to_dict() if hasattr(spec, "to_dict") else spec
    _warn_on_relative_urls(spec_dict)
    bundle_source = _read_widget_esm()

    metadata = spec_dict.get("metadata")
    metadata_title = metadata.get("title") if isinstance(metadata, dict) else None
    page_title = html.escape(title or metadata_title or "Autark visualization")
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


def to_html(
    spec: Any,
    *,
    runtime_url: str = DEFAULT_RUNTIME_URL,
    height: str = "640px",
) -> str:
    spec_dict = spec.to_dict() if hasattr(spec, "to_dict") else spec
    spec_dict = _resolve_data_urls(spec_dict, runtime_url)
    container_id = f"autark-{uuid.uuid4().hex}"
    json_spec = json.dumps(spec_dict)
    escaped_spec = html.escape(json.dumps(spec_dict, indent=2))
    return f"""<div id="{container_id}" style="width: 100%; height: {height};"></div>
<script type="module">
  import {{ AutarkRuntime }} from "{runtime_url}";
  const spec = {json_spec};
  const container = document.getElementById("{container_id}");
  AutarkRuntime.fromSpec(spec, {{ container }}).catch((error) => {{
    container.innerHTML = "<pre style='white-space: pre-wrap; color: #b00020;'></pre>";
    container.querySelector("pre").textContent = error && error.stack ? error.stack : String(error);
  }});
</script>
<details>
  <summary>Autark spec</summary>
  <pre>{escaped_spec}</pre>
</details>"""


def _to_window_html(
    spec: Any,
    *,
    module_url: str,
    height: str = "640px",
    title: str | None = None,
) -> str:
    spec_dict = spec.to_dict() if hasattr(spec, "to_dict") else spec
    metadata = spec_dict.get("metadata") if isinstance(spec_dict, dict) else None
    metadata_title = metadata.get("title") if isinstance(metadata, dict) else None
    page_title = html.escape(title or metadata_title or "Autark visualization")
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
    def translate_path(self, path: str) -> str:
        prefix = "/__autark_file__"
        if path == prefix or path.startswith(prefix + "/"):
            file_path = unquote(path[len(prefix):])
            if os.name == "nt" and file_path.startswith("/") and len(file_path) > 2 and file_path[2] == ":":
                file_path = file_path[1:]
            return file_path
        return super().translate_path(path)

    def log_message(self, format: str, *args: Any) -> None:
        return


def _window_origin(directory: Path) -> tuple[str, ThreadingHTTPServer]:
    handler = partial(_WindowRequestHandler, directory=str(directory))
    server = ThreadingHTTPServer(("127.0.0.1", 0), handler)
    threading.Thread(target=server.serve_forever, daemon=True).start()
    _WINDOW_SERVERS.append(server)
    host, port = server.server_address[:2]
    return f"http://{host}:{port}", server


def _shutdown_window_server(server: ThreadingHTTPServer) -> None:
    try:
        server.shutdown()
        server.server_close()
    finally:
        if server in _WINDOW_SERVERS:
            _WINDOW_SERVERS.remove(server)


def _copy_window_assets(directory: Path) -> None:
    from .widget import _STATIC_DIR, _WIDGET_ESM

    if not _WIDGET_ESM.exists():
        raise RuntimeError(
            f"Bundled widget runtime not found: {_WIDGET_ESM}. "
            "Build it with: cd autk-runtime && npm run build:widget"
        )
    shutil.copy2(_WIDGET_ESM, directory / _WIDGET_ESM.name)
    for asset_name in _WIDGET_SIDECAR_ASSETS:
        asset_path = _STATIC_DIR / asset_name
        if not asset_path.exists():
            raise RuntimeError(
                f"Bundled DuckDB asset not found: {asset_path}. "
                "Build it with: cd autk-runtime && npm run build:widget"
            )
        shutil.copy2(asset_path, directory / asset_name)


def _rewrite_file_urls(value: Any, origin: str) -> Any:
    if isinstance(value, dict):
        return {key: _rewrite_file_urls(item, origin) for key, item in value.items()}
    if isinstance(value, list):
        return [_rewrite_file_urls(item, origin) for item in value]
    if isinstance(value, str) and value.startswith("file://"):
        parsed = urlparse(value)
        file_path = parsed.path
        if parsed.netloc:
            file_path = f"//{parsed.netloc}{file_path}"
        return f"{origin}/__autark_file__{file_path}"
    return value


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

    Requires the ``desktop`` extra (``pip install autark[desktop]``).

    @param spec: An AutarkSpec (or plain dict spec).
    @param height: CSS height of the visualization container.
    @param title: Window/page title; defaults to the spec's metadata title.
    @param path: Optional output path. If omitted, a temporary HTML file is created.
    @returns: Path to the generated HTML file.
    """
    try:
        import webview
    except ModuleNotFoundError as exc:
        raise RuntimeError(
            "Autark window() requires pywebview. Install it with: pip install autark[desktop]"
        ) from exc

    spec_dict = spec.to_dict() if hasattr(spec, "to_dict") else spec
    metadata = spec_dict.get("metadata") if isinstance(spec_dict, dict) else None
    window_title = title or (metadata.get("title") if isinstance(metadata, dict) else None) or "Autark visualization"
    temporary_output = path is None
    if temporary_output:
        staging_dir = Path(tempfile.mkdtemp(prefix="autark-window-"))
        output_path = staging_dir / "index.html"
    else:
        output_path = Path(path)
        output_path.parent.mkdir(parents=True, exist_ok=True)
        staging_dir = output_path.parent

    _copy_window_assets(staging_dir)
    origin, server = _window_origin(staging_dir)
    served_spec = _rewrite_file_urls(spec_dict, origin)
    content = _to_window_html(served_spec, module_url=f"{origin}/autark-widget.js", height=height, title=window_title)
    output_path.write_text(content, encoding="utf-8")

    width, window_height = _window_dimensions(height)
    window = webview.create_window(window_title, url=f"{origin}/{output_path.name}", width=width, height=window_height)

    def _cleanup() -> None:
        _shutdown_window_server(server)
        if temporary_output:
            shutil.rmtree(staging_dir, ignore_errors=True)

    window.events.closed += _cleanup
    webview.start()
    return output_path
