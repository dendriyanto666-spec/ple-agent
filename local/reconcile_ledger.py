#!/usr/bin/env python3
"""Rebuild runs/ledger.jsonl from the run artifacts (idempotent).

The ledger is derived data: score comes from the task's own grading output
(`grade.json`, where `score` is the paper-scored reward for corrino tasks),
tokens and wall time from `record.json`. Rebuilding avoids stale rows written
before a grading fix (e.g. a missing scipy in the grader venv).

    python3 local/reconcile_ledger.py
"""
from __future__ import annotations

import json
import tomllib
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
RUNS = ROOT / "runs"
TASKS = ROOT / "dataset" / "tasks"


def family(task_dir: Path) -> str:
    t = task_dir / "tests"
    if (t / "harbor_adapter.py").is_file():
        return "corrino"
    if (t / "verify.py").is_file():
        # the older harness ships its own scoring engine beside verify.py; the rubric
        # family instead ships a grader/ bundle driven by grade_rubric.py
        if (t / "paper_score.py").is_file() or (t / "grading").is_dir():
            return "verifier"
        return "rubric"
    if (t / "evaluator").is_dir():
        return "frontier"
    return "unknown"


def main() -> int:
    rows, skipped = [], []
    for d in sorted(RUNS.iterdir()):
        rec = d / "record.json"
        if not d.is_dir() or not rec.is_file() or d.name.startswith(("smoke", "canary")):
            continue
        r = json.loads(rec.read_text())
        task = r.get("task") or ""
        task_dir = TASKS / task
        if not task_dir.is_dir():
            skipped.append(d.name)
            continue
        g = {}
        if (d / "grade.json").is_file():
            try:
                g = json.loads((d / "grade.json").read_text())
            except ValueError:
                g = {}
        score = g.get("score", g.get("reward"))
        src = "grade.json:score" if score is not None else None
        if score is None:
            score = g.get("combined_score")
            src = "grade.json:combined_score" if score is not None else None
        if score is None:
            m = d / "bench" / "metrics.json"
            if m.is_file():
                score = json.loads(m.read_text()).get("combined_score")
                src = "bench/metrics.json" if score is not None else None
        if score is None and g.get("grader_reward") is not None:
            # A harbor task whose paper scorer exited non-zero still has a graded
            # reward; the alternative is claiming the task was never attempted.
            score = g["grader_reward"]
            src = "grade.json:grader_reward"
        try:
            grading = tomllib.loads((task_dir / "task.toml").read_text()).get(
                "metadata", {}).get("grading", "checks")
        except (OSError, tomllib.TOMLDecodeError):
            grading = "?"
        rows.append({
            "task": task, "run_id": d.name, "family": family(task_dir),
            "grading": grading, "score": score, "score_src": src,
            "exec_status": g.get("exec_status"),
            "valid": g.get("valid"),
            "calls": r.get("calls"),
            "in_tokens": r.get("prompt_tokens"),
            "out_tokens": r.get("completion_tokens"),
            "wall_s": r.get("wall_seconds"),
            "at": r.get("ended_at"),
        })
    out = RUNS / "ledger.jsonl"
    # Keep annotations a rebuild cannot derive: exclusion flags (a contaminated
    # run must stay out of every consumer), the arm/prompt label, free notes and
    # the "reconstructed" marker on rows appended by hand. Dropping them silently
    # lets an excluded 0.932 run back into the mean — it did once.
    KEEP = ("excluded", "contaminated", "note", "reconstructed", "arm", "prompt")
    prev = {}
    if out.is_file():
        for line in out.read_text().splitlines():
            if line.strip():
                old = json.loads(line)
                prev[old["run_id"]] = old
        out.with_suffix(".jsonl.bak").write_text(out.read_text())
    for row in rows:
        old = prev.get(row["run_id"], {})
        for k in KEEP:
            if k in old:
                row[k] = old[k]
    out.write_text("".join(json.dumps(x) + "\n" for x in rows))
    for x in rows:
        print(f"{x['run_id']:40s} {x['grading']:14s} score={x['score']} exec={x['exec_status']}")
    if skipped:
        print("skipped (no task dir):", ", ".join(skipped))
    print(f"wrote {out} ({len(rows)} rows)")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
