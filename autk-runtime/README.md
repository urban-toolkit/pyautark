# autk-runtime

The browser side of pyautark: an [anywidget](https://anywidget.dev) bundle that runs an **UrbanSpec**
([autk-grammar](https://github.com/urban-toolkit/autk-grammar)) with `AutkGrammar`.

There is no runtime of its own. `src/grammar-widget.ts` builds the page the grammar draws into (one canvas per map,
one `div` per plot, arranged by the spec's `layout`), runs the spec, and reports plot selections back. `src/widget.ts`
is the anywidget entry: it reads the `spec` and `height` traits, and writes the `selections` trait
(`{ [plotId]: featureIds }`).

```bash
npm install
npm run build   # writes python/pyautark/static/autark-widget.js and the DuckDB assets
```

The same bundle is used by `spec.widget()`, `spec.save_html()` and `spec.window()`.

`@urban-toolkit/autk-grammar` is the published npm package, pinned to one version (`5.7.0`). The build also
writes that version's `build/autk-grammar-schema.json` to `python/pyautark/static/urbanspec.json`, the schema
`spec.validate()` uses; to upgrade the grammar, change the pin and rebuild.
