# Coding sheets

Generated from `justifications.csv`. Codebook pinned at commit `3da6550e14796d1859e22df2720a3ff42fee0f48`.

| | |
|---|---|
| Justifications | 868 |
| Distinct shapes to code | 228 |
| Singleton shapes (read individually) | 129 |
| Top 10 shapes cover | 41.6% of rows |

## How to code

1. Read `../../notes/codebook.md` **first**, and do not edit it once you start.
2. Fill in `coding_sheet_shapes.csv`, one row per shape:
   - `category` one of A B C D E F G H I Z
   - `status` one of ARGUMENT / DEFLECTION / ADMISSION
   - `checkability` one of HIGH / MEDIUM / NONE
   - `hedged`, `limit_mentioned`, `needs_ruling`: `TRUE` or blank
   - `coder`: your initials
   - every `Z` needs a `note_to_self`
3. Work top-down: the first 10 rows settle 42% of the corpus.
4. For a shape whose meaning is unclear, open `coding_sheet_rows.csv`, filter to
   that `shape_id`, and read the actual mutations it excuses.
5. Codes propagate by `shape_id`. Do not code rows individually.

## Reliability

A second coder independently codes a random 15% of shapes (n~34),
with the seed recorded, into a copy named `coding_sheet_shapes__coder2.csv`.
Compute Cohen's kappa per axis. Below ~0.6 the codebook is not reliable: revise,
re-freeze, recode. Do not report unreliable codes.

## Before coding begins

Resolve the `"not accepted: ..."` ruling described in codebook section A against
`tools/lean/README.md`, write the ruling into the codebook, and re-freeze.
