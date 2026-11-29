from __future__ import annotations

import argparse
import sys
from pathlib import Path
from typing import TYPE_CHECKING, Sequence

if TYPE_CHECKING:
    from .spec import AutarkSpec


def cli(
    spec: "AutarkSpec",
    *,
    argv: Sequence[str] | None = None,
    description: str | None = None,
) -> None:
    """Dispatch a small CLI for a built spec.

    Without flags, opens the spec in a native window (requires the ``desktop``
    extra). Action flags suppress the window and perform the requested action.

    Flags:
      ``--output PATH``  Write the spec as JSON.
      ``--html PATH``    Write a standalone HTML file (embedded runtime by default).
      ``--validate``     Validate against the bundled JSON schema.
      ``--json``         Print the spec as JSON to stdout.
      ``--height H``     Override the window/HTML height (default ``760px``).
      ``--schema PATH``  Override the schema path used by ``--validate``.

    @example
    if __name__ == "__main__":
        ak.cli(spec)
    """
    parser = argparse.ArgumentParser(description=description)
    parser.add_argument("--output", type=Path, help="Write the spec as JSON to this path.")
    parser.add_argument("--html", type=Path, help="Write a standalone HTML file to this path.")
    parser.add_argument("--validate", action="store_true", help="Validate the spec against the JSON schema.")
    parser.add_argument("--json", action="store_true", help="Print the spec as JSON to stdout.")
    parser.add_argument("--height", default="760px", help="Window/HTML height (default: 760px).")
    parser.add_argument("--schema", type=Path, help="Override the schema path for --validate.")
    args = parser.parse_args(argv)

    if args.validate:
        try:
            spec.validate(args.schema)
        except Exception as exc:
            print(f"Validation failed: {exc}", file=sys.stderr)
            sys.exit(1)
        print("Validation passed.")

    if args.output:
        spec.save_json(args.output)
        print(f"JSON spec saved to: {args.output}")

    if args.html:
        spec.save_html(args.html, height=args.height)
        print(f"HTML saved to: {args.html}")

    if args.json:
        print(spec.to_json())

    if not (args.validate or args.output or args.html or args.json):
        spec.window(height=args.height)
