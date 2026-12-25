"""Join each written justification to the mutation it excuses.

Step 3 of the plan. The corpus records a surviving mutation in two places:

  results/mutants-*.txt   the run: declaration, mutated text, outcome
  */survivors.txt         the justification: declaration, mutated text, reason

Joining them answers the questions the paper rests on:
  - does every recorded survivor actually carry a justification?
  - which declarations attract the weak justifications?
  - what are the REAL reason categories, as opposed to guessed ones?

The last point is the important one. A regex pass over the reason text
classified only ~18% of 711 justifications, so the taxonomy has to be built from
the data. This script ranks distinct reason phrasings by frequency, which is the
seed for hand-coding.

Read-only with respect to the corpus.

Usage:
    python join_survivors.py --corpus data/raw/crypto-notes --out results/processed
"""

from __future__ import annotations

import argparse
import csv
import json
import re
import sys
import unicodedata
from collections import Counter, defaultdict
from pathlib import Path

# The corpus is full of mathematical Unicode and Windows consoles default to
# cp1252. PYTHONIOENCODING cannot be relied on: python -I ignores environment
# variables, so set the stream encoding here instead.
for _stream in (sys.stdout, sys.stderr):
    try:
        _stream.reconfigure(encoding="utf-8", errors="replace")
    except (AttributeError, ValueError):
        pass

CHANGE_RE = re.compile(r"⟦(.*?)↦(.*?)⟧", re.DOTALL)


def norm(s: str) -> str:
    """Collapse whitespace and unicode form so near-identical text joins."""
    s = unicodedata.normalize("NFC", s)
    return re.sub(r"\s+", " ", s).strip()


def reason_shape(reason: str) -> str:
    """Strip the specifics out of a reason so phrasings group together.

    "the proof of Bridge.program_bound stops at a limit of Lean" and
    "the proof of CCode.c_answer.answers stops at a limit of Lean" are the same
    argument about different declarations, and must land in the same bucket.
    """
    r = norm(reason).lower()
    r = re.sub(r"\b[a-z][\w.']*\.[\w.']+\b", "<DECL>", r)   # dotted identifiers
    r = re.sub(r"\b\d+(\s*/\s*\d+)?\b", "<NUM>", r)          # numbers, fractions
    r = re.sub(r"\s+", " ", r)
    return r.strip()


def parse_survivors(path: Path, note: str) -> list[dict]:
    """Parse one survivors.txt. Columns: declaration, change, reason."""
    rows: list[dict] = []
    text = path.read_text(encoding="utf-8", errors="replace")
    rel = path.relative_to(path.parents[len(path.parts) - path.parts.index("notes") - 2])

    for lineno, line in enumerate(text.splitlines(), 1):
        if not line.strip() or line.lstrip().startswith("#"):
            continue
        parts = line.rstrip("\n").split("\t")
        if len(parts) < 2:
            continue

        # Last field is the reason; first is the declaration; middle is the change.
        decl = parts[0].strip()
        reason = parts[-1].strip()
        mutated = "\t".join(parts[1:-1]).strip() if len(parts) > 2 else ""

        scope, _, name = decl.partition(":")
        change = CHANGE_RE.search(mutated)

        rows.append({
            "note": note,
            "survivors_file": str(rel).replace("\\", "/"),
            "line": lineno,
            "scope": scope,
            "declaration": name or scope,
            "change_from": norm(change.group(1)) if change else "",
            "change_to": norm(change.group(2)) if change else "",
            "mutated_norm": norm(mutated),
            "reason": reason,
            "reason_shape": reason_shape(reason),
            "undecided": reason.lower().startswith("undecided"),
        })
    return rows


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--corpus", default="data/raw/crypto-notes", type=Path)
    ap.add_argument("--out", default="results/processed", type=Path)
    args = ap.parse_args()

    # Notes split into parts keep per-part justification files alongside the
    # main one: survivors-fips.txt, survivors-language.txt, survivors-vectors.txt.
    # Globbing only "survivors.txt" silently loses those and makes recorded
    # survivors look unjustified, so match the prefix.
    files = sorted(set(args.corpus.glob("notes/*/**/survivors.txt"))
                   | set(args.corpus.glob("notes/*/**/survivors-*.txt")))
    if not files:
        print(f"ERROR: no survivors*.txt under {args.corpus}/notes/")
        return 1

    just: list[dict] = []
    for f in files:
        note = f.parts[f.parts.index("notes") + 1]
        just.extend(parse_survivors(f, note))

    print(f"Parsed {len(just)} justifications from {len(files)} survivors.txt files.\n")

    # ---- join to the recorded lean survivors -----------------------------
    lean_csv = args.out / "lean_mutants.csv"
    matched = unmatched = 0
    if lean_csv.exists():
        with lean_csv.open(encoding="utf-8") as fh:
            lean = list(csv.DictReader(fh))
        recorded = [r for r in lean if r["outcome"] == "survived"]

        # Index justifications by (note, declaration, change) and a looser key.
        idx = defaultdict(list)
        for j in just:
            idx[(j["note"], j["declaration"], j["change_from"], j["change_to"])].append(j)
        loose = defaultdict(list)
        for j in just:
            loose[(j["note"], j["declaration"])].append(j)

        for r in recorded:
            key = (r["note"], r["definition"],
                   norm(r["change_from"]), norm(r["change_to"]))
            if idx.get(key) or loose.get((r["note"], r["definition"])):
                matched += 1
            else:
                unmatched += 1

        print(f"Recorded lean survivors: {len(recorded)}")
        print(f"  matched to a justification:   {matched}")
        print(f"  NOT matched:                  {unmatched}")
        if unmatched == 0:
            print("  -> every recorded survivor carries a written reason.")
        print()
    else:
        print(f"NOTE: {lean_csv} missing; run parse_mutants.py first. "
              f"Skipping the join.\n")

    # ---- the taxonomy seed: distinct reason shapes by frequency ----------
    shapes = Counter(j["reason_shape"] for j in just)
    by_note = Counter(j["note"] for j in just)
    undecided = [j for j in just if j["undecided"]]

    args.out.mkdir(parents=True, exist_ok=True)
    keys = list(just[0].keys())
    with (args.out / "justifications.csv").open("w", newline="", encoding="utf-8") as fh:
        w = csv.DictWriter(fh, fieldnames=keys)
        w.writeheader()
        w.writerows(just)

    with (args.out / "reason_shapes.csv").open("w", newline="", encoding="utf-8") as fh:
        w = csv.writer(fh)
        w.writerow(["count", "share_pct", "cumulative_pct", "reason_shape", "example"])
        cum = 0
        for shape, n in shapes.most_common():
            cum += n
            example = next(j["reason"] for j in just if j["reason_shape"] == shape)
            w.writerow([n, f"{100*n/len(just):.2f}", f"{100*cum/len(just):.2f}",
                        shape, example])

    # ---- report ----------------------------------------------------------
    print("=" * 76)
    print("TAXONOMY SEED: distinct reason phrasings by frequency")
    print("=" * 76)
    print(f"{'n':>5}{'share':>8}{'cum':>8}  reason shape")
    print("-" * 76)
    cum = 0
    for shape, n in shapes.most_common(20):
        cum += n
        print(f"{n:>5}{100*n/len(just):>7.1f}%{100*cum/len(just):>7.1f}%  "
              f"{shape[:56]}")
    print("-" * 76)
    print(f"{len(shapes)} distinct shapes over {len(just)} justifications.")
    top10 = sum(n for _, n in shapes.most_common(10))
    print(f"Top 10 shapes cover {100*top10/len(just):.1f}% of all justifications.")
    print(f"Shapes occurring once: {sum(1 for n in shapes.values() if n == 1)}")

    print(f"\n'undecided' (checker could not decide, not an argument): "
          f"{len(undecided)} ({100*len(undecided)/len(just):.1f}%)")

    print(f"\n{'note':<42}{'justifications':>15}")
    print("-" * 76)
    for n, c in by_note.most_common():
        print(f"{n:<42}{c:>15}")

    summary = {
        "survivors_files": len(files),
        "justifications_total": len(just),
        "recorded_lean_survivors_matched": matched,
        "recorded_lean_survivors_unmatched": unmatched,
        "distinct_reason_shapes": len(shapes),
        "top10_shape_coverage_pct": round(100 * top10 / len(just), 2),
        "singleton_shapes": sum(1 for n in shapes.values() if n == 1),
        "undecided_count": len(undecided),
        "undecided_pct": round(100 * len(undecided) / len(just), 2),
        "by_note": dict(by_note.most_common()),
    }
    (args.out / "justifications_summary.json").write_text(
        json.dumps(summary, indent=2, ensure_ascii=False), encoding="utf-8")

    print(f"\nWrote justifications.csv, reason_shapes.csv, "
          f"justifications_summary.json to {args.out}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
