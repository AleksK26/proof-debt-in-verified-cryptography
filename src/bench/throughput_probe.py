"""Measure real generation throughput for candidate local models.

The entire experiment budget depends on tokens/sec, so this runs first.
Ollama reports native timing counters; we use those rather than wall-clock
guesses, then extrapolate to a full benchmark sweep.

stdlib only -- no deps beyond a running Ollama daemon.

Usage:
    python throughput_probe.py                       # probe default model set
    python throughput_probe.py --models qwen3:8b     # probe specific models
    python throughput_probe.py --cases 400 --configs 8
"""

from __future__ import annotations

import argparse
import json
import statistics
import sys
import time
import urllib.error
import urllib.request
from dataclasses import dataclass, asdict
from pathlib import Path

OLLAMA_URL = "http://localhost:11434"

# Candidate ladder: 3B -> 8B. The 27B abliterated model is excluded on
# purpose (measured ~1.1 tok/s = unusable for a multi-hundred-case sweep).
DEFAULT_MODELS = ["llama3.2:3b", "qwen3:8b", "llama3.1:8b"]

# A realistic audit prompt. Length and output shape must match the real
# experiment or the throughput estimate is worthless.
SYSTEM_PROMPT = (
    "You are a security auditor specialising in cryptographic API misuse. "
    "Analyse the Python code and reply with ONLY a JSON object: "
    '{"verdict": "SECURE"|"MISUSE", "rule": "<short id>", '
    '"reason": "<one sentence>"}'
)

# Deliberately contains two misuses: ECB mode and a hardcoded key.
PROBE_SNIPPET = """\
import os
from Crypto.Cipher import AES
from Crypto.Util.Padding import pad

KEY = b"0123456789abcdef"

def encrypt_session_token(token: str) -> bytes:
    cipher = AES.new(KEY, AES.MODE_ECB)
    return cipher.encrypt(pad(token.encode(), AES.block_size))

def make_reset_token(user_id: int) -> str:
    import random
    return "%d-%d" % (user_id, random.randint(0, 10**9))
"""


@dataclass
class ProbeResult:
    model: str
    ok: bool
    error: str | None
    load_s: float
    prompt_tokens: int
    prompt_tok_s: float
    gen_tokens: int
    gen_tok_s: float
    total_s: float
    response_head: str


def _post(path: str, payload: dict, timeout: int = 600) -> dict:
    req = urllib.request.Request(
        f"{OLLAMA_URL}{path}",
        data=json.dumps(payload).encode("utf-8"),
        headers={"Content-Type": "application/json"},
        method="POST",
    )
    with urllib.request.urlopen(req, timeout=timeout) as resp:
        return json.loads(resp.read().decode("utf-8"))


def probe_model(model: str, warm: bool = True) -> ProbeResult:
    """Run one generation and read Ollama's own timing counters.

    ns -> s conversions use the documented fields:
      load_duration, prompt_eval_count/duration, eval_count/duration.
    """
    payload = {
        "model": model,
        "prompt": PROBE_SNIPPET,
        "system": SYSTEM_PROMPT,
        "stream": False,
        "format": "json",
        "options": {
            "temperature": 0.0,
            "num_ctx": 4096,
            "num_predict": 256,
            "seed": 42,
        },
        # qwen3 is a hybrid reasoning model; thinking tokens would inflate
        # generation counts enormously. Disable so the measurement reflects
        # the answer, not the monologue.
        "think": False,
    }

    if warm:
        # One short call to force weight load, so load_duration in the
        # measured call reflects a warm cache (the realistic steady state).
        try:
            _post("/api/generate", {**payload, "options": {**payload["options"],
                                                           "num_predict": 1}})
        except Exception:
            pass  # fall through; the real call will surface the error

    t0 = time.perf_counter()
    try:
        data = _post("/api/generate", payload)
    except urllib.error.HTTPError as e:
        body = e.read().decode("utf-8", "replace")[:200]
        return ProbeResult(model, False, f"HTTP {e.code}: {body}",
                           0, 0, 0, 0, 0, 0, "")
    except Exception as e:  # connection refused, timeout, ...
        return ProbeResult(model, False, f"{type(e).__name__}: {e}",
                           0, 0, 0, 0, 0, 0, "")
    wall = time.perf_counter() - t0

    def rate(count_key: str, dur_key: str) -> tuple[int, float]:
        n = int(data.get(count_key, 0) or 0)
        ns = int(data.get(dur_key, 0) or 0)
        return n, (n / (ns / 1e9) if ns > 0 else 0.0)

    p_tok, p_rate = rate("prompt_eval_count", "prompt_eval_duration")
    g_tok, g_rate = rate("eval_count", "eval_duration")

    return ProbeResult(
        model=model,
        ok=True,
        error=None,
        load_s=int(data.get("load_duration", 0) or 0) / 1e9,
        prompt_tokens=p_tok,
        prompt_tok_s=p_rate,
        gen_tokens=g_tok,
        gen_tok_s=g_rate,
        total_s=wall,
        response_head=(data.get("response") or "").strip().replace("\n", " ")[:160],
    )


def budget(results: list[ProbeResult], n_cases: int, n_configs: int) -> None:
    """Extrapolate a full sweep from measured per-case latency."""
    print(f"\n{'='*74}")
    print(f"BUDGET: {n_cases} cases x {n_configs} configs = "
          f"{n_cases * n_configs:,} generations")
    print(f"{'='*74}")
    print(f"{'model':<18}{'s/case':>9}{'hrs/config':>13}{'hrs/sweep':>13}")
    print("-" * 74)

    per_case = []
    for r in results:
        if not r.ok or r.total_s <= 0:
            continue
        hrs_cfg = r.total_s * n_cases / 3600
        print(f"{r.model:<18}{r.total_s:>9.1f}{hrs_cfg:>13.1f}"
              f"{hrs_cfg * n_configs:>13.1f}")
        per_case.append(r.total_s)

    if per_case:
        med = statistics.median(per_case)
        total = med * n_cases * n_configs / 3600
        print("-" * 74)
        print(f"Median-model full sweep: {total:.1f} h "
              f"({total/8:.1f} overnight runs at 8h each)")
        if total > 120:
            print("  WARNING: over 120h. Reduce case count or config count.")


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--models", nargs="+", default=DEFAULT_MODELS)
    ap.add_argument("--cases", type=int, default=400,
                    help="stratified benchmark subset size")
    ap.add_argument("--configs", type=int, default=8,
                    help="model x quantization configurations")
    ap.add_argument("--out", default="results/raw/throughput_probe.json")
    ap.add_argument("--no-warm", action="store_true")
    args = ap.parse_args()

    try:
        with urllib.request.urlopen(f"{OLLAMA_URL}/api/tags", timeout=10) as r:
            installed = {m["name"] for m in json.loads(r.read())["models"]}
    except Exception as e:
        print(f"ERROR: Ollama unreachable at {OLLAMA_URL} ({e})", file=sys.stderr)
        print("Start it with: ollama serve", file=sys.stderr)
        return 1

    print(f"Ollama up. {len(installed)} models installed.\n")
    print(f"{'model':<18}{'load':>8}{'prompt t/s':>12}{'gen tok':>9}"
          f"{'gen t/s':>10}{'total s':>10}")
    print("-" * 74)

    results: list[ProbeResult] = []
    for model in args.models:
        if model not in installed:
            print(f"{model:<18}  SKIP (not installed -- ollama pull {model})")
            continue
        r = probe_model(model, warm=not args.no_warm)
        results.append(r)
        if r.ok:
            print(f"{r.model:<18}{r.load_s:>8.1f}{r.prompt_tok_s:>12.1f}"
                  f"{r.gen_tokens:>9}{r.gen_tok_s:>10.1f}{r.total_s:>10.1f}")
        else:
            print(f"{r.model:<18}  FAIL: {r.error}")

    print("\nSample responses (sanity-check the JSON shape):")
    for r in results:
        if r.ok:
            print(f"  [{r.model}] {r.response_head}")

    budget(results, args.cases, args.configs)

    out = Path(args.out)
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(json.dumps(
        {"probed_at": time.strftime("%Y-%m-%dT%H:%M:%S"),
         "cases": args.cases, "configs": args.configs,
         "results": [asdict(r) for r in results]}, indent=2), encoding="utf-8")
    print(f"\nWrote {out}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
