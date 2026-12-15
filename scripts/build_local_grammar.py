"""Rebuild a local Autark grammar from its Git base and a reviewable source patch.

Run from the pyautark root. The output stays in ignored build/ and the installed
dependencies of both worktrees are untouched. Only use a trusted grammar checkout.
"""
import argparse
import hashlib
import json
from pathlib import Path
import subprocess
import tempfile


def sha256(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def capture(repo, output):
    def git(*args, ok=(0,)):
        proc = subprocess.run(["git", *args], cwd=repo, stdout=subprocess.PIPE)
        if proc.returncode not in ok:
            proc.check_returncode()
        return proc.stdout

    base = git("rev-parse", "HEAD").decode().strip()
    # Include new source modules without staging them or touching the user's index.
    patch = output / "grammar.patch"
    with patch.open("wb") as stream:
        stream.write(git("diff", "--no-ext-diff", "--no-textconv", "--binary", base, "--"))
        for name in git("ls-files", "--others", "--exclude-standard", "-z", "--",
                        "grammar/src", "adapters/autk/src", "tests", "gallery/src").split(b"\0"):
            if name:
                stream.write(git("diff", "--binary", "--no-index", "--", "/dev/null", name.decode(), ok=(0, 1)))
    record = dict(base=base, branch=git("branch", "--show-current").decode().strip(),
                  patch_sha256=sha256(patch), node=subprocess.check_output(["node", "-v"], text=True).strip(),
                  npm=subprocess.check_output(["npm", "-v"], text=True).strip())
    (output / "source.json").write_text(json.dumps(record, indent=2) + "\n")
    return record


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("repo", type=Path, help="local autk-grammar repository")
    parser.add_argument("--replay", type=Path, help="reuse a saved source.json and grammar.patch directory")
    args = parser.parse_args()
    Path("build").mkdir(exist_ok=True)
    output = Path(tempfile.mkdtemp(prefix="grammar-", dir="build")).resolve()
    print("Review directory:", output, flush=True)
    source = args.replay or output
    record = json.loads((source / "source.json").read_text()) if args.replay else capture(args.repo, output)
    patch = source / "grammar.patch"
    if sha256(patch) != record["patch_sha256"]:
        raise SystemExit("Source patch checksum mismatch")

    with tempfile.TemporaryDirectory() as tmp:
        root = Path(tmp)
        with tempfile.TemporaryFile() as archive:
            subprocess.run(["git", "archive", record["base"]], cwd=args.repo, stdout=archive, check=True)
            archive.seek(0)
            subprocess.run(["tar", "-xf", "-"], stdin=archive, cwd=root, check=True)
        if patch.stat().st_size:
            subprocess.run(["git", "apply", str(patch.resolve())], cwd=root, check=True)
        subprocess.run(["npm", "ci", "--no-audit", "--no-fund"], cwd=root, check=True)
        subprocess.run(["npm", "run", "build", "-w", "grammar", "-w", "adapters/autk"], cwd=root, check=True)
        adapter = root / "adapters/autk"
        subprocess.run(["npm", "pack", "--ignore-scripts", "--silent", "--pack-destination", str(output)],
                       cwd=adapter, check=True)
        package, = output.glob("*.tgz")
        files = [adapter / "dist/autk-grammar.js", adapter / "build/autk-grammar-schema.json", package]
        hashes = {file.name: sha256(file) for file in files}
        (output / "sha256.json").write_text(json.dumps(hashes, indent=2) + "\n")
        if args.replay and (source / "sha256.json").exists():
            expected = json.loads((source / "sha256.json").read_text())
            if hashes != expected:
                raise SystemExit(f"Rebuild differs from {source}. Compare sha256.json and the Node and npm versions.")
        print("Local build:", package)
        print(json.dumps(hashes, indent=2))


if __name__ == "__main__":
    main()
