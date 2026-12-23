"""Cross-check the non-Gallery inventory against a pinned autarkjs.org checkout."""

import argparse
import ast
import csv
import re
import subprocess
import sys
import warnings
from collections import Counter
from pathlib import Path

REVISION = "0f3465d541808cec301d5efc341c31a0ddeebde4"
ORIGIN = "autarkjs.org-" + REVISION[:8]
ROOT = Path(__file__).resolve().parents[2]
CHAPTERS = ("formats", "db", "map", "plot", "compute")
# Preserve IDs assigned by the original audit, even where a new figure comes before an old one.
EXTRA = {"db": {"5.1"}, "map": {"7.1"}, "plot": {"4.1", "5.1"}, "compute": {"2.6"}}


def references(repo, snippets=None):
    def git(*args):
        return subprocess.check_output(["git", "--no-replace-objects", "-C", str(repo), *args], text=True)

    def source(path):
        return git("show", f"{REVISION}:{path}")

    for chapter in CHAPTERS:
        path = f"tutorial/{chapter}.html"
        text = source(path)
        number = 0
        for match in re.finditer(r'<figure class="example"[^>]*data-title="([^"]+)"[^>]*>(.*?)</figure>', text, re.S):
            title, body = match.groups()
            section = title.split()[0]
            if section in EXTRA.get(chapter, set()):
                key = f"{chapter}-{section}"
            else:
                number += 1
                key = f"{chapter}-{number:02}"
            line = text.count("\n", 0, match.start()) + 1
            yield key, "tutorial", f"{path}#L{line}", title, 'data-api="grammar"' in body, 'data-api="python"' in body

    files = git("ls-tree", "-r", "--name-only", REVISION, "guide").splitlines()
    pages = [p for p in files if p == "guide/introduction.md" or
             re.fullmatch(r"guide/autk-(?:db|map|compute|plot)/[\w-]+\.md", p)]
    for path in pages:
        text = source(path)
        stem = path.removeprefix("guide/").removesuffix(".md").replace("/", "-")
        for match in re.finditer(r"<CodePlayground\b.*?/>|<ApiTabs>.*?</ApiTabs>", text, re.S):
            body = match[0]
            line = text.count("\n", 0, match.start()) + 1
            headings = re.findall(r"^#{1,4} (.+)", text[:match.start()], re.M)
            title = re.sub(r" \{#.*\}$", "", headings[-1]) if headings else stem
            if body.startswith("<ApiTabs>"):
                name = "tabs-" + re.sub("[^a-z0-9]+", "-", title.lower()).strip("-")
                kind, grammar, python = "guide-tabs", "#grammar" in body, "#python" in body
            else:
                name = re.search(r':code="([^"]+)"', body)[1]
                title += f" ({name})"
                kind, grammar, python = "guide-playground", ":grammar-spec=" in body, ":python-code=" in body
                if snippets is not None and python:
                    variable = re.search(r':python-code="(\w+)"', body)[1]
                    code = re.search(r"const " + variable + r" = `([^`]*)`", text)[1]
                    snippets[f"{stem}-{name}"] = code
            yield f"{stem}-{name}", kind, f"{path}#L{line}", title, grammar, python


def check_builders(snippets):
    """Build specs from the reviewed, immutable Guide revision without running its widgets."""
    sys.path.insert(0, str(ROOT / "python"))
    import pyautark as ak

    for key, code in snippets.items():
        tree = ast.parse(code, filename=key)
        if ast.unparse(tree.body[0]) != "import pyautark as ak" or ast.unparse(tree.body[-1]) != "spec.widget()":
            raise ValueError(f"Unexpected snippet shape in {key}")
        tree.body = tree.body[1:-1]
        if not all(isinstance(node, ast.Assign) for node in tree.body):
            raise ValueError(f"Expected only builder assignments in {key}")
        env = {"ak": ak, "__builtins__": {}}
        with warnings.catch_warnings():
            warnings.filterwarnings("ignore", message=".*root-relative.*")
            exec(compile(tree, key, "exec"), env)
            env["spec"].validate()
    print(f"{len(snippets)} Guide examples built and validated against the packaged schema")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("site", type=Path)
    parser.add_argument("--builders", action="store_true", help="run pinned Python builder assignments (needs jsonschema)")
    args = parser.parse_args()
    with (ROOT / "tests" / "parity" / "parity.csv").open(encoding="utf-8", newline="") as stream:
        actual = Counter((r["id"], r["surface"], r["source"], r["title"], r["origin"])
                         for r in csv.DictReader(stream) if r["surface"] != "gallery")
    snippets = {}
    rows = list(references(args.site, snippets))
    expected = Counter((*r[:4], ORIGIN) for r in rows)
    if expected != actual:
        raise SystemExit(f"Missing {expected - actual}\nUnexpected {actual - expected}")
    for kind in ("tutorial", "guide-playground", "guide-tabs"):
        subset = [r for r in rows if r[1] == kind]
        print(f"{kind}: {len(subset)} references, {sum(r[4] for r in subset)} grammar tabs, "
              f"{sum(r[5] for r in subset)} Python tabs")
    if args.builders:
        check_builders(snippets)


if __name__ == "__main__":
    main()
