#!/usr/bin/env python3
"""One-line-per-run summary from runs/<id>/record.json + grade.json.

Dev tooling. Usage: python3 local/summarize_runs.py [run-id ...]
"""
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
RUNS = ROOT / "runs"


def load(p):
    try:
        return json.loads(p.read_text())
    except (OSError, ValueError):
        return None


def main(argv):
    ids = argv or sorted(d.name for d in RUNS.iterdir() if d.is_dir())
    for rid in ids:
        d = RUNS / rid
        r = load(d / "record.json")
        if not r:
            continue
        g = load(d / "grade.json")
        line = f"{rid:12s} {r.get('task','?'):28s} status={r.get('status')} calls={r.get('calls')} " \
               f"in={r.get('prompt_tokens',0)/1e6:.2f}M out={r.get('completion_tokens',0)/1e3:.0f}k " \
               f"wall={r.get('wall_seconds',0)/60:.0f}min"
        if g:
            fails = [(i, x) for i, x in enumerate(g["grades"]) if not x["passed"]]
            line += (f" | score={g.get('combined_score'):.3f} pts={g.get('weighted_points')}"
                     f"/{g.get('possible_weighted_points')} passed={len(g['grades'])-len(fails)}/{len(g['grades'])}"
                     f" lost={sum(x.get('weight',0) for _,x in fails):.0f}")
        else:
            m = load(d / "bench" / "metrics.json")
            if m:
                line += f" | score={m.get('combined_score')}"
        print(line)
        if g:
            for i, x in fails:
                print(f"      #{i} w{x.get('weight',0):.0f} {x.get('reason','')[:100]}")


if __name__ == "__main__":
    main(sys.argv[1:])
