from __future__ import annotations

import sys
import tempfile
import types
import unittest
from pathlib import Path
from unittest.mock import Mock, patch

import pyautark as ak
from pyautark.display import _serve_local_data, _shutdown_window_server, _window_origin
from pyautark.widget import _WIDGET_ESM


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
        data=[inline],
        views=[ak.Map(layers=[ak.Layer(inline)])],
    )


def _get(url: str) -> tuple[int, str]:
    import urllib.error
    import urllib.request

    try:
        with urllib.request.urlopen(url, timeout=5) as response:
            return response.status, response.read().decode()
    except urllib.error.HTTPError as error:
        error.close()
        return error.code, ""


class LocalDataTests(unittest.TestCase):
    """Only a data source's file fields are served, each file once, and nothing else in the spec changes."""

    def setUp(self) -> None:
        self.folder = Path(tempfile.mkdtemp())
        self.addCleanup(lambda: __import__("shutil").rmtree(self.folder, ignore_errors=True))
        (self.folder / "data").mkdir()
        (self.folder / "data" / "roads.geojson").write_text('{"type": "FeatureCollection", "features": []}', encoding="utf-8")
        (self.folder / "a b.csv").write_text("id\n1\n", encoding="utf-8")

    def test_declared_files_are_registered_and_inline_values_kept(self) -> None:
        spec = {"data": [
            {"type": "osm", "outputTableName": "osm", "pbfFileUrl": (self.folder / "a b.csv").as_uri()},
            {"type": "geojson", "outputTableName": "roads", "geojsonFileUrl": "data/roads.geojson"},
            {"type": "csv", "outputTableName": "again", "csvFileUrl": (self.folder / "a b.csv").as_uri()},
            {"type": "json", "outputTableName": "notes", "values": [{"note": "file:///etc/hosts"}]},
            {"type": "csv", "outputTableName": "remote", "csvFileUrl": "https://example.org/x.csv"},
        ]}
        files: dict[str, Path] = {}
        out = _serve_local_data(spec, "http://127.0.0.1:9999", files, self.folder)["data"]
        self.assertEqual(out[0]["pbfFileUrl"], "http://127.0.0.1:9999/__autark_file__/0/a%20b.csv")
        self.assertEqual(out[1]["geojsonFileUrl"], "http://127.0.0.1:9999/__autark_file__/1/roads.geojson")
        self.assertEqual(out[2]["csvFileUrl"], out[0]["pbfFileUrl"])
        self.assertEqual(out[3], spec["data"][3])   # an inline value that looks like a file URL is data, not a file
        self.assertEqual(out[4]["csvFileUrl"], "https://example.org/x.csv")
        self.assertEqual(files, {"/__autark_file__/0/a b.csv": (self.folder / "a b.csv").resolve(),
                                 "/__autark_file__/1/roads.geojson": (self.folder / "data" / "roads.geojson").resolve()})
        self.assertEqual(spec["data"][1]["geojsonFileUrl"], "data/roads.geojson")   # the input is not changed

    def test_a_declared_dataset_must_be_a_file(self) -> None:
        for url in ("data/missing.geojson", (self.folder / "data").as_uri()):
            with self.subTest(url=url), self.assertRaisesRegex(FileNotFoundError, "not a file"):
                _serve_local_data({"data": [{"outputTableName": "t", "geojsonFileUrl": url}]}, "http://o", {}, self.folder)


class WindowServerTests(unittest.TestCase):
    """The window's server sends the files registered for it, and refuses everything else."""

    def test_serves_declared_files_only(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            folder = Path(tmp)
            (folder / "map.html").write_text("<p>page</p>", encoding="utf-8")
            (folder / "data").mkdir()
            (folder / "data" / "roads.geojson").write_text("{}", encoding="utf-8")
            (folder / "data" / "other.geojson").write_text("private", encoding="utf-8")
            (folder / "secret.txt").write_text("private", encoding="utf-8")
            files: dict[str, Path] = {}
            origin, server = _window_origin(files)
            try:
                spec = _serve_local_data({"data": [{"outputTableName": "roads", "geojsonFileUrl": "data/roads.geojson"}]},
                                         origin, files, folder)
                files["/map.html"] = folder / "map.html"
                self.assertEqual(_get(spec["data"][0]["geojsonFileUrl"]), (200, "{}"))
                self.assertEqual(_get(f"{origin}/map.html"), (200, "<p>page</p>"))
                for refused in (f"{origin}/secret.txt", f"{origin}/", f"{origin}/data/roads.geojson",
                                f"{origin}/data/other.geojson", f"{origin}/__autark_file__{folder / 'secret.txt'}",
                                f"{origin}/__autark_file__/0/../../secret.txt", f"{origin}/__autark_file__/1/secret.txt"):
                    with self.subTest(url=refused):
                        self.assertEqual(_get(refused)[0], 404)
            finally:
                _shutdown_window_server(server)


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

    @patch("pyautark.display._window_assets", return_value={"/autark-widget.js": Path("/static/autark-widget.js")})
    @patch("pyautark.display._window_origin")
    def test_open_window_writes_http_module_html_and_opens_webview(self, window_origin: Mock, window_assets: Mock) -> None:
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
            fake_webview.create_window.assert_called_once_with(
                "Display test",
                url="http://127.0.0.1:9999/window.html",
                width=960,
                height=760,
            )
            fake_webview.start.assert_called_once_with()
            # The server sends the runtime and the page, not the folder the page is written to.
            served = window_origin.call_args.args[0]
            self.assertEqual(served, {"/autark-widget.js": Path("/static/autark-widget.js"), "/window.html": out})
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
