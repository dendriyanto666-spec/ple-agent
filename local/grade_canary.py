#!/usr/bin/env python3
"""Grade the task's canary solution to prove the local grading path works.

Dev-only sanity check of local/run_task.py's grade() wiring. Never shipped.
"""
import json, sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import run_task

ROOT = Path(__file__).resolve().parent.parent
task = "data-hall-mep-routing"
tdir = ROOT / "dataset" / "tasks" / task
run_dir = ROOT / "runs" / "canary-grade"
run_dir.mkdir(parents=True, exist_ok=True)
(run_dir / "workdir" / "output").mkdir(parents=True, exist_ok=True)
(run_dir / "workdir" / "output" / "solution.py").write_bytes(
    (tdir / "tests" / "canary" / "solution.py").read_bytes())
m = run_task.grade(tdir, run_dir, ROOT / "venv-ifc" / "bin" / "python",
                   run_dir / "workdir" / "output" / "solution.py")
print(json.dumps(m, indent=2)[:4000])
