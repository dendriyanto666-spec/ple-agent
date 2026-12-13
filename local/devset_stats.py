"""Print the dev-set numbers the writeup quotes, straight from the ledger.

The writeup is 2,000 words of claims about the pilot runs; every one of them has
to be recomputable here. This prints the aggregates so the prose can be checked
against them (and corrected when a new run lands).
"""

from __future__ import annotations

import json
import pathlib
import statistics

ROOT = pathlib.Path(__file__).resolve().parents[1]
LEDGER = ROOT / "runs" / "ledger.jsonl"


def main() -> None:
    rows = [json.loads(l) for l in LEDGER.read_text().splitlines() if l.strip()]
    bad = [r for r in rows if r.get("contaminated")]
    rows = [r for r in rows if not r.get("contaminated")]
    scored = [r for r in rows if isinstance(r.get("score"), (int, float))]
    graded_tasks = {r["task"] for r in scored}
    print(f"ledger rows            {len(rows)}")
    if bad:
        print("excluded (contaminated) " + ", ".join(r["run_id"] for r in bad))
    print(f"rows with a score      {len(scored)}")
    print(f"distinct tasks scored  {len(graded_tasks)}")

    pil = [r for r in rows if str(r.get("run_id", "")).startswith("pilot")]
    print("\npilot runs (same task: fire-test-validation-memo)")
    for r in pil:
        print(f"  {r['run_id']:10s} score={r.get('score')!s:20s} "
              f"in={r.get('in_tokens'):,} out={r.get('out_tokens'):,} "
              f"calls={r.get('calls')} wall={r.get('wall_s')}s")

    dev = [r for r in scored if not str(r.get("run_id", "")).startswith("pilot")]
    if dev:
        vals = sorted(r["score"] for r in dev)
        print(f"\ndev runs with a score  {len(dev)}")
        print(f"  min {vals[0]:.4f}  median {statistics.median(vals):.4f}  max {vals[-1]:.4f}")
        print(f"  mean {sum(vals) / len(vals):.4f}")
        zeros = [r for r in dev if r["score"] == 0]
        print(f"  at zero: {len(zeros)} -> {[r['task'] for r in zeros]}")
        print(f"  above 0.138: {sum(1 for v in vals if v > 0.138)}")
        top = sorted(dev, key=lambda r: -r["score"])[:3]
        print("  top three: " + ", ".join(f"{r['task']} {r['score']:.3f}" for r in top))
        dev_in = sum(r.get("in_tokens") or 0 for r in dev)
        print(f"  dev input tokens {dev_in:,} ({dev_in / len(dev) / 1e6:.2f} M a run)")

    tok = sum((r.get("in_tokens") or 0) + (r.get("out_tokens") or 0) for r in rows)
    print(f"\ntotal tokens in ledger {tok:,}")


if __name__ == "__main__":
    main()
