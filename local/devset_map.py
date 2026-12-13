"""List the dev set with its grading family and whether we can score it locally.

Local scoring routes (see local/run_batch.py):
    corrino    tests/**/harbor_adapter.py, grading=checks  -> grade_corrino.py
    rubric     tests/verify.py, grading=rubric             -> grade_rubric.py
    frontier   tests/evaluator/                            -> inside run_task.py
Anything else (a checks task whose verifier is only a container test.sh that
needs root and /grader) cannot be scored in this VM.
"""

from __future__ import annotations

import json
import pathlib
import sys
import tomllib

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
from run_batch import family  # noqa: E402  (same directory, script mode)

ROOT = pathlib.Path(__file__).resolve().parents[1]
TASKS = ROOT / "dataset" / "tasks"
LEDGER = ROOT / "runs" / "ledger.jsonl"


def scored() -> dict[str, float]:
    out: dict[str, float] = {}
    if not LEDGER.is_file():
        return out
    for line in LEDGER.read_text().splitlines():
        try:
            row = json.loads(line)
        except json.JSONDecodeError:
            continue
        if isinstance(row.get("score"), (int, float)):
            out[row["task"]] = float(row["score"])
    return out


def main() -> None:
    have = scored()
    rows = []
    for task in sorted(p for p in TASKS.iterdir() if p.is_dir()):
        meta = tomllib.loads((task / "task.toml").read_text()).get("metadata", {})
        grading = meta.get("grading", "checks")
        fam = family(task)  # the batch driver's own classifier
        rows.append((fam, task.name, grading, have.get(task.name)))
    for fam, name, grading, score in sorted(rows):
        mark = f"score {score:.3f}" if score is not None else "-"
        print(f"{fam:11s} {name:42s} {grading:13s} {mark}")
    print()
    for fam in ("corrino", "rubric", "frontier", "ungradeable"):
        sub = [r for r in rows if r[0] == fam]
        done = [r for r in sub if r[3] is not None]
        print(f"{fam:11s} {len(done)}/{len(sub)} scored, {len(sub) - len(done)} to go")


if __name__ == "__main__":
    main()
