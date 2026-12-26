# Paper

LaTeX source for *Auditing the Specification Gap: What Is Accepted When a Proof
Checker Cannot Decide*.

```
main.tex            preamble, metadata, abstract, \input order
sections/*.tex      one file per section
tables/*.tex        GENERATED - do not edit by hand
refs.bib            bibliography, with verification markers
```

---

## Template

`acmart` with the `sigconf` option, which Overleaf provides as a standard
template.

**Why this one.** The two papers this work builds on are ACM venues (ISSTA 2025,
ASE 2025), and ISSTA, ASE, FSE, ICSE and TOSEM all use `acmart` — so the likely
targets need no reformatting. The section files avoid class-specific markup, so
switching venue is mostly a preamble change:

| Venue | Class |
|---|---|
| IACR Communications in Cryptology | `iacrcc` |
| USENIX Security | `article` + `usenix2019_v3.sty` |
| IEEE S&P | `IEEEtran` (`conference`) |

`nonacm` is set, which suppresses the copyright block — correct for a preprint or
arXiv. Remove it and add the venue's rights block on acceptance. For
double-blind submission add `anonymous` to the class options.

---

## Getting it into Overleaf

**Option A — GitHub sync (best once the repo is pushed).** Push this repository
to GitHub, then in Overleaf: *New Project → Import from GitHub*. Set the main
document to `paper/main.tex` in *Menu → Main document*. Re-sync after each
analysis re-run so regenerated tables flow through.

**Option B — zip upload.** Zip the `paper/` directory and use *New Project →
Upload Project*. Simplest, but you must re-upload whenever tables change.

**Option C — blank project.** Create a blank project, then upload `main.tex`,
`refs.bib`, and the `sections/` and `tables/` folders, preserving structure.

Compiler: **pdfLaTeX**. Nothing here needs XeLaTeX or LuaLaTeX.

### Building locally instead

There is no LaTeX toolchain on this machine. To build offline, install MiKTeX
(Windows) or TeX Live, then:

```bash
cd paper
latexmk -pdf main.tex      # runs pdflatex/bibtex to convergence
```

---

## Regenerating the tables

Every table is generated from the analysis outputs. Never edit `tables/*.tex`.

```bash
python src/harness/parse_mutants.py    --corpus data/raw/crypto-notes --out results/processed
python src/harness/join_survivors.py   --corpus data/raw/crypto-notes --out results/processed
python src/harness/make_tables.py      --results results/processed    --out paper/tables
```

This exists so the results section cannot drift from the data. Hand-transcribed
numbers are the error reviewers find and authors miss.

---

## Before submitting

1. **No `\TODO` left.** They render in red. To confirm none survive, set
   `\todoonfalse` in `main.tex` and check nothing silently vanishes that should
   have been written.
2. **No `[UNVERIFIED]` left in `refs.bib`.** Several entries were assembled from
   search results, not primary sources. Authors, pages, venues and years must be
   confirmed. Two entries are marked `[VERIFIED]` because the PDFs were read
   directly; the rest are not.
3. **Fill the gaps in `02-background` and `08-related`** — vacuity detection,
   specification validation, mutation-testing foundations, and the verified
   cryptography projects (HACL\*, Fiat-Crypto, EverCrypt, Jasmin). These are
   listed at the bottom of `refs.bib`.
4. **Coding pass complete**, with Cohen's $\kappa$ per axis reported. Below
   $\kappa \approx 0.6$, revise the codebook, re-freeze and recode; do not report
   unreliable codes.
5. **Replace the repository URL** in the data-availability statement.
6. **Re-check the corpus commit.** All claims are pinned to `a9d52cd5`; if the
   corpus has moved, re-run and diff before citing anything.

---

## Framing, which the paper must not get wrong

The corpus is internally consistent: its `mutate` check fails unless every
unnoticed change is explained, and every one is. This paper is **not** a
vulnerability report and makes **no** claim that any proof in the corpus is
incorrect. It measures what kinds of argument are accepted when automated
checking cannot decide.

The `checkability` axis exists to keep claims inside what is defensible.
Arguments coded `NONE` require provable-security expertise and are **not**
adjudicated.

Getting this wrong would be both factually incorrect and unfair to a project
that is being studied only because it published its own negative results.
