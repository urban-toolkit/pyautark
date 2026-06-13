# Autark Python Wrapper

This repository contains the code for the Autark Python wrapper and its supporting TypeScript runtime.

## Main folders

- `python/` — Python API, packaging, examples, and tests
- `autk-runtime/` — runtime used by the Python package and spec-based rendering
- `schema/` — Autark spec schema
- `examples/` — example specs and sample data

## Dependency model

This repository does **not** contain the Autark source packages anymore.
It consumes published npm packages instead.

Current target package version:

```bash
npm install @urban-toolkit/autk@2.4.1
```

The runtime and gallery currently also depend on the published module packages exposed by Autark.

## Development

### Runtime

```bash
cd autk-runtime
npm install
npm run build
```

### Gallery

```bash
cd gallery
npm install
npm run dev
```

### Python wrapper

```bash
cd python
pip install -e .
python -m unittest discover -s tests
```

## Root helper commands

From the repository root:

```bash
make build
make test
make test-python
```

