# Contributing to pyautark

Thank you for helping. Bug reports, examples, documentation fixes and code are all welcome.

## Reporting a problem

Open an [issue](https://github.com/urban-toolkit/pyautark/issues) with the pyautark version
(`python -c "import pyautark; print(pyautark.__version__)"`), where you ran it (Jupyter, VS Code, a script, an HTML
file), your browser, and the smallest spec that shows the problem. `spec.to_dict()` printed as JSON is ideal.

A problem in how a valid UrbanSpec is drawn or computed usually belongs to
[autk-grammar](https://github.com/urban-toolkit/autk-grammar) or [Autark](https://github.com/urban-toolkit/autark).
If you are not sure, open it here.

For a security problem, see [SECURITY.md](SECURITY.md).

## Setting up a clone

You need Python 3.11 or later. Node 22 is needed only to rebuild the widget, lint, or run the browser tests.

```bash
git clone https://github.com/urban-toolkit/pyautark.git
cd pyautark
python -m venv .venv
source .venv/bin/activate
pip install -e "./python[dev]"
npm ci
```

The browser bundle is committed in `python/pyautark/static/`, so the Python side works without building anything.

## What to run before a pull request

```bash
make verify                    # ESLint, widget build and type check, Python tests
cd python && python -m mypy    # the package is checked with mypy --strict
npm run validate:specs         # the JSON examples against the packaged schema
npm test                       # browser tests; needs Chrome with WebGPU
```

CI runs all of these except the browser tests, which need a GPU. Run `npm test` yourself when a change touches
`autk-runtime/`, the examples, or what a builder writes.

## Changing the package

- A builder writes UrbanSpec fields the grammar's schema has. If the grammar has no field for something, the change
  starts in [autk-grammar](https://github.com/urban-toolkit/autk-grammar).
- Add or extend a test in `python/tests/`. A new feature usually also gets an example in `examples/python/`, which
  the tests build and the browser tests draw.
- Add a line to the unreleased section of [CHANGELOG.md](CHANGELOG.md).

## Changing the widget

The source is in `autk-runtime/src/`. After a change, or after changing the pinned versions in
`autk-runtime/package.json`, rebuild and commit the result:

```bash
make build
git add python/pyautark/static
```

A notebook kernel keeps the bundle it loaded: restart the kernel and reload the page to see a new build.
The build also writes `THIRD_PARTY_LICENSES.txt`, the licenses of every package in the bundle.

## Commits and pull requests

Commit messages follow [Conventional Commits](https://www.conventionalcommits.org/en/v1.0.0/), for example
`feat(python): add Hexbin` or `fix(widget): keep the camera on a new spec`. Keep a pull request to one subject and say
how you tested it.

By contributing, you agree that your contribution is licensed under the [MIT License](LICENSE).

## Releasing

Maintainers: see [RELEASING.md](RELEASING.md).
