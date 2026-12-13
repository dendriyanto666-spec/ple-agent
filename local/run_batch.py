#!/usr/bin/env python3
"""Run a batch of dev tasks sequentially, grade each, append to the ledger.

One task at a time: the VM has ~2.5 GB free and the serve.py child is the only
heavy process. Each run is written under runs/<prefix>-<task>/ by
local/run_task.py; grading picks the right adapter from the task's tests/:

    tests/evaluator/      frontier_eval  (graded inside run_task.py)
    tests/harbor_adapter  corrino        (local/grade_corrino.py)
    tests/verify.py       rubric judge   (local/grade_rubric.py)

    python3 local/run_batch.py --prefix dev1 --time-sec 2400 \
        cooling-water-flush-plan division-26-specifications

Ledger: runs/ledger.jsonl, one line per (run, task). Re-running a batch skips a
task whose ledger line has a numeric score unless --force is given.
"""
from __future__ import annotations

import argparse
import json
import subprocess
import sys
import time
import tomllib
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
TASKS = ROOT / "dataset" / "tasks"
LEDGER = ROOT / "runs" / "ledger.jsonl"


def family(task_dir: Path) -> str:
    t = task_dir / "tests"
    # the adapter is not always at tests/ root — checks-judge tasks keep it
    # under tests/grading/, and a rubric task never has one
    if (t / "harbor_adapter.py").is_file() or list(t.rglob("harbor_adapter.py")):
        return "corrino"
    verify = t / "verify.py"
    if verify.is_file() and "/grader" in verify.read_text(errors="replace"):
        # the verifier lives in the task image: /grader plus a /grader/runtime
        # judge venv, neither of which exists here and neither of which we can
        # fabricate without root. Running it only yields a false no-submission.
        return "verifier-only"
    if (t / "evaluator").is_dir():
        # these also ship a test.sh, but their real scorer is the evaluator that
        # run_task.py already runs inline; sending them to corrino is a no-op.
        return "frontier"
    if grading_of(task_dir).startswith("checks"):
        return "corrino" if (t / "test.sh").is_file() else "frontier"
    if verify.is_file():
        return "rubric"
    return "unknown"


def grading_of(task_dir: Path) -> str:
    try:
        return tomllib.loads((task_dir / "task.toml").read_text()).get(
            "metadata", {}).get("grading", "checks")
    except (OSError, tomllib.TOMLDecodeError):
        return "checks"


def ledger_rows():
    rows = {}
    if LEDGER.exists():
        for line in LEDGER.read_text().splitlines():
            try:
                r = json.loads(line)
            except ValueError:
                continue
            rows[r.get("task", "")] = r
    return rows


def append(row):
    LEDGER.parent.mkdir(parents=True, exist_ok=True)
    with LEDGER.open("a") as f:
        f.write(json.dumps(row) + "\n")


def run(cmd, timeout):
    return subprocess.run(cmd, capture_output=True, text=True, timeout=timeout)


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("tasks", nargs="+")
    ap.add_argument("--prefix", default="dev1")
    ap.add_argument("--time-sec", type=int, default=2400)
    ap.add_argument("--force", action="store_true")
    ap.add_argument("--skip-agent", action="store_true",
                    help="only re-grade runs that already exist")
    a = ap.parse_args()

    done = {k: v for k, v in ledger_rows().items() if v.get("score") is not None}
    for task in a.tasks:
        task_dir = TASKS / task
        if not task_dir.is_dir():
            print(f"[batch] {task}: no such task dir", flush=True)
            continue
        rid = f"{a.prefix}-{task}"
        if task in done and not a.force:
            print(f"[batch] {task}: already scored {done[task]['score']}, skipping", flush=True)
            continue
        started = time.time()
        if not a.skip_agent:
            print(f"[batch] {task}: agent run {rid} ({a.time_sec}s budget)", flush=True)
            p = run([sys.executable, str(ROOT / "local" / "run_task.py"),
                     "--task", task, "--run-id", rid, "--time-sec", str(a.time_sec)],
                    timeout=a.time_sec + 900)
            if p.returncode != 0:
                print(f"[batch] {task}: runner exit {p.returncode}\n{p.stderr[-1500:]}", flush=True)
        fam = family(task_dir)
        grade_cmd = None
        if fam == "corrino":
            # venv-ifc, not venv-grade: the corrino graders import shapely,
            # openpyxl, pandas, which only venv-ifc carries here. Grading with
            # venv-grade silently turns those tasks into "package did not parse"
            # (valid 0, score 0) that look like agent failures.
            grade_cmd = [sys.executable, str(ROOT / "local" / "grade_corrino.py"),
                         "--task", task, "--run-id", rid,
                         "--python", str(ROOT / "venv-ifc" / "bin" / "python")]
        elif fam == "rubric":
            # a rubric task that asks for a Word document is scored on the
            # *renderings* of it, which the container's shutdown step makes; the
            # local renderer stages the parts that need no app container
            r = run([sys.executable, str(ROOT / "local" / "render_deliverables.py"),
                     "--task", task, "--run-id", rid], timeout=900)
            if r.returncode != 0:
                print(f"[batch] {task}: render exit {r.returncode} {r.stderr[-500:]}", flush=True)
            print(f"[batch] {task}: {r.stdout.strip()}", flush=True)
            grade_cmd = [sys.executable, str(ROOT / "local" / "grade_rubric.py"),
                         "--task", task, "--run-id", rid]
        elif fam == "verifier-only":
            print(f"[batch] {task}: no local grader (verifier image only); "
                  "artifacts exported, score left unset", flush=True)
        if grade_cmd:
            print(f"[batch] {task}: grading via {fam}", flush=True)
            g = run(grade_cmd, timeout=5400)
            if g.returncode != 0:
                print(f"[batch] {task}: grade exit {g.returncode} {g.stderr[-800:]}", flush=True)

        rec = {}
        rp = ROOT / "runs" / rid / "record.json"
        if rp.is_file():
            rec = json.loads(rp.read_text())
        score = rec.get("score")
        metrics = rec.get("metrics") or {}
        # the paper's own re-score wins when the task ships one: grade.json's
        # combined_score is the client grader's internal rule, a different number
        pp = ROOT / "runs" / rid / "paper_score.json"
        if pp.is_file():
            try:
                ps = json.loads(pp.read_text())
                if ps.get("reward") is not None:
                    score = ps["reward"]
                    metrics = {**metrics, "exec_status": rec.get("status"),
                               "grader_reward": ps.get("grader_reward")}
            except ValueError:
                pass
        gp = ROOT / "runs" / rid / "grade.json"
        if gp.is_file():
            try:
                g = json.loads(gp.read_text())
                # reward is the paper's score for a rubric task; combined_score is
                # the client grader's internal rule and is a different number
                score = g.get("reward", g.get("combined_score", score))
                metrics = {**metrics, "exec_status": g.get("exec_status"),
                           "valid": g.get("valid")}
            except ValueError:
                pass
        row = {"task": task, "run_id": rid, "family": fam, "grading": grading_of(task_dir),
               "score": score, "exec_status": metrics.get("exec_status"),
               "valid": metrics.get("valid"), "calls": rec.get("calls"),
               "in_tokens": rec.get("prompt_tokens"), "out_tokens": rec.get("completion_tokens"),
               "wall_s": rec.get("wall_seconds"),
               "seconds_total": round(time.time() - started, 1),
               "at": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime())}
        append(row)
        print(f"[batch] {task}: score={score} exec={row['exec_status']} "
              f"in={row['in_tokens']} wall={row['wall_s']}", flush=True)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
