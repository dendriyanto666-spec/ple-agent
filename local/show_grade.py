"""Print a run's rubric result: reward, item counts, and the items that failed.

Dev tooling only. Reads the grade.json a task's own verify.py wrote, so it knows
nothing about weights beyond what is in the file.
"""

from __future__ import annotations

import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent


def main() -> int:
    for run_id in sys.argv[1:]:
        path = ROOT / "runs" / run_id / "grade.json"
        if not path.is_file():
            print(f"{run_id}: no grade.json")
            continue
        d = json.loads(path.read_text(encoding="utf-8"))
        items = d.get("criteria") or d.get("grades") or d.get("items") or []
        passed = [i for i in items if i.get("passed")]
        failed = [i for i in items if i.get("passed") is False]
        print(f"== {run_id}")
        print(f"   reward={d.get('reward')} items={len(items)} passed={len(passed)} failed={len(failed)}")
        for i in failed:
            reason = (i.get("reason") or "").replace("\n", " ")[:150]
            print(f"   #{i.get('index')} score={i.get('score')} w={i.get('weight')} {reason}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
