"""Parse the mutation-testing records in the anthropics/crypto-notes corpus.

The corpus ships two kinds of record, both under notes/*/results/mutants-*:

  record: mutants        code mutation (C, Rust, assembly, Python).
                         Two tables -- per file and per mutation kind -- with
                         columns naming test stages, then one line per
                         SURVIVING mutant (a change the tests failed to catch).

  record: lean-mutants   specification mutation. A Lean definition is corrupted
                         and the record says whether anything noticed. This is
                         the formal-verification specification gap measured
                         directly, which is why we care about it most.

Row format for lean-mutants (tab separated):
    <scope>:<definition>  <mutated text, change marked as a-to-b>  <outcome>  <caught by>

Outcomes seen: proof (a proof broke), ill-formed (does not typecheck),
witness (a witness/test caught it), and variants carrying "explained".

Writes tidy CSVs plus a summary JSON. Read-only with respect to the corpus.

Usage:
    python parse_mutants.py --corpus data/raw/crypto-notes --out results/processed
"""

from __future__ import annotations

import argparse
import csv
import json
import re
from collections import Counter, defaultdict
from pathlib import Path

# Change marker used in the corpus: original then replacement inside brackets.
CHANGE_RE = re.compile(r"⟦(.*?)↦(.*?)⟧", re.DOTALL)

# Security-relevant mutation kinds, per tools/mutate/README.md: "check"
# disables a refusal, "guard" removes a wipe, a value barrier, a fence or
# volatile. A survivor in these is far more interesting than one in "number".
SECURITY_KINDS = {"check", "guard"}

# Survivors matching these are touching constant-time / memory-safety
# machinery rather than ordinary arithmetic.
GUARD_PAT = re.compile(
    r"volatile|__asm__|memory|barrier|fence|zeroi|wipe|clear|secure_|"
    r"ct_|constant.?time",
    re.IGNORECASE,
)


def parse_header(lines: list[str]) -> tuple[dict[str, str], int]:
    """Read leading 'key: value' lines. Returns (header, index of first body line)."""
    header: dict[str, str] = {}
    i = 0
    for i, line in enumerate(lines):
        if not line.strip():
            return header, i + 1
        m = re.match(r"^([a-z-]+):\s*(.*)$", line)
        if not m:
            return header, i
        header[m.group(1)] = m.group(2)
    return header, i + 1


def parse_code_record(path: Path, lines: list[str], note: str) -> dict:
    """Parse a 'record: mutants' file into tables plus survivor rows."""
    header, start = parse_header(lines)
    by_file: list[dict] = []
    by_kind: list[dict] = []
    survivors: list[dict] = []

    current: str | None = None
    cols: list[str] = []

    for line in lines[start:]:
        if not line.strip():
            current = None
            continue
        parts = line.rstrip("\n").split("\t")
        tag = parts[0].strip()

        if tag in ("file", "kind") and len(parts) > 1:
            current, cols = tag, [c.strip() for c in parts[1:]]
            continue

        if tag == "survived":
            # "survived\t<path> <description> #<n>"
            body = "\t".join(parts[1:]).strip()
            m = re.match(r"^(\S+)\s+(.*?)(?:\s+#(\d+))?$", body)
            fpath, desc, count = (m.group(1), m.group(2), m.group(3)) if m else ("", body, None)
            survivors.append({
                "note": note,
                "record": path.name,
                "file": fpath,
                "description": desc,
                "count": int(count) if count else 1,
                "touches_guard": bool(GUARD_PAT.search(desc)),
            })
            continue

        if current and len(parts) > 1:
            row = {"note": note, "record": path.name, current: tag}
            for name, val in zip(cols, parts[1:]):
                val = val.strip()
                row[name] = int(val) if val.lstrip("-").isdigit() else val
            (by_file if current == "file" else by_kind).append(row)

    return {
        "note": note, "record": path.name, "kind": "code",
        "header": header, "by_file": by_file, "by_kind": by_kind,
        "survivors": survivors,
    }


def parse_lean_record(path: Path, lines: list[str], note: str) -> dict:
    """Parse a 'record: lean-mutants' file: one row per corrupted definition."""
    header, start = parse_header(lines)
    rows: list[dict] = []

    for line in lines[start:]:
        if not line.strip():
            continue
        parts = line.rstrip("\n").split("\t")
        if len(parts) < 3:
            continue

        target, mutated, outcome = parts[0].strip(), parts[1], parts[2].strip()
        caught_by = parts[3].strip() if len(parts) > 3 else ""

        scope, _, defname = target.partition(":")
        change = CHANGE_RE.search(mutated)

        # "limit, explained" etc. carry a qualifier after the comma.
        base, _, qualifier = outcome.partition(",")

        rows.append({
            "note": note,
            "record": path.name,
            "scope": scope,
            "definition": defname or scope,
            "outcome": base.strip(),
            "qualifier": qualifier.strip(),
            "caught_by": caught_by,
            "change_from": change.group(1).strip() if change else "",
            "change_to": change.group(2).strip() if change else "",
            "mutated_text": mutated.strip()[:400],
        })

    return {
        "note": note, "record": path.name, "kind": "lean",
        "header": header, "rows": rows,
    }


def find_records(corpus: Path) -> list[Path]:
    """All mutation records. One note stores them in a directory, so recurse."""
    out: list[Path] = []
    for p in sorted(corpus.glob("notes/*/results/mutants-*")):
        if p.is_dir():
            out.extend(sorted(q for q in p.rglob("*") if q.is_file()))
        else:
            out.append(p)
    return out


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--corpus", default="data/raw/crypto-notes", type=Path)
    ap.add_argument("--out", default="results/processed", type=Path)
    args = ap.parse_args()

    records = find_records(args.corpus)
    if not records:
        print(f"ERROR: no records under {args.corpus}/notes/*/results/")
        return 1

    parsed: list[dict] = []
    skipped: list[tuple[str, str]] = []

    for path in records:
        try:
            text = path.read_text(encoding="utf-8", errors="replace")
        except OSError as e:
            skipped.append((str(path), f"read error: {e}"))
            continue

        lines = text.splitlines()
        if not lines:
            skipped.append((path.name, "empty"))
            continue

        note = path.parts[path.parts.index("notes") + 1]
        first = lines[0].strip()

        if first == "record: mutants":
            parsed.append(parse_code_record(path, lines, note))
        elif first == "record: lean-mutants":
            parsed.append(parse_lean_record(path, lines, note))
        else:
            skipped.append((f"{note}/{path.name}", f"unknown header: {first[:60]}"))

    args.out.mkdir(parents=True, exist_ok=True)

    code = [r for r in parsed if r["kind"] == "code"]
    lean = [r for r in parsed if r["kind"] == "lean"]

    # ---- write tidy CSVs -------------------------------------------------
    def dump(name: str, rows: list[dict]) -> None:
        if not rows:
            return
        keys: list[str] = []
        for r in rows:
            for k in r:
                if k not in keys:
                    keys.append(k)
        with (args.out / name).open("w", newline="", encoding="utf-8") as fh:
            w = csv.DictWriter(fh, fieldnames=keys, extrasaction="ignore")
            w.writeheader()
            w.writerows(rows)
        print(f"  wrote {name} ({len(rows)} rows)")

    kind_rows = [r for rec in code for r in rec["by_kind"]]
    file_rows = [r for rec in code for r in rec["by_file"]]
    surv_rows = [r for rec in code for r in rec["survivors"]]
    lean_rows = [r for rec in lean for r in rec["rows"]]

    print(f"\nParsed {len(parsed)} records "
          f"({len(code)} code, {len(lean)} lean); {len(skipped)} skipped.\n")
    dump("code_by_kind.csv", kind_rows)
    dump("code_by_file.csv", file_rows)
    dump("code_survivors.csv", surv_rows)
    dump("lean_mutants.csv", lean_rows)

    # ---- aggregate -------------------------------------------------------
    kind_tot: dict[str, Counter] = defaultdict(Counter)
    for r in kind_rows:
        k = r.get("kind") or r.get("file") or "?"
        for col, val in r.items():
            if isinstance(val, int):
                kind_tot[k][col] += val

    lean_outcomes = Counter(r["outcome"] for r in lean_rows)
    lean_explained = Counter(r["qualifier"] for r in lean_rows if r["qualifier"])

    summary = {
        "corpus_records": len(records),
        "parsed": len(parsed),
        "code_records": len(code),
        "lean_records": len(lean),
        "skipped": skipped,
        "notes_with_mutants": sorted({r["note"] for r in parsed}),
        "code_kind_totals": {k: dict(v) for k, v in sorted(kind_tot.items())},
        "code_survivors_total": sum(r["count"] for r in surv_rows),
        "code_survivors_touching_guards": sum(
            r["count"] for r in surv_rows if r["touches_guard"]),
        "lean_rows_total": len(lean_rows),
        "lean_outcomes": dict(lean_outcomes.most_common()),
        "lean_qualifiers": dict(lean_explained.most_common()),
    }
    (args.out / "summary.json").write_text(
        json.dumps(summary, indent=2, ensure_ascii=False), encoding="utf-8")

    # ---- report ----------------------------------------------------------
    print(f"\n{'='*70}\nCODE MUTATION: survival by kind\n{'='*70}")
    print(f"{'kind':<12}{'mutants':>9}{'survived':>10}{'survival %':>12}")
    print("-" * 70)
    for k, c in sorted(kind_tot.items(), key=lambda kv: -kv[1].get("survived", 0)):
        n, s = c.get("mutants", 0), c.get("survived", 0)
        flag = "  <-- security-relevant" if k in SECURITY_KINDS else ""
        print(f"{k:<12}{n:>9}{s:>10}{(100*s/n if n else 0):>11.1f}%{flag}")

    tot = sum(c.get("mutants", 0) for c in kind_tot.values())
    sur = sum(c.get("survived", 0) for c in kind_tot.values())
    print("-" * 70)
    print(f"{'TOTAL':<12}{tot:>9}{sur:>10}{(100*sur/tot if tot else 0):>11.1f}%")
    print(f"\nSurvivors touching guards/barriers/volatile: "
          f"{summary['code_survivors_touching_guards']} "
          f"of {summary['code_survivors_total']}")

    print(f"\n{'='*70}\nSPECIFICATION MUTATION (Lean): was a wrong definition noticed?"
          f"\n{'='*70}")
    print(f"{'outcome':<24}{'count':>8}{'share':>10}")
    print("-" * 70)
    for o, c in lean_outcomes.most_common():
        print(f"{o:<24}{c:>8}{(100*c/len(lean_rows) if lean_rows else 0):>9.1f}%")
    print("-" * 70)
    print(f"{'TOTAL':<24}{len(lean_rows):>8}")
    if lean_explained:
        print(f"\nQualifiers: {dict(lean_explained)}")

    print(f"\nWrote {args.out}/summary.json")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
