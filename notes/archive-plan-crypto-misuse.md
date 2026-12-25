# ARCHIVED PLAN — Local LLMs as Cryptographic Misuse Auditors

**Status:** superseded 2026-12-25 by the specification-gap audit in `PLAN.md`.
Kept because the findings and assets below remain valid and reusable.

---

## What it was

**"Local, quantized LLMs as cryptographic auditors: capability, specificity, and
the cost of quantization."** Four RQs:

1. **Capability** — can ≤8B 4-bit local models detect Python cryptographic API
   misuse? Baseline: CRYPTBARA (ASE 2025) = **95.43% F1** on PyCryptoBench using
   GPT-4o-mini + static dependency facts + CoT + **5× voting**.
2. **Specificity** — false-positive rate on *correct* code. The main novelty.
3. **Quantization cost** — FP16 → Q8 → Q4 → Q3, and whether recall and
   specificity degrade symmetrically.
4. **Detection vs. exploitation** — when a model flags weak crypto, can it
   exploit it? Tiered from Caesar up to AES.

Rule-based baselines (published): Bandit 37.7% · Semgrep 22.8% · Dlint 45.6% ·
Cryptolation 47.4% recall.

---

## Findings worth keeping

**The algorithm layer is closed.** Frontier models score ~0.98 exact match on
Caesar and **~0.00 on AES and RSA** (arXiv 2505.24621, 7 models, 4,509
ciphertext/plaintext pairs, 9 algorithms). A CoT study with o1, Gemini Thinking
and DeepSeek R1 found the same wall. Any paper proving local models cannot break
AES is unpublishable — the result is known in advance.

**PyCryptoBench was never released.** Footnote 1 of the published TSE 2024 paper
says the GitHub link "will be provided upon acceptance." It was accepted. No link
exists. (Paper archived at `data/raw/papers/Frantz2024-TSE-PyCryptoBench.pdf`.)

**Its negative controls are trivial anyway.** Per the paper: *"Each test case
Benign file only contains a language feature usage and does not contain any
cryptographic API misuse... no Module import"*, and *"all of the tools had 100%
Accuracy recorded"* on them. They test parsing, not judgement. **Correct
cryptography that a detector must recognise as correct exists in no public
benchmark, in any language.** That gap is still open and still worth filling.

**The real-world cliff** (Xia et al., ISSTA 2025, archived at
`data/raw/papers/Xia2025-ISSTA-CryptoMisuseLLM.pdf`): GPT-3.5, Gemini and
DeepSeek detect 85%, 79%, 81% on hand-crafted benchmarks but only **77%, 64%,
70%** on real code. Also: *"over half of the initial reports being false
positives."* Their stated limitations — *"our study primarily focuses on Java"*
and *"we focus on flagship versions from leading companies"* — leave Python and
small/quantized models open.

---

## Reusable assets

| Asset | Where | Still valid? |
|---|---|---|
| 18-rule crypto misuse taxonomy, grouped into 5 query categories | `data/processed/rules.json` | yes |
| Throughput probe + measured results | `src/bench/throughput_probe.py`, `results/raw/throughput_probe.json` | yes |
| Four-tier negative-control design (Tier 0 none → Tier 3 refactored) | `data/processed/rules.json` | yes, unbuilt |
| Source papers | `data/raw/papers/` | yes |

**Measured on this hardware (2026-12-14):** a ~5 GB VRAM cliff. `llama3.1:8b`
(4.9 GB) gets 903 tok/s prompt eval; `qwen3:8b` (5.2 GB) gets **4.3 tok/s** —
~200× collapse from spilling to CPU, 49.9 s/case vs 6.8 s/case.

**Methodological finding:** given a snippet containing three misuses (ECB mode,
hardcoded key, `random.randint` security token), all three local models reported
ECB and stopped. Open-ended "find the misuse" prompting **systematically
undercounts**; query per rule category instead.

---

## Why it was superseded

The `anthropics/crypto-notes` corpus (released 2026-12-22) offered a project with
the same thesis, a far smaller scope, data already in hand, and a first-mover
window measured in weeks. It was a sequencing decision, not a rejection: the
negative-control suite remains unbuilt and unclaimed by anyone.
