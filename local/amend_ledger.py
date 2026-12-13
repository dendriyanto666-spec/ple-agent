#!/usr/bin/env python3
"""Append a corrected ledger row for a run that was graded again.

A re-grade (e.g. `local/grade_corrino.py --python venv-ifc/bin/python` after the
first attempt died on a missing import) rewrites `runs/<run>/grade.json` but not
`runs/ledger.jsonl`. The ledger is append-only, so this adds a new row for the
same run id carrying the fresh score and `regrade: true`; readers that take the
last or the best row per (task, run) both see the corrected number.

  python3 local/amend_ledger.py --task roof-deck-design --run-id dev8-roof-deck-design
"""
from __future__ import annotations

import argparse
import json
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
LEDGER = ROOT / "runs" / "ledger.jsonl"


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--task", required=True)
    ap.add_argument("--run-id", required=True)
    a = ap.parse_args()

    run = ROOT / "runs" / a.run_id
    grade = json.loads((run / "grade.json").read_text(encoding="utf-8"))
    rows = [json.loads(l) for l in LEDGER.read_text(encoding="utf-8").splitlines() if l.strip()]
    prev = [r for r in rows if r.get("run_id") == a.run_id and r.get("task") == a.task]
    if not prev:
        print(f"no ledger row for {a.run_id} / {a.task}")
        return 2
    row = dict(prev[-1])
    score = grade.get("score", grade.get("reward", grade.get("combined_score")))
    row.update(
        score=score,
        valid=grade.get("valid", grade.get("valid_fraction")),
        exec_status=grade.get("exec_status", row.get("exec_status")),
        regrade=True,
        at=time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
    )
    if grade.get("combined_score") is not None:
        row["combined_score"] = grade["combined_score"]
    with LEDGER.open("a", encoding="utf-8") as fh:
        fh.write(json.dumps(row) + "\n")
    print(f"{a.task}: {prev[-1].get('score')} -> {score} (valid {prev[-1].get('valid')} -> {row['valid']})")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
