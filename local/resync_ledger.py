"""Rewrite rubric rows in the ledger from the grade.json the run now has.

A rubric run that was graded before the local render step carries a score of
0.0 that means "the verifier never saw a rendering", not "the work was worth
nothing". Re-grading fixes grade.json but not the ledger, and the ledger is what
the figures and the writeup read. This resyncs the two, and records where the
score came from so a later reader can tell a measured zero from an unmeasured
one.

Usage: python3 local/resync_ledger.py [--dry-run]
"""

from __future__ import annotations

import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
LEDGER = ROOT / "runs" / "ledger.jsonl"


def main() -> int:
    dry = "--dry-run" in sys.argv
    rows = [json.loads(line) for line in LEDGER.read_text(encoding="utf-8").splitlines() if line.strip()]
    changed = 0
    for row in rows:
        fam = (row.get("family") or row.get("grading") or "")
        if not fam.startswith("rubric"):
            continue
        path = ROOT / "runs" / row["run_id"] / "grade.json"
        if not path.is_file():
            continue
        try:
            grade = json.loads(path.read_text(encoding="utf-8"))
        except json.JSONDecodeError:
            continue
        reward = grade.get("reward")
        if reward is None:
            continue
        if row.get("score") != reward or row.get("score_source") != "grade.json":
            print(f"{row['run_id']}: {row.get('score')} -> {reward}")
            row["score"] = reward
            row["score_source"] = "grade.json"
            changed += 1
    # an aborted batch attempt can leave a second row for the same run; the
    # later row is the one that actually finished
    seen: dict[str, int] = {}
    for i, row in enumerate(rows):
        seen[row["run_id"]] = i
    kept = [r for i, r in enumerate(rows) if seen[r["run_id"]] == i]
    if len(kept) != len(rows):
        print(f"dropped {len(rows) - len(kept)} duplicate row(s)")
    rows = kept
    if dry:
        print(f"[dry-run] {changed} row(s) would change")
        return 0
    tmp = LEDGER.with_suffix(".jsonl.new")
    tmp.write_text("".join(json.dumps(r, ensure_ascii=False) + "\n" for r in rows), encoding="utf-8")
    tmp.replace(LEDGER)
    print(f"ledger: {len(rows)} rows, {changed} updated")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
