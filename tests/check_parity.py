"""Check the parity inventory without requiring a checkout of the JS reference."""
import csv
from collections import Counter
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
DIMENSIONS = ("api", "execution", "data", "visual", "interaction")


def main() -> None:
    with (ROOT / "tests" / "parity" / "parity.csv").open(encoding="utf-8", newline="") as file:
        rows = list(csv.DictReader(file))
    counts = Counter((row["surface"], row["origin"]) for row in rows)
    expected = {
        ("gallery", "autark-5.0.0"): 39,
        ("tutorial", "autarkjs.org-0f3465d5"): 50,
        ("guide-playground", "autarkjs.org-0f3465d5"): 98,
        ("guide-tabs", "autarkjs.org-0f3465d5"): 7,
    }
    if counts != expected:
        raise ValueError(f"Unexpected reference coverage: {counts}")
    seen = set()
    for row in rows:
        key = row["id"]
        if not key or key in seen or not row["source"] or not row["title"]:
            raise ValueError(f"Missing or duplicate reference: {row}")
        seen.add(key)
        statuses = {row[field] for field in DIMENSIONS}
        if not statuses <= {"unknown", "pass", "partial", "fail", "n/a"}:
            raise ValueError(f"{key}: unexpected status {statuses}")
        if statuses != {"unknown"} and not row["evidence"]:
            raise ValueError(f"{key}: assessment needs evidence")
        for path in row["evidence"].splitlines():
            if not (ROOT / path).is_file():
                raise ValueError(f"{key}: missing evidence {path}")
    print(f"{len(rows)} references checked")
    for field in DIMENSIONS:
        print(field, dict(Counter(row[field] for row in rows)))


if __name__ == "__main__":
    main()
