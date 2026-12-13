#!/usr/bin/env python3
"""Grade a corrino-family PLE task locally, without Docker.

These tasks ship `tests/test.sh` -> `delivered_test.sh` -> `harbor_adapter.py`
-> the task's own grader under `tests/corrino/...`, with absolute paths
(`/tests`, `/filesystem`, `/logs/verifier`). The verifier normally runs in a
separate container; here those three paths are symlinked at the task's files and
the same scripts are executed in this VM, so the grade is the task's own.

    python3 local/grade_corrino.py --task cooling-water-flush-plan --run-id dev-1

Dev tooling only: never shipped, never reads the grader's scoring rules.
Exit 0 when a reward was written.
"""
from __future__ import annotations

import argparse
import json
import os
import shutil
import subprocess
import sys
import tomllib
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent


def link(path: Path, target: Path):
    if path.is_symlink() or path.is_file():
        path.unlink()
    elif path.exists():
        shutil.rmtree(path)
    path.symlink_to(target)


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--task", required=True)
    ap.add_argument("--run-id", required=True)
    ap.add_argument("--python", default=str(
        ROOT / "venv-grade" / "bin" / "python"
        if (ROOT / "venv-grade" / "bin" / "python").exists() else sys.executable),
        help="interpreter for the grader (needs the task's grading requirements)")
    ap.add_argument("--timeout", type=int, default=3600)
    a = ap.parse_args()

    task_dir = ROOT / "dataset" / "tasks" / a.task
    tests = task_dir / "tests"
    run_dir = ROOT / "runs" / a.run_id
    files = run_dir / "files"
    if not (tests / "harbor_adapter.py").is_file():
        print(json.dumps({"exec_status": "ERR_NO_ADAPTER",
                          "reason": f"{tests}/harbor_adapter.py missing"}))
        return 1
    cfg = json.loads((tests / "adapter_config.json").read_text())
    artifacts = tomllib.loads((task_dir / "task.toml").read_text()).get("artifacts", [])
    artifact = artifacts[0] if artifacts else cfg["candidate_paths"][0]
    local_artifact = files / artifact[len("/filesystem/"):]
    if not local_artifact.is_file():
        print(json.dumps({"exec_status": "ERR_NO_SUBMISSION",
                          "reason": f"no {artifact} in the run", "combined_score": 0.0}))
        return 1

    link(Path("/tests"), tests)
    link(Path("/filesystem"), files)
    logs = Path("/logs/verifier")
    if logs.exists():
        shutil.rmtree(logs)
    logs.mkdir(parents=True)

    env = dict(os.environ)
    env.pop("PYTHONPATH", None)
    cmd = [a.python, "-B", "/tests/harbor_adapter.py",
           "--config", "/tests/adapter_config.json", "--logs", "/logs/verifier"]
    p = subprocess.run(cmd, capture_output=True, text=True, timeout=a.timeout, env=env)
    (run_dir / "grade.stdout.txt").write_text(p.stdout)
    (run_dir / "grade.stderr.txt").write_text(p.stderr)
    metrics = {}
    if (logs / "metrics.json").is_file():
        metrics = json.loads((logs / "metrics.json").read_text())

    # the task's own final scoring rule, when it ships one
    if (tests / "paper_score.py").is_file() and metrics:
        score_cmd = [a.python, "-I", "-B", "/tests/paper_score.py", "score",
                     "--verifier", "/logs/verifier", "--submission", artifact,
                     "--grader-dir", "/tests"]
        sp = subprocess.run(score_cmd, capture_output=True, text=True,
                            timeout=a.timeout, env=env)
        apply_cmd = [a.python, "-I", "-B", "/tests/paper_score.py", "apply-native",
                     "--result", "/dev/stdin", "--verifier", "/logs/verifier"]
        # apply-native reads the score result from a file, so stage it
        staged = run_dir / "paper_score.json"
        staged.write_text(sp.stdout)
        apply_cmd[apply_cmd.index("/dev/stdin")] = str(staged)
        ap_ = subprocess.run(apply_cmd, capture_output=True, text=True,
                             timeout=a.timeout, env=env)
        (run_dir / "paper_score.log").write_text(sp.stderr + ap_.stderr)

    reward = None
    for name in ("reward.json", "reward.txt"):
        f = logs / name
        if f.is_file():
            raw = f.read_text().strip()
            try:
                reward = json.loads(raw) if raw.startswith("{") else float(raw)
            except ValueError:
                pass
            break
    out = {"exec_status": metrics.get("exec_status", "?"),
           "combined_score": metrics.get("combined_score"),
           "valid": metrics.get("valid"),
           "reward": reward,
           "score": reward if reward is not None else metrics.get("combined_score"),
           "adapter_exit": p.returncode,
           "notes": [n.name for n in logs.iterdir() if n.name.endswith(".txt")]}
    (run_dir / "grade.json").write_text(json.dumps({**metrics, **out}, indent=1))
    print(json.dumps(out))
    return 0 if reward is not None or metrics else 1


if __name__ == "__main__":
    raise SystemExit(main())
