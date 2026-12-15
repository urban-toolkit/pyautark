# autk-runtime

The browser side of pyautark: an [anywidget](https://anywidget.dev) bundle that runs an **UrbanSpec**
([autk-grammar](https://github.com/urban-toolkit/autk-grammar)) with `AutkGrammar`.

There is no runtime of its own. `src/grammar-widget.ts` builds the page the grammar draws into (one canvas per map,
one `div` per plot, arranged by the spec's `layout`), runs the spec, and reports plot selections back. `src/widget.ts`
is the anywidget entry: it reads the `spec` and `height` traits, and writes the `selections` trait
(`{ [plotId]: featureIds }`).

Follow [Testing an unreleased grammar](../README.md#testing-an-unreleased-grammar) from
the repository root. The checked-in npm pin (5.7.3) predates the local grammar used by this
branch. The build refuses the published pin before replacing any assets.

After installing the local grammar, `npm run build` here writes the widget, DuckDB assets
and the installed grammar's schema to `python/pyautark/static/`. Python uses that schema
for `spec.validate()`. The same bundle serves `spec.widget()`, `spec.save_html()` and `spec.window()`.
