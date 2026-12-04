"""Prints the changelog section of a release, after checking that the tag, the package and the changelog agree.

Usage: python scripts/release_notes.py v0.2.0 > release-notes.md

Fails when the tag is not ``v`` followed by the version in python/pyproject.toml, when CHANGELOG.md has no section
for that version, or when the section is still marked unreleased.
"""

from __future__ import annotations

import re
import sys
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]


def package_version() -> str:
    text = (REPO / "python" / "pyproject.toml").read_text(encoding="utf-8")
    project = text.split("[project]", 1)[1]
    match = re.search(r'^version\s*=\s*"([^"]+)"', project, re.MULTILINE)
    if not match:
        raise SystemExit("python/pyproject.toml has no [project] version")
    return match.group(1)


def changelog_section(version: str) -> str:
    lines = (REPO / "CHANGELOG.md").read_text(encoding="utf-8").splitlines()
    heading = re.compile(rf"^## {re.escape(version)}(\s|$)")
    start = next((index for index, line in enumerate(lines) if heading.match(line)), None)
    if start is None:
        raise SystemExit(f"CHANGELOG.md has no section '## {version}'")
    if "unreleased" in lines[start].lower():
        raise SystemExit(f"CHANGELOG.md still marks {version} as unreleased: put the release date in its heading")
    end = next((index for index in range(start + 1, len(lines)) if lines[index].startswith("## ")), len(lines))
    body = "\n".join(lines[start + 1:end]).strip()
    if not body:
        raise SystemExit(f"CHANGELOG.md has an empty section for {version}")
    return body


def main(tag: str) -> int:
    version = package_version()
    if tag != f"v{version}":
        raise SystemExit(f"tag {tag} does not match the package version {version} (expected v{version})")
    print(changelog_section(version))
    return 0


if __name__ == "__main__":
    if len(sys.argv) != 2:
        print(__doc__, file=sys.stderr)
        raise SystemExit(2)
    raise SystemExit(main(sys.argv[1]))
