from __future__ import annotations

import sys
import tempfile
import types
import unittest
from pathlib import Path
from unittest.mock import Mock, patch

import autark as ak
from autark.display import _resolve_data_urls, _rewrite_file_urls
from autark.widget import _WIDGET_ESM


class _EventHook:
    def __init__(self) -> None:
        self.handlers: list[object] = []

    def __iadd__(self, handler: object) -> "_EventHook":
        self.handlers.append(handler)
        return self


class _FakeWindow:
    def __init__(self) -> None:
        self.events = types.SimpleNamespace(closed=_EventHook())


def _inline_spec() -> ak.AutarkSpec:
    inline = ak.GeoJSON(
        "inline_polys",
        values={"type": "FeatureCollection", "features": []},
        coordinate_format="EPSG:4326",
        layer_type="polygons",
    )
    return ak.Spec(
        metadata=ak.Metadata(title="Display test"),
        workspace=ak.Workspace(coordinate_format="EPSG:4326"),
        data=[inline],
        views=[ak.Map(layers=[ak.Layer(inline, type="polygons")])],
    )


class ResolveDataUrlsTests(unittest.TestCase):
    def test_rewrites_root_relative_urls_against_runtime_origin(self) -> None:
        spec = {"data": [{"name": "n", "url": "/examples/data/x.geojson"}]}
        out = _resolve_data_urls(spec, "http://localhost:8000/runtime.js")
        self.assertEqual(out["data"][0]["url"], "http://localhost:8000/examples/data/x.geojson")
        # Original is not mutated.
        self.assertEqual(spec["data"][0]["url"], "/examples/data/x.geojson")

    def test_leaves_absolute_urls_and_inline_values_alone(self) -> None:
        spec = {"data": [{"name": "a", "url": "https://example.com/x.csv"}, {"name": "b", "values": []}]}
        out = _resolve_data_urls(spec, "http://localhost:8000/runtime.js")
        self.assertEqual(out["data"][0]["url"], "https://example.com/x.csv")
        self.assertNotIn("url", out["data"][1])


class FileUrlRewriteTests(unittest.TestCase):
    def test_rewrites_file_urls_recursively(self) -> None:
        spec = {"data": [{"pbfFileUrl": "file:///tmp/example.osm.pbf"}], "views": []}
        out = _rewrite_file_urls(spec, "http://127.0.0.1:9999")
        self.assertEqual(
            out["data"][0]["pbfFileUrl"],
            "http://127.0.0.1:9999/__autark_file__/tmp/example.osm.pbf",
        )


class EmbeddedHtmlTests(unittest.TestCase):
    def setUp(self) -> None:
        if not _WIDGET_ESM.exists():
            self.skipTest("widget bundle not built (cd autk-runtime && npm run build:widget)")

    def test_embeds_runtime_and_spec(self) -> None:
        html = ak.to_embedded_html(_inline_spec())
        self.assertIn("<!DOCTYPE html>", html)
        self.assertIn("Display test", html)
        self.assertIn("inline_polys", html)
        # Runtime is inlined, not loaded from a dev server.
        self.assertNotIn("autk-runtime/dist/autk-runtime.js", html)
        # The bundle is larger than 1MB; the document must contain it.
        self.assertGreater(len(html), 1_000_000)

    def test_script_content_is_script_safe(self) -> None:
        html = ak.to_embedded_html(_inline_spec())
        body = html.split("<script type=\"module\">", 1)[1]
        self.assertNotIn("</script>", body.rsplit("</script>", 1)[0])

    def test_save_html_defaults_to_embedded(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            out = Path(tmp) / "viz.html"
            _inline_spec().save_html(out)
            content = out.read_text(encoding="utf-8")
            self.assertIn("<!DOCTYPE html>", content)
            self.assertNotIn("autk-runtime/dist/autk-runtime.js", content)

    def test_save_html_with_runtime_url_uses_dev_server_mode(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            out = Path(tmp) / "viz.html"
            _inline_spec().save_html(out, runtime_url="http://localhost:8000/autk-runtime/dist/autk-runtime.js")
            content = out.read_text(encoding="utf-8")
            self.assertIn("autk-runtime/dist/autk-runtime.js", content)
            self.assertLess(len(content), 100_000)

    @patch("autark.display._copy_window_assets")
    @patch("autark.display._window_origin")
    def test_open_window_writes_http_module_html_and_opens_webview(self, window_origin: Mock, copy_assets: Mock) -> None:
        server = Mock()
        window_origin.return_value = ("http://127.0.0.1:9999", server)
        fake_window = _FakeWindow()
        fake_webview = types.SimpleNamespace(create_window=Mock(return_value=fake_window), start=Mock())
        with tempfile.TemporaryDirectory() as tmp, patch.dict(sys.modules, {"webview": fake_webview}):
            out = Path(tmp) / "window.html"
            path = _inline_spec().window(height="760px", path=out)
            content = path.read_text(encoding="utf-8")
            self.assertEqual(path, out)
            self.assertIn("<!DOCTYPE html>", content)
            self.assertIn("760px", content)
            self.assertIn("Display test", content)
            self.assertIn('await import("http://127.0.0.1:9999/autark-widget.js")', content)
            copy_assets.assert_called_once_with(out.parent)
            fake_webview.create_window.assert_called_once_with(
                "Display test",
                url="http://127.0.0.1:9999/window.html",
                width=960,
                height=760,
            )
            fake_webview.start.assert_called_once_with()
            window_origin.assert_called_once_with(out.parent)
            self.assertEqual(len(fake_window.events.closed.handlers), 1)
            fake_window.events.closed.handlers[0]()
            server.shutdown.assert_called_once_with()
            server.server_close.assert_called_once_with()

    def test_open_window_raises_when_pywebview_is_missing(self) -> None:
        with tempfile.TemporaryDirectory() as tmp, patch.dict(sys.modules, {"webview": None}):
            out = Path(tmp) / "window.html"
            with self.assertRaises(RuntimeError):
                _inline_spec().window(path=out)


if __name__ == "__main__":
    unittest.main()
