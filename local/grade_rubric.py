#!/usr/bin/env python3
"""Grade a rubric task's run locally with the task's own verify.py + judge.

Dev tooling only, never shipped. Mirrors what the verifier container does:
collect the world's output/ dir, add the agent's final message, then let
tests/verify.py ask an OpenAI-compatible judge (JUDGE_BASE_URL) for the rubric.

    python3 local/grade_rubric.py --run-id pilot2-a --task fire-test-validation-memo

The judge here is the local packet.ai proxy, NOT the official Claude Opus 5.5
judge, so the score is an indicative dev signal only. Record it as such.
"""
from __future__ import annotations

import argparse
import json
import os
import shutil
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent


def link(path: Path, target: Path) -> None:
    if path.is_symlink() or path.is_file():
        path.unlink()
    elif path.exists():
        shutil.rmtree(path)
    path.symlink_to(target)


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--run-id", required=True)
    ap.add_argument("--task", required=True)
    ap.add_argument("--judge-base-url", default="http://127.0.0.1:8766/v1")
    ap.add_argument("--judge-model", default="deepseek-ai-deepseek-v4-1-flash-1017")
    ap.add_argument("--python", type=Path, default=ROOT / "venv-ifc" / "bin" / "python")
    ap.add_argument("--keep-links", action="store_true")
    a = ap.parse_args()

    run_dir = ROOT / "runs" / a.run_id
    task_dir = ROOT / "dataset" / "tasks" / a.task
    tests = task_dir / "tests"
    world = run_dir / "files"
    if not world.is_dir():
        print("no files/ dir under", run_dir)
        return 2
    out = world / "output"
    sub = run_dir / "verifier" / "submission"
    if sub.exists():
        shutil.rmtree(sub)
    sub.mkdir(parents=True)
    # The world root is not always files/ itself: tasks whose export keeps the
    # task-named directory (electrical__lv_cable_sizing__blind/) put the agent's
    # deliverable at files/<name>/output/. Staging only files/output made those
    # runs come back ERR_NO_SUBMISSION even though the agent had written a
    # complete submission.zip, so look one level down too.
    outs = [p for p in (world / "output", world / "submission") if p.is_dir()]
    if not outs:
        outs = sorted(p for p in world.glob("*/output") if p.is_dir())
        outs += sorted(p for p in world.glob("*/submission") if p.is_dir())
    for out in outs:
        for p in out.rglob("*"):
            rel = p.relative_to(out)
            if p.is_dir():
                (sub / rel).mkdir(parents=True, exist_ok=True)
            else:
                (sub / rel).parent.mkdir(parents=True, exist_ok=True)
                shutil.copy2(p, sub / rel)
    fm = (run_dir / "final_message.txt").read_text() if (run_dir / "final_message.txt").is_file() else ""
    if fm.strip():
        (sub / "FINAL_MESSAGE.md").write_text("# Agent's final message\n\n" + fm.rstrip() + "\n")

    # verify.py addresses the world through absolute paths (/tests, /grader,
    # /filesystem, /app); the verifier image mounts them. Stage a world-readable
    # copy of the task's tests and point the links at it, per task: before this,
    # grade_rubric.py relied on whatever links an earlier run happened to leave
    # behind, so after a VM restart a re-grade died in verify.py with
    # FileNotFoundError: '/grader' (cwd), and a stale link could even hand the
    # verifier another task's grading directory.
    staged = Path("/tmp/ple-rubric") / a.task / "tests"
    if staged.exists():
        shutil.rmtree(staged)
    staged.parent.mkdir(parents=True, exist_ok=True)
    shutil.copytree(tests, staged)
    for name in ("runtime", "logs"):
        src, dst = staged / name, staged / "grading" / name
        if src.is_dir() and not dst.exists():
            shutil.copytree(src, dst)
    for root, dirs, files in os.walk(staged.parents[1]):
        os.chmod(root, os.stat(root).st_mode | 0o777)
        for f in files:
            p = os.path.join(root, f)
            os.chmod(p, os.stat(p).st_mode | (0o755 if ".venv/bin" in p else 0o666))
    for tree in (world, run_dir / "verifier"):
        subprocess.run(["chmod", "-R", "a+rX", str(tree)], check=False,
                       stderr=subprocess.DEVNULL)
    # test.sh reads the deliverable at /app/files/<name> and copies /app/files/. into the
    # submission dir; in the container /app holds files/ and output/, so give it that shape
    # instead of pointing /app straight at the world (which made /app/files vanish and every
    # re-grade of a root-level deliverable come back "NOT DELIVERED").
    app_root = run_dir / "app"
    if app_root.exists():
        shutil.rmtree(app_root)
    app_root.mkdir()
    (app_root / "files").symlink_to(world)
    (app_root / "output").mkdir()
    link(Path("/tests"), staged)
    link(Path("/grader"), staged / "grading")
    link(Path("/filesystem"), world)
    link(Path("/app"), app_root)
    Path("/logs").mkdir(exist_ok=True)
    # A real directory, not a symlink: test.sh runs `find /logs/verifier -type l -delete`,
    # which deletes the symlink itself and then cannot write grade.log/GRADER_FAILED.txt.
    lv = Path("/logs/verifier")
    if lv.is_symlink():
        lv.unlink()
    shutil.rmtree(lv, ignore_errors=True)
    lv.mkdir(parents=True)

    grade_json = run_dir / "grade.json"
    grade_json.unlink(missing_ok=True)
    env = dict(os.environ)
    for k in ("HTTP_PROXY", "http_proxy", "HTTPS_PROXY", "https_proxy",
              "ALL_PROXY", "all_proxy"):
        env.pop(k, None)
    env["NO_PROXY"] = env["no_proxy"] = "localhost,127.0.0.1"
    # verify.py's grader workdir lands under TMPDIR; the grader drops to the
    # unprivileged `grader` uid, and the Hermes scratch dir is root-only, so
    # point TMPDIR at /tmp (same reason local/grade_harbor.py does)
    env["TMPDIR"] = env["TMP"] = env["TEMP"] = "/tmp"
    env.update({
        "JUDGE_BASE_URL": a.judge_base_url,
        "JUDGE_API_KEY": "local",
        "JUDGE_MODEL": a.judge_model,
        "JUDGE_BACKEND": "openai",
    })
    # Run the task's own test.sh, not verify.py directly: test.sh is what stages the
    # submission, renders the deliverable with tools/verifiers/deps/transform.py into
    # /logs/verifier/renderings, and only then calls verify.py. Calling verify.py straight
    # left no renderings, so every re-grade of a deliverable this repo produced came back
    # "NOT DELIVERED" even when the file was there.
    env["PATH"] = f"{a.python.parent}:{env['PATH']}"
    Path("/logs/agent").mkdir(exist_ok=True)
    fm = sub / "FINAL_MESSAGE.md"
    if fm.is_file():
        (Path("/logs/agent") / "agent_final.txt").write_text(fm.read_text())
    cmd = ["bash", str(tests / "test.sh")]
    p = subprocess.run(cmd, capture_output=True, text=True, timeout=1800, env=env)
    (run_dir / "verify.stdout.txt").write_text(p.stdout)
    (run_dir / "verify.stderr.txt").write_text(p.stderr)
    # test.sh wrote into the real /logs/verifier; keep the evidence with the run
    for name in ("submission", "renderings", "programmatic", "grade.log", "grade.json", "reward.json",
                 "GRADER_FAILED.txt", "no_final_message.txt"):
        src = Path("/logs/verifier") / name
        dst = run_dir / "verifier" / name
        if src.is_dir():
            shutil.rmtree(dst, ignore_errors=True)
            shutil.copytree(src, dst)
        elif src.is_file():
            if dst.is_dir():
                shutil.rmtree(dst, ignore_errors=True)
            shutil.copyfile(src, dst)
    print("verify rc=", p.returncode)
    print(p.stdout[-4000:])
    print(p.stderr[-3000:])
    lg = Path("/logs/verifier/grade.json")
    if lg.is_file() and not grade_json.is_file():
        shutil.copyfile(lg, grade_json)
    if lg.is_file():
        shutil.copyfile(lg, run_dir / "grade_testsh.json")
    if grade_json.is_file():
        g = json.loads(grade_json.read_text())
        print(json.dumps(g, indent=2)[:4000])
        rec_path = run_dir / "record.json"
        if rec_path.is_file():
            rec = json.loads(rec_path.read_text())
            rec["rubric_proxy"] = {
                "judge_model": a.judge_model,
                "judge_base_url": a.judge_base_url,
                "note": "indicative only: local proxy judge, not the official Claude Opus 5.5",
                "grade": g,
            }
            rec["score_proxy"] = g.get("reward")
            rec_path.write_text(json.dumps(rec, indent=2))
    if not a.keep_links:
        # a leftover /app or /filesystem symlink makes the next agent run fail
        # (its sandbox cannot mkdir through a symlink), so drop them again
        for pth in ("/tests", "/grader", "/filesystem", "/app", "/logs/verifier"):
            try:
                Path(pth).unlink()
            except OSError:
                shutil.rmtree(pth, ignore_errors=True)
    return p.returncode


if __name__ == "__main__":
    raise SystemExit(main())
