# Releasing pyautark

A release is a tag. Pushing `v<version>` runs `.github/workflows/release.yml`, which builds the sdist and the wheel,
publishes them to PyPI and creates the GitHub Release with that version's section of `CHANGELOG.md`.

## Before the tag

1. **Dependencies.** `autk-runtime/package.json` pins exact versions of `@urban-toolkit/autk` and
   `@urban-toolkit/autk-grammar` that are on npm (no checkout of a branch). The grammar is a released version, and
   `@urban-toolkit/autk` is the version that grammar depends on, which may be a release candidate.
2. **Bundle.** Rebuild it from those and commit the result: `npm ci && make build`. The wheel carries the
   committed files in `python/pyautark/static/`; the release does not rebuild them. The build also rewrites
   `THIRD_PARTY_LICENSES.txt`, the licenses of the packages in the bundle, which the wheel must carry.
3. **Version.** Set it in `python/pyproject.toml`, the only place that holds it. A pre-release is `0.3.0a1`, `0.3.0b1` or `0.3.0rc1`: pip installs it
   only with `--pre` or an exact version, and the workflow marks its GitHub Release as a pre-release.
4. **Changelog.** Give the version's heading in `CHANGELOG.md` its date, `## 0.2.0 (2026-12-15)`. The release refuses
   a heading still marked unreleased.
5. **CI.** Merge to `main` and wait for the CI workflow to pass there.
6. **Browser tests.** They need WebGPU, so CI does not run them. Either start the "Browser tests" workflow on `main`
   (Actions, Run workflow; it uses the self-hosted GPU runner), or run `npm test` on a machine with Chrome.
   `AUTARK_NETWORK=1 npm test` also draws the examples that query Overpass.
7. **License.** `python/LICENSE` is a copy of `LICENSE`, because a package can only ship files from its own folder.
   CI fails (`scripts/check_wheel.py`) when the two differ or the wheel lacks them.

## The tag

```bash
git switch main && git pull
git tag v0.2.0
git push origin v0.2.0
```

The tag must be `v` followed by the version in `python/pyproject.toml`; the workflow stops before building otherwise.
`python scripts/release_notes.py v0.2.0` runs the same check locally and prints the notes the release will carry.

## One-time setup

The workflow publishes with [PyPI trusted publishing](https://docs.pypi.org/trusted-publishers/), so no token is stored
in the repository. An owner of the `pyautark` project on PyPI adds a trusted publisher (Manage, Publishing) with:

| Field | Value |
|---|---|
| Owner | `urban-toolkit` |
| Repository | `pyautark` |
| Workflow | `release.yml` |
| Environment | `pypi` |

and the repository needs an environment named `pypi` (Settings, Environments). Adding required reviewers to it makes
each publication wait for an approval.

## If something fails

- **Before "Publish to PyPI":** nothing was published. Fix it, delete the tag (`git push --delete origin v0.2.0`),
  and tag again.
- **After it:** PyPI never accepts the same version twice. Fix the problem and release the next patch version.
