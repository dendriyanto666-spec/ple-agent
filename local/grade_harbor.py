#!/usr/bin/env python3
"""Grade an older-format PLE task locally, without Docker.

These tasks ship `tests/test.sh` -> `tests/verify.py` (which drives the task's
own grader under `tests/grading/`) -> `tests/paper_score.py` (the paper's final
scoring rule over the grader's score). The verifier normally runs in a separate
container with `/tests`, `/grader`, `/filesystem` and `/logs/verifier` mounted;
here those four absolute paths are symlinked at the task's files and the same
scripts run in this VM, so the reward is the task's own.

    python3 local/grade_harbor.py --task frame-extension-method --run-id dev7-frame-extension-method

Dev tooling only: never shipped, never reads the grader's scoring rules.
Exit 0 when a reward was written.
"""
from __future__ import annotations

import argparse
import json
import os
import re
import shutil
import subprocess
import sys
import tomllib
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
TASKS = ROOT / "dataset" / "tasks"


def link(path: Path, target: Path):
    if path.is_symlink() or path.is_file():
        path.unlink()
    elif path.exists():
        shutil.rmtree(path)
    path.symlink_to(target)


def world_of(task_dir: Path) -> str:
    """The task's world slug, from the artifact paths in task.toml."""
    cfg = tomllib.loads((task_dir / "task.toml").read_text())
    for art in cfg.get("artifacts") or []:
        if art.rstrip("/") in ("/filesystem", "/app"):
            return ""           # rubric layout: the whole world, not one task-named subdir
        m = re.match(r"/filesystem/(?:filesystem/)?([^/]+)/", art)
        if m:
            return m.group(1)
    raise SystemExit("no /filesystem/<world>/ artifact in task.toml")


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--task", required=True)
    ap.add_argument("--run-id", required=True)
    ap.add_argument("--model", default=os.environ.get("MODEL_NAME", ""))
    ap.add_argument("--keep-links", action="store_true")
    a = ap.parse_args()

    task_dir = TASKS / a.task
    run_dir = ROOT / "runs" / a.run_id
    tests = task_dir / "tests"
    grader = tests / "grading"
    verifier = run_dir / "verifier"
    if not (tests / "verify.py").is_file():
        print(json.dumps({"exec_status": "ERR_NO_VERIFIER", "reason": f"{tests}/verify.py missing"}))
        return 1
    if not verifier.is_dir() and not (run_dir / "files").is_dir():
        print(json.dumps({"exec_status": "ERR_NO_RUN", "reason": f"{run_dir}/files missing"}))
        return 1

    world = world_of(task_dir)
    sub_src = run_dir / "files" / world / "output" / "submission.zip"
    verifier.mkdir(parents=True, exist_ok=True)
    sub_dir = verifier / "submission"
    sub_dir.mkdir(exist_ok=True)
    if sub_src.is_file():
        shutil.copyfile(sub_src, sub_dir / "submission.zip")
    else:
        (verifier / "no_output.txt").write_text(
            f"no output/submission.zip under /filesystem/{world}\n")

    # The grader runs as the unprivileged `grader` user with cwd=/grader, so the task's
    # tests must be world-traversable. The dataset copy is root:nogroup 770 on a mount
    # that ignores supplementary groups, so stage a copy under /tmp and link that.
    staged = Path("/tmp/ple-harbor") / a.task / "tests"
    if staged.exists():
        shutil.rmtree(staged)
    staged.parent.mkdir(parents=True, exist_ok=True)
    shutil.copytree(tests, staged)
    # the image puts the judge transport at /grader/runtime and a writable cache at
    # /grader/logs; in the dataset they sit beside `grading/`, so mirror them in
    for name in ("runtime", "logs"):
        src, dst = staged / name, staged / "grading" / name
        if src.is_dir() and not dst.exists():
            shutil.copytree(src, dst)
    for root, dirs, files in os.walk(staged.parents[1]):
        os.chmod(root, os.stat(root).st_mode | 0o777)
        for f in files:
            p = os.path.join(root, f)
            os.chmod(p, os.stat(p).st_mode | (0o755 if ".venv/bin" in p else 0o666))

    link(Path("/tests"), staged)
    link(Path("/grader"), staged / "grading")
    link(Path("/filesystem"), run_dir / "files")
    link(Path("/app"), run_dir / "files")   # rubric-layout tasks read the world at /app/files
    Path("/logs").mkdir(exist_ok=True)
    verifier.mkdir(parents=True, exist_ok=True)
    link(Path("/logs/verifier"), verifier)

    # the grader runs as the unprivileged `grader` user (uid 1000), as it does in the
    # verifier image; open read+execute on the trees it must reach
    for tree in (staged, verifier, run_dir / "files"):
        subprocess.run(["chmod", "-R", "a+rX", str(tree)], check=False,
                       stderr=subprocess.DEVNULL)
    subprocess.run(["chmod", "a+rwx", str(verifier)], check=False)

    env = dict(os.environ)
    env["TMPDIR"] = "/tmp"          # verify.py's workdir must be writable by the `grader` user
    if a.model:
        env["JUDGE_MODEL"] = a.model
    env.setdefault("JUDGE_BASE_URL", "http://127.0.0.1:8766/v1")
    env.setdefault("JUDGE_API_KEY", env.get("OPENAI_API_KEY", "x"))

    log = open(verifier / "grade.log", "w")
    cmd = [sys.executable, "-B", "/tests/verify.py",
           "--submission", str(verifier / "submission"),
           "--out", str(verifier / "grade.json")]
    p = subprocess.run(cmd, cwd=verifier, env=env, stdout=log, stderr=subprocess.STDOUT)
    log.close()

    grade = {}
    if (verifier / "grade.json").is_file():
        try:
            grade = json.loads((verifier / "grade.json").read_text())
        except ValueError:
            grade = {}

    # the paper's re-score of the grader's grade (tests/paper_score.py)
    paper = verifier / "paper.txt"
    ps = subprocess.run([sys.executable, "-I", "-B", "/tests/paper_score.py", "score",
                         "--verifier", str(verifier),
                         "--submission", str(sub_dir / "submission.zip"),
                         "--grader-dir", "/grader"],
                        cwd=verifier, env=env, capture_output=True, text=True)
    paper.write_text(ps.stdout + ps.stderr)
    reward = None
    if ps.returncode == 0 and (verifier / "grade.json").is_file():
        ap2 = subprocess.run([sys.executable, "-I", "-B", "/tests/paper_score.py", "apply",
                              "--result", str(paper), "--grade", str(verifier / "grade.json")],
                             cwd=verifier, env=env, capture_output=True, text=True)
        (verifier / "paper-apply.txt").write_text(ap2.stdout + ap2.stderr)
        grade = json.loads((verifier / "grade.json").read_text())
        reward = grade.get("reward")

    out = {
        "run_id": a.run_id,
        "task": a.task,
        "family": "harbor",
        "combined_score": reward,
        "grader_reward": grade.get("grader_reward", grade.get("combined_score")),
        "exec_status": "ok" if reward is not None else (grade.get("exec_status") or f"VERIFY_EXIT_{p.returncode}"),
        "verify_exit": p.returncode,
        "paper_exit": ps.returncode,
        "judge_model": a.model or None,
        "submission_bytes": (sub_dir / "submission.zip").stat().st_size if (sub_dir / "submission.zip").is_file() else 0,
        "note": grade.get("note"),
    }
    (run_dir / "grade.json").write_text(json.dumps(out, indent=2) + "\n")
    if not a.keep_links:
        # /app only exists for rubric-layout tasks -- but it must go too: a
        # symlink left behind makes the NEXT agent run fail, because the run's
        # sandbox cannot mkdir /app/files through a symlink.
        for pth in ("/tests", "/grader", "/filesystem", "/app", "/logs/verifier"):
            try:
                Path(pth).unlink()
            except OSError:
                try:
                    shutil.rmtree(pth)
                except OSError:
                    pass
    shown = {k: v for k, v in out.items() if k not in ("note",)}
    print(json.dumps(shown))
    return 0 if reward is not None else 1


if __name__ == "__main__":
    raise SystemExit(main())
