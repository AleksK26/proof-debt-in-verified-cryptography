"""Generate the hand-coding sheets for the justification taxonomy.

Two sheets, because coding 868 rows one at a time is both slower and less
consistent than coding each distinct argument once:

  coding_sheet_shapes.csv   one row per distinct argument shape (n=228).
                            This is what a human fills in.
  coding_sheet_rows.csv     one row per justification (n=868), carrying its
                            shape key so codes propagate, plus the mutation it
                            excuses for spot-checking.

Identical reason text must receive identical codes, so shape-level coding is a
consistency control rather than a shortcut. The 129 singleton shapes still need
individual reading; they are marked.

Code columns are left EMPTY on purpose. Pre-filling them would anchor the coder
and make the reliability figures meaningless.

Usage:
    python make_coding_sheet.py --out results/processed
"""

from __future__ import annotations

import argparse
import csv
import subprocess
import sys
from collections import Counter
from pathlib import Path

for _s in (sys.stdout, sys.stderr):
    try:
        _s.reconfigure(encoding="utf-8", errors="replace")
    except (AttributeError, ValueError):
        pass

# Axis 1 categories, per notes/codebook.md. Z = unclassifiable.
CATEGORIES = "A B C D E F G H I Z".split()
STATUS = ["ARGUMENT", "DEFLECTION", "ADMISSION"]
CHECKABILITY = ["HIGH", "MEDIUM", "NONE"]


def codebook_commit(repo: Path) -> str:
    """Pin the codebook version, so a coding pass is tied to one definition."""
    try:
        out = subprocess.run(
            ["git", "log", "-1", "--format=%H", "--", "notes/codebook.md"],
            cwd=repo, capture_output=True, text=True, timeout=30)
        return (out.stdout or "").strip() or "UNCOMMITTED"
    except Exception:
        return "UNKNOWN"


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--out", default="results/processed", type=Path)
    ap.add_argument("--repo", default=".", type=Path)
    args = ap.parse_args()

    src = args.out / "justifications.csv"
    if not src.exists():
        print(f"ERROR: {src} missing. Run join_survivors.py first.")
        return 1

    with src.open(encoding="utf-8") as fh:
        rows = list(csv.DictReader(fh))
    if not rows:
        print("ERROR: no justifications found.")
        return 1

    commit = codebook_commit(args.repo)
    counts = Counter(r["reason_shape"] for r in rows)
    notes_per_shape: dict[str, set[str]] = {}
    for r in rows:
        notes_per_shape.setdefault(r["reason_shape"], set()).add(r["note"])

    # Stable shape ids, most frequent first, so the sheet is reviewable.
    ordered = [s for s, _ in counts.most_common()]
    shape_id = {s: f"S{i:03d}" for i, s in enumerate(ordered, 1)}

    # ---- shape sheet (the one a human fills in) --------------------------
    shapes_path = args.out / "coding_sheet_shapes.csv"
    with shapes_path.open("w", newline="", encoding="utf-8") as fh:
        w = csv.writer(fh)
        w.writerow([
            "shape_id", "n_rows", "n_notes", "singleton",
            "category", "status", "checkability", "hedged",
            "limit_mentioned", "needs_ruling", "coder", "note_to_self",
            "reason_shape", "verbatim_example",
        ])
        for s in ordered:
            example = next(r["reason"] for r in rows if r["reason_shape"] == s)
            w.writerow([
                shape_id[s], counts[s], len(notes_per_shape[s]),
                "YES" if counts[s] == 1 else "",
                "", "", "", "", "", "", "", "",      # code columns: empty
                s, example,
            ])

    # ---- row sheet (propagation + spot checks) --------------------------
    rows_path = args.out / "coding_sheet_rows.csv"
    with rows_path.open("w", newline="", encoding="utf-8") as fh:
        w = csv.writer(fh)
        w.writerow([
            "row_id", "shape_id", "note", "survivors_file", "line",
            "declaration", "change_from", "change_to", "reason",
        ])
        for i, r in enumerate(rows, 1):
            w.writerow([
                f"R{i:04d}", shape_id[r["reason_shape"]], r["note"],
                r["survivors_file"], r["line"], r["declaration"],
                r["change_from"], r["change_to"], r["reason"],
            ])

    # ---- a short README beside the sheets -------------------------------
    singles = sum(1 for s in ordered if counts[s] == 1)
    top10 = sum(counts[s] for s in ordered[:10])
    readme = args.out / "CODING_README.md"
    readme.write_text(f"""# Coding sheets

Generated from `justifications.csv`. Codebook pinned at commit `{commit}`.

| | |
|---|---|
| Justifications | {len(rows)} |
| Distinct shapes to code | {len(ordered)} |
| Singleton shapes (read individually) | {singles} |
| Top 10 shapes cover | {100*top10/len(rows):.1f}% of rows |

## How to code

1. Read `../../notes/codebook.md` **first**, and do not edit it once you start.
2. Fill in `coding_sheet_shapes.csv`, one row per shape:
   - `category` one of {' '.join(CATEGORIES)}
   - `status` one of {' / '.join(STATUS)}
   - `checkability` one of {' / '.join(CHECKABILITY)}
   - `hedged`, `limit_mentioned`, `needs_ruling`: `TRUE` or blank
   - `coder`: your initials
   - every `Z` needs a `note_to_self`
3. Work top-down: the first 10 rows settle {100*top10/len(rows):.0f}% of the corpus.
4. For a shape whose meaning is unclear, open `coding_sheet_rows.csv`, filter to
   that `shape_id`, and read the actual mutations it excuses.
5. Codes propagate by `shape_id`. Do not code rows individually.

## Reliability

A second coder independently codes a random 15% of shapes (n~{max(1, round(0.15*len(ordered)))}),
with the seed recorded, into a copy named `coding_sheet_shapes__coder2.csv`.
Compute Cohen's kappa per axis. Below ~0.6 the codebook is not reliable: revise,
re-freeze, recode. Do not report unreliable codes.

## Before coding begins

Resolve the `"not accepted: ..."` ruling described in codebook section A against
`tools/lean/README.md`, write the ruling into the codebook, and re-freeze.
""", encoding="utf-8")

    print(f"Justifications:      {len(rows)}")
    print(f"Distinct shapes:     {len(ordered)}  <- what gets coded by hand")
    print(f"Singletons:          {singles}")
    print(f"Top 10 cover:        {100*top10/len(rows):.1f}% of rows")
    print(f"Codebook commit:     {commit}")
    print()
    print(f"Wrote {shapes_path}")
    print(f"      {rows_path}")
    print(f"      {readme}")
    if commit in ("UNCOMMITTED", "UNKNOWN"):
        print("\nWARNING: codebook.md is not committed. Commit it before "
              "coding so the pass is tied to a frozen definition.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
