# autk-runtime

The browser side of pyautark: an [anywidget](https://anywidget.dev) bundle that runs an **UrbanSpec**
([autk-grammar](https://github.com/urban-toolkit/autk-grammar)) with `AutkGrammar`.

There is no runtime of its own. `src/grammar-widget.ts` builds the page the grammar draws into (one canvas per map,
one `div` per plot, arranged by the spec's `layout`), runs the spec, and reports plot selections back. `src/widget.ts`
is the anywidget entry: it reads the `spec`, `height`, `pick`, `hidden` and `feature_tooltip` traits, writes the
`selections` trait (`{ [plotId]: featureIds }`), and reads and writes `picked` (`{ [table]: positions }`).

After `npm ci` in the repository root, `npm run build` here writes the widget, DuckDB assets,
the installed grammar's schema and the licenses of the bundled packages (`THIRD_PARTY_LICENSES.txt`)
to `python/pyautark/static/`. Python uses that schema
for `spec.validate()`. The same bundle serves `spec.widget()`, `spec.save_html()` and `spec.window()`.

## Testing

The UrbanSpec engine is tested in autk-grammar (`npm run test:e2e` there). The widget is tested from the repository
root: `npm test` draws every example in Chrome and drives the traits with the mouse (`tests/*.spec.ts`), and
`npm run validate:specs` checks `examples/specs/*.json` against `python/pyautark/static/urbanspec.json`, the schema
the widget build writes. The Python tests are in `python/tests`.
