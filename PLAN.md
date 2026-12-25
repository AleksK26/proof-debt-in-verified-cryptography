# Research Plan — Auditing the Specification Gap

**Target:** short/workshop paper, submission-grade from day one
**Corpus:** `anthropics/crypto-notes` @ `a9d52cd52f439085d5bcb306a8c318cd258878e9` (2026-12-22, "Initial release"), MIT / CC0 dual-licensed
**Last updated:** 2026-12-25

> Supersedes the earlier crypto-misuse plan. That work is archived in
> `notes/archive-plan-crypto-misuse.md`; the rule taxonomy in
> `data/processed/rules.json` and the throughput probe remain reusable.

---

## 1. The idea in one paragraph

Formal verification proves that code matches a specification. **It cannot prove
the specification is the right one.** This is the *specification gap*, and the
field knows it — the corpus states it plainly in `tools/README.md`:

> *"The Lean checks show what a theorem depends on but not whether its statement
> is the right one."*

What makes this corpus unusual is that it tries to measure that gap: it
deliberately corrupts its own Lean definitions and records whether anything
noticed. Where nothing did, it publishes the case **with a written reason**. No
other machine-checked cryptography corpus publishes this data.

Nobody has analysed it. It was released on 2026-12-22.

---

## 2. What is NOT being claimed

Stated first, because getting this wrong would make the paper both incorrect
and discourteous:

- **This is not a vulnerability hunt.** The corpus is internally consistent: its
  `mutate` check *fails* unless every unnoticed change is explained, and all 124
  surviving specification mutations carry an explanation. There are zero
  unexplained survivors.
- **We are not claiming their proofs are wrong.** We are auditing a
  *methodology*: what kinds of argument get accepted when an automated check
  cannot decide, and how much of the verified surface rests on them.
- **We cannot re-run their checks.** Their records show a 48-core Xeon under
  Linux with Python 3.11+. We analyse published results, and say so.

The contribution is **measurement and taxonomy**, not a bug report.

---

## 3. Research questions

### RQ1 — Taxonomy of accepted justifications
711 written justifications exist across 14 notes' `survivors.txt`. A regex first
pass classified only ~18%; the remaining **82% need a taxonomy built from the
data.** That hand-coding is the core qualitative work.

### RQ2 — Argument strength
Justifications are not equal. Early categories found:

| Category | n | Strength |
|---|---|---|
| `undecided: the proof ... stops at a limit of Lean` | 18 | **Not an argument** — an admission the checker could not decide |
| caught by another check (`claims.lock`) | 83 | Strong — a different mechanism caught it |
| mutation made the statement *stronger* | 17 | Strong — sound by construction |
| weakens a precondition, theorems still hold | 6 | Medium — needs checking |
| numeric slack argument | 1 | Medium — checkable arithmetic |
| unclassified | 586 | **To be determined** |

The headline measure: **what fraction of the verified surface rests on "the tool
could not decide" rather than on a mathematical argument?**

### RQ3 — Do survivors concentrate in security-critical definitions?
Surviving mutations observed include adversary guards replaced by `True`,
security-bound constants altered, and sign flips in probability bounds, e.g.:

```
Lc.guard         s.adv h c = false  ->  True       "allows more runs, and the theorems hold for them too"
Moulin.deltaQ    1 -> 2                            "loosens a term that others outweigh"
Moulin.seeds     + -> -                            "a stronger statement, which also holds"
```

Whether these cluster in guards, bounds and adversary preconditions — rather
than in incidental arithmetic — is directly measurable.

### RQ4 — Can a local model reproduce the human judgement?
Given a mutation plus its context, can a locally-run quantized model classify it
as benign / needs-review, agreeing with the corpus authors? Connects the audit
to the original local-LLM question and uses hardware already measured
(`results/raw/throughput_probe.json`).

**Honest framing:** expected to be the weakest RQ. If agreement is poor, report
that — "local models cannot yet adjudicate specification mutations" is a
legitimate negative result.

---

## 4. Code-mutation side (secondary)

Separate from the Lean data, 137,847 **code** mutants were run, 9,438 surviving
(6.8%). Survival is strongly kind-dependent:

| kind | mutants | survived | rate | |
|---|---|---|---|---|
| `type` | 1,546 | 569 | **36.8%** | highest |
| `guard` | 5,471 | 1,024 | **18.7%** | removes a wipe, barrier, fence or `volatile` |
| `opcode` | 7,866 | 1,287 | 16.4% | |
| `check` | 1,472 | 118 | 8.0% | disables a refusal |
| `number` | 48,290 | 4,102 | 8.5% | |
| `operator` | 17,107 | 595 | 3.5% | |
| `drop` | 1,457 | 3 | 0.2% | lowest |

`guard` and `check` are the security-relevant kinds per `tools/mutate/README.md`.
A `guard` survival rate of 18.7% means ~1,000 cases where a barrier or wipe was
removed and the tests did not notice — each, again, carrying a written reason.

---

## 5. Build plan

| Step | Artifact | Status |
|---|---|---|
| 1 | `src/harness/parse_mutants.py` — parse all 224 records | **done** |
| 2 | Tidy CSVs + `summary.json` | **done** |
| 3 | `src/harness/parse_survivors.py` — join justifications to mutations | next |
| 4 | Taxonomy codebook + hand-coding of 711 justifications | core work |
| 5 | Second coder + inter-rater agreement (Cohen's κ) | required for rigor |
| 6 | `src/harness/llm_adjudicate.py` — RQ4, local models | after 4 |
| 7 | Figures + paper | last |

**Rigor commitments** (unchanged): fixed seeds; frozen codebook before coding;
inter-rater agreement reported; full artifact release; every claim traceable to
the pinned corpus commit.

---

## 6. Known risks

- **Taxonomy is subjective.** Mitigate with a frozen codebook, a second coder,
  and reported κ. Without agreement figures this is an opinion piece.
- **Deep arguments need real expertise.** Judging a lattice-security slack
  argument is beyond an MSc scope. Scope the claims to what is defensible:
  counting, classifying, and the "undecided" fraction. Do not adjudicate
  cryptographic soundness.
- **Corpus may be updated.** Pin the commit. Re-run and diff if it moves.
- **Timeliness decays.** Released 2026-12-22; the first-mover advantage is weeks,
  not months.
- **Encoding.** Records contain mathematical Unicode. Always read/write UTF-8
  and set `PYTHONIOENCODING=utf-8` on Windows consoles.

---

## 7. Parallel instances — cite, do not build

The same structure appears in three domains. Naming them strengthens this
paper's framing at zero scope cost; **building any of them belongs to Paper 2.**

| Domain | The sound part | What it attests to |
|---|---|---|
| Formal verification *(this paper)* | the proof machine-checks | possibly the wrong statement |
| ePassport / Magic Passport | the issuing state's signature is valid | a face matching two people |
| Capture-path attestation (TEE/WebAuthn) | frames signed inside an enclave | a capture path that may already be compromised |
| Cryptographic API misuse | AES and RSA are unbroken | code that uses them wrongly |

Each belongs in the introduction or discussion as a **cited parallel**, not as an
experiment.

### Why capture-path cannot merge into this paper

Shared thesis, nothing else: different data (video streams and browser APIs vs
711 text justifications already on disk), different method (attack injection and
detection measurement vs qualitative coding), different discipline (systems
security vs verification theory). One paper needs one method and one dataset.

### Why it is the natural Paper 2

It **inherits this paper's method**. The W3C/Qualcomm proposal signs camera
frames inside a TEE. Asking the specification-gap question of that design —
*what statement is actually being certified, and what would a proof of "this
frame came from a real camera" rest on?* — is the same research question in a new
domain. That is a research programme, not scope creep.

---

## 8. Deferred

- Local LLM cryptographic misuse detection (previous plan) — assets kept in `notes/archive-plan-crypto-misuse.md`
- Identity / capture-path integrity — researched, see §7; Paper 2
- Face rendering, PAD/MAD, LLM persona imitation — Paper 3+

**Scope discipline:** this project's value depends on being *finishable* — 711
items, finite, countable. Additions have been proposed repeatedly and each was
individually reasonable; collectively they are the main risk to completion.
Record new directions in §7 or §8. Do not add them to the RQs.
