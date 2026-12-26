# Proof Debt in Verified Cryptography

**What gets accepted when a proof checker cannot decide?**

An audit of the written justifications in
[`anthropics/crypto-notes`](https://github.com/anthropics/crypto-notes) — a
machine-checked cryptography corpus of 223 notes and ~139,000 Lean files,
released 2026-12-22.

Pinned at corpus commit `a9d52cd52f439085d5bcb306a8c318cd258878e9`.

---

## The idea, for someone with no background

Formal verification works like a building inspector who checks a house against
its blueprint. Every beam, every weld, checked mathematically. The inspector
certifies: *this house matches the blueprint.*

Nobody checked whether the blueprint was any good. If it omitted the fire exits,
the house is flawlessly built and still lethal.

That is the **specification gap**: a proof shows code matches a specification,
never that the specification is right. It is the oldest known limit of the
field, and the corpus states it openly in `tools/README.md`:

> *"The Lean checks show what a theorem depends on but not whether its statement
> is the right one."*

What makes this corpus unusual is that it tries to measure that gap. It
**deliberately corrupts its own definitions** — flipping a `+` to a `-` in a
security bound, replacing an adversary restriction with `True` — and records
whether anything noticed. Where nothing did, it publishes the case **with a
written reason**.

Those reasons are the research object. There are **868** of them, and nobody has
read them.

### Proof debt

We call what accumulates there **proof debt**: obligations automated checking
did not discharge, recorded and deferred rather than resolved. The term is used
in at least one other verification project, whose
[ledger](https://adacovex.readthedocs.io/en/latest/_sources/proof/16.1.0-ledger.md.txt)
tracks undischarged GNATprove obligations — and reports that most of its entries
were solver step-limit timeouts rather than genuine gaps. We find the same
pattern in a different prover.

The three epistemic codes in the codebook map onto it directly:

| Code | As debt |
|---|---|
| `ARGUMENT` | discharged by reasoning |
| `DEFLECTION` | paid by another mechanism |
| `ADMISSION` | incurred and recorded |

A recorded admission is **not** a defect. It is evidence about where automated
assurance ended and human judgement began.

---

## The thesis

> Across identity systems, deployed protocols and formal proofs alike, the
> cryptography is sound. The failure is always in what it was pointed at.

| Domain | The sound part | What it attests to |
|---|---|---|
| **Formal verification** *(this work)* | the proof machine-checks | possibly the wrong statement |
| ePassport ("Magic Passport") | the issuing state's signature is valid | a face matching two people |
| Capture-path attestation (TEE / WebAuthn) | frames signed inside an enclave | a path that may already be compromised |
| Cryptographic API misuse | AES and RSA are unbroken | code that uses them wrongly |

The other three are **cited parallels, not experiments** — see `PLAN.md` §7.

---

## What has been measured

All figures are reproducible from the scripts in `src/harness/`.

### Specification mutation — was a wrong definition noticed?

| Outcome | n | Share |
|---|---|---|
| witness (a counterexample caught it) | 9,726 | 41.1% |
| proof (a proof broke) | 5,740 | 24.3% |
| ill-formed (did not typecheck) | 4,464 | 18.9% |
| vector (a test vector caught it) | 3,426 | 14.5% |
| limit | 161 | 0.7% |
| **survived** | **124** | **0.5%** |
| same | 8 | 0.0% |
| **Total** | **23,649** | |

**All 124 survivors carry a written justification. Zero are unaccounted for.**

### Code mutation — survival depends heavily on what you change

| Kind | Mutants | Survived | Rate | |
|---|---|---|---|---|
| `type` | 1,546 | 569 | **36.8%** | highest |
| `guard` | 5,471 | 1,024 | **18.7%** | removes a wipe, barrier, fence or `volatile` |
| `opcode` | 7,866 | 1,287 | 16.4% | |
| `number` | 48,290 | 4,102 | 8.5% | |
| `check` | 1,472 | 118 | 8.0% | disables a refusal |
| `operator` | 17,107 | 595 | 3.5% | |
| `drop` | 1,457 | 3 | 0.2% | lowest |
| **Total** | **137,847** | **9,438** | **6.8%** | |

`guard` and `check` are the security-relevant kinds per `tools/mutate/README.md`.

### The justifications

| | |
|---|---|
| Written justifications | **868** (across 17 files, 14 notes) |
| Distinct argument shapes | **228** |
| Top 10 shapes cover | 41.6% of rows |
| Shapes appearing exactly once | **129** |
| Most common single argument | *"the proof does not go through: lean meets a limit…"* (88, 10.1%) |

**Pre-registered primary result:** the share of justifications that are an
*admission* that the checker could not decide, rather than an *argument* that the
mutation is harmless. First-pass estimate ≈ **12%** (106/868). To be reported
whatever it turns out to be.

One caveat that shapes the analysis: `000010-single-framework` supplies 380 of
868 justifications (44%), so results are reported per-note as well as pooled.

---

## What this is NOT

Stated plainly, because getting it wrong would be both incorrect and
discourteous:

- **Not a vulnerability hunt.** The corpus is internally consistent: its
  `mutate` check *fails* unless every unnoticed change is explained, and every
  one is. Nothing here is a bug report.
- **Not a claim that their proofs are wrong.** We classify the *kinds of
  argument* that get accepted, and how much of the verified surface rests on
  each.
- **Not an adjudication of cryptographic soundness.** Judging a lattice-security
  slack argument needs expertise beyond this project. The `checkability` axis in
  the codebook exists to keep claims inside what is defensible.
- **Not a reproduction of their checks.** Their records show a 48-core Xeon under
  Linux. We analyse published results.

---

## Layout

```
PLAN.md                     research design, RQs, risks, scope discipline
notes/codebook.md           frozen taxonomy for hand-coding (commit 3da6550e)
notes/archive-plan-crypto-misuse.md    superseded plan; findings still valid
notes/cv_review.md          (personal, gitignored)

src/harness/parse_mutants.py        parse all 224 mutation records
src/harness/join_survivors.py       join justifications to their mutations
src/harness/make_coding_sheet.py    generate the hand-coding sheets
src/bench/throughput_probe.py       local-model throughput (for RQ4)
scripts/fix_cv.py                   (personal tooling)
scripts/edit_cv_projects.py         (personal tooling)

results/processed/          CSVs, summaries, coding sheets
results/raw/                measured hardware figures
data/raw/crypto-notes/      the corpus (3.4 GB, gitignored, pinned by commit)
data/raw/papers/            source papers (gitignored, not ours to redistribute)
```

## After cloning: install the guard hook

Git does not track `.git/hooks/`, so install the pre-commit guard once per clone:

```bash
cp scripts/hooks/pre-commit .git/hooks/pre-commit && chmod +x .git/hooks/pre-commit
```

It refuses to commit personal material, the analysed corpus, source papers and
likely secrets. This repository is public, and such files are cheap to exclude
before a push and effectively impossible to remove after one.

## Reproducing

```bash
git clone --depth 1 https://github.com/anthropics/crypto-notes.git \
    data/raw/crypto-notes          # 3.4 GB

python src/harness/parse_mutants.py    --corpus data/raw/crypto-notes --out results/processed
python src/harness/join_survivors.py   --corpus data/raw/crypto-notes --out results/processed
python src/harness/make_coding_sheet.py --out results/processed
```

Python 3.10+, standard library only. On Windows the scripts set UTF-8 on stdout
themselves — the corpus is full of mathematical Unicode and `python -I` ignores
`PYTHONIOENCODING`.

---

## Status

**Done:** parser, join, taxonomy seed, codebook v1, coding sheets.

**Next:** resolve the `"not accepted: …"` ruling (codebook §A) against
`tools/lean/README.md`, re-freeze the codebook, then hand-code all 228 shapes.
Then a second coder on a random 15% and Cohen's κ per axis — below ~0.6 the
codebook is revised and recoded, and unreliable codes are not reported.

**After that:** RQ4 — whether a locally-run quantized model can reproduce the
human judgement. Hardware already characterised in
`results/raw/throughput_probe.json`; expected to be the weakest RQ, and a
negative result is still a result.

---

## Licensing

The corpus is dual-licensed MIT / CC0 by Anthropic; third-party material within
it keeps its own license. This repository's own code and analysis are
independent work and make no claim over the corpus. The corpus is not
redistributed here — it is fetched by commit.
