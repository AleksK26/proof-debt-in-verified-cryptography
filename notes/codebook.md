# Codebook v1 — Classifying Survivor Justifications

**Corpus:** `anthropics/crypto-notes` @ `a9d52cd5` · **Unit:** one row of a `survivors*.txt` (n = 868)
**Status:** DRAFT — freeze before coding begins, then do not edit mid-pass
**Derived from:** all 228 distinct argument shapes in `results/processed/reason_shapes.csv`

---

## What is being coded

Each row records a mutation that the automated checks **did not refuse**, plus a
written reason it was accepted anyway. We are classifying **the reason**, not the
mutation, and not whether the cryptography is correct.

**We are not auditing whether their proofs are right.** We are measuring what
kinds of argument get accepted when an automated check cannot decide. A coder who
finds themselves judging cryptographic soundness has left the task.

---

## Three axes, coded independently

Code every row on all three. Axis 2 is the paper's headline measure.

### Axis 1 — Argument category (one of A–I, mutually exclusive)
### Axis 2 — Epistemic status (ARGUMENT / DEFLECTION / ADMISSION)
### Axis 3 — Checkability by us (HIGH / MEDIUM / NONE)

Plus one boolean flag: **HEDGED**.

---

## Axis 1 — Categories

Examples are quoted verbatim from the corpus. Counts are the frequency of the
leading shape in that category, not the category total.

### A. Proof incompleteness — the checker could not decide
The reason reports that Lean hit a limit, ran out of steps, or that no proof
exists. It makes **no claim** that the mutation is harmless.

> "the proof does not go through: lean meets a limit while…" (88)
> "undecided: the proof of <DECL> stops at a limit of lean" (18)
> "limit: the proof applies one lemma, whose hypothesis no longer fits, and lean runs out of steps" (4)
> "another number of tries; lean refuses the proof at a limit" (4)

**Include** anything whose operative clause is a tool limitation.
**Exclude** reasons that cite a limit *and* give an independent argument — code
those by the argument, and set `limit_mentioned = true`.

**Ambiguous — decision rule required.** `"not accepted: the index has no proof of
its bound"` (14) and `"not accepted: sigencode has no proof of its ranges"` (4):
it is unclear whether "not accepted" means the mutation was rejected from the run
or that no proof was available. **Resolve against `tools/lean/README.md` before
coding, record the ruling here, and apply it uniformly.** Until resolved, code as
A and flag `needs_ruling = true`.

### B. Refused by another mechanism
The change *was* caught — by `claims.lock`, by a named proof, or by another
check. It survived the mutation stage only.

> "a weaker statement, which <DECL> refuses" (40)
> "weakens the statement itself; <DECL> refuses the change" (12)
> "drops a clause of the statement itself; <DECL> refuses the change" (3)

**Include** only when a specific refusing mechanism is named.

### C. Logically stronger
The mutation makes the statement stronger, so its truth implies the original.

> "a stronger statement" (10)
> "the statement itself says less and stays true, so its consequences hold" (11)
> "another statement about these numbers, which also holds" (6)

### D. Semantically equivalent
The mutated code or definition computes the same thing.

> "same results: the further entry is not read, or is <NUM>" (32)
> "the same exponent for p ≡ <NUM> mod <NUM>" (11)
> "same bit length" (10) · "same quotient" (3)
> "the same function: only the low <NUM> bits are kept" (4)

### E. Unreachable — never evaluated
The mutated expression is on a path the program does not take, or supplies a
default nothing reads.

> "a default value for rounds that are not run" (26)
> "a default value for records that no map reads" (17)
> "a precondition, which the program never evaluates" (5)
> "a wider type, whose further values the program never makes" (5)

### F. Not read — irrelevant to the result
The mutated value exists and is reachable, but nothing downstream depends on it.

> "the inverses enter only with a list of corrupt parties, …" (50)
> "the weights do not depend on the inverses" (12)
> "a field that the program does not read" (6)
> "covered does not read this field of the call" (4)

**E vs F:** E is about *reachability* (the code never runs). F is about
*dependence* (it runs, but the result does not change). When both apply, prefer E.

### G. Outside the verified boundary
The mutation lands in a simulator, reduction, or other proof scaffolding rather
than in the scheme being verified.

> "it lies in a simulator or reduction, where a change can…" (51)
> "the simulator does not read the allowed corrupt sets" (4)

**Note for the discussion section:** this category is conceptually the most
interesting. A simulator is part of the security *argument*. "A change here does
not matter" is itself a claim about the proof's structure.

### H. Forced by the type system
The definition cannot be wrong in the mutated way, because its type constrains it.

> "the definition has to meet the laws of its type, and the…" (19)

### I. Mutation not semantically meaningful
The change did not produce a different program: a renamed unbound variable, code
that no longer compiles, a check that pins nothing.

> "the new name is not bound here, so the change renames a variable" (8)
> "the test program names the width and no longer compiles" (5)
> "a check itself says less, and nothing pins it" (7)

### Z. Unclassifiable
Use sparingly. Every Z must carry a note. If Z exceeds ~5%, the codebook needs
another category — revise and **recode from the start**.

---

## Axis 2 — Epistemic status (the headline measure)

| Code | Meaning | Categories |
|---|---|---|
| **ARGUMENT** | A positive claim that the mutation is harmless | C, D, E, F, G, H, I |
| **DEFLECTION** | Something else caught it; this check did not | B |
| **ADMISSION** | The checker could not decide; no claim made | A |

> **Pre-registered primary result:** the proportion of accepted justifications
> that are ADMISSION rather than ARGUMENT. First-pass estimate from shape
> frequencies is **~12%** (106 / 868). This number is to be reported whatever it
> turns out to be.

---

## Axis 3 — Checkability by us

| Code | Meaning | Typical |
|---|---|---|
| **HIGH** | Verifiable by inspection or arithmetic | D, I |
| **MEDIUM** | Verifiable with effort, no deep crypto expertise | C, E, F, H |
| **NONE** | Requires post-quantum / provable-security expertise, or nothing to check | A, G |

This axis is what keeps the paper's claims inside what an MSc project can
defend. **Report MEDIUM and HIGH; do not adjudicate NONE.**

---

## HEDGED flag

Set when the reason hedges rather than asserts. The corpus mostly asserts, which
makes hedges conspicuous:

> "the stronger statement **appears to be** true as well" (3)

Contrast: "a stronger statement" (10), stated flatly. Worth reporting as a
qualitative observation.

---

## Procedure

1. **Freeze this file.** Record the commit hash in the coding sheet.
2. Code `results/processed/coding_sheet.csv` — one row per justification.
3. **Second coder** independently codes a random 15% (n ≈ 130), seed recorded.
4. Compute **Cohen's κ per axis**. Report all three. Below κ ≈ 0.6, the codebook
   is not reliable: revise, re-freeze, recode. Do not report unreliable codes.
5. Resolve disagreements by discussion; log each resolution.
6. Only then compute the headline proportions.

**Do not** adjust categories while coding to make a row fit. Use Z and move on.

---

## Known limitations to state in the paper

- Reasons are terse and often presuppose context only the authors hold. Some
  rows are genuinely ambiguous to an outsider; Z and κ make that visible rather
  than hiding it.
- We classify the *stated* reason, which may not be the full reasoning.
- 129 of 228 shapes occur exactly once — a long tail of bespoke arguments that
  resists mechanical grouping and must be read individually.
- One note (`000010-single-framework`) supplies 380 of 868 justifications (44%).
  **Report per-note results as well as pooled**, or that note dominates the
  totals.
