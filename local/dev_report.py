#!/usr/bin/env python3
"""One table of the dev-set results, straight from the ledger.

The ledger is append-only and holds every attempt (pilot runs, failed runs,
re-grades), so this collapses it to one line per task: the best score, and for
ties the cheapest run. That is the aggregation the Pareto story needs — the
submission is ranked on performance *and* cost, so a run that bought the same
score with a third of the tokens is the better data point.

  python3 local/dev_report.py                 # table
  python3 local/dev_report.py --json out.json # same data for the figures
"""
from __future__ import annotations

import argparse
import json
from collections import defaultdict
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
LEDGER = ROOT / "runs" / "ledger.jsonl"


def rows() -> list[dict]:
    """Ledger rows, last-row-wins per run_id, minus rows flagged `excluded`.

    A row carrying `excluded` (e.g. a run that read the grader's criteria.json)
    is dropped from every statistic; the flag is written by appending a new row
    for the same run_id, never by editing history.
    """
    latest: dict[str, dict] = {}
    for line in LEDGER.read_text(encoding="utf-8").splitlines():
        if line.strip():
            r = json.loads(line)
            latest[r.get("run_id") or f"_anon{len(latest)}"] = r
    return [r for r in latest.values()
            if not (r.get("excluded") or r.get("contaminated"))]


def best_by_task(rs: list[dict]) -> dict[str, dict]:
    out: dict[str, dict] = {}
    for r in rs:
        if r.get("score") is None:
            continue
        task = r["task"]
        cost = (r.get("in_tokens") or 0) + (r.get("out_tokens") or 0)
        cur = out.get(task)
        if cur is None or (r["score"], -cost) > (cur["score"], -cur["tokens"]):
            out[task] = {
                "task": task,
                "run_id": r.get("run_id"),
                "family": r.get("family"),
                "score": r["score"],
                "valid": r.get("valid"),
                "tokens": cost,
                "in_tokens": r.get("in_tokens"),
                "out_tokens": r.get("out_tokens"),
                "calls": r.get("calls"),
                "wall_s": r.get("wall_s"),
                "exec_status": r.get("exec_status"),
            }
    return out


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--json", type=Path, default=None)
    a = ap.parse_args()

    rs = rows()
    best = best_by_task(rs)
    tried = {r["task"] for r in rs}
    print(f"{'task':44s} {'fam':11s} {'score':>7s} {'valid':>5s} {'Mtok':>7s} {'wall':>6s}")
    for t in sorted(best):
        b = best[t]
        v = b["valid"]
        print(
            f"{t:44s} {str(b['family'])[:11]:11s} {b['score']:7.3f} "
            f"{'—' if v is None else f'{float(v):.1f}':>5s} {b['tokens'] / 1e6:7.2f} "
            f"{(b['wall_s'] or 0) / 60:5.0f}m"
        )
    # candidates exist on disk but no numeric score (ungraded / verifier-only)
    uns = sorted(t for t in tried if t not in best)
    if uns:
        print("\nno numeric score: " + ", ".join(uns))
    if best:
        n = len(best)
        mean = sum(b["score"] for b in best.values()) / n
        mtok = sum(b["tokens"] for b in best.values()) / 1e6
        print(f"\n{n} task(s) scored | mean score {mean:.4f} | {mtok:.1f} Mtok total "
              f"| {mtok / n:.2f} Mtok/task | {(sum((b['wall_s'] or 0) for b in best.values())) / 3600:.1f} h wall")
        print(f"scored >=0.138: {sum(1 for b in best.values() if b['score'] >= 0.138)}/{n}")
    if a.json:
        a.json.write_text(json.dumps(
            {"tasks": sorted(best.values(), key=lambda b: b["task"]),
             "ungraded": uns}, indent=2) + "\n", encoding="utf-8")
        print(f"wrote {a.json}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
