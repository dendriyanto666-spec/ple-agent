#!/usr/bin/env python3
"""Local no-container PLE runner.

Plays the evaluator's side of the serve-v1 protocol against ple-agent/serve.py,
executes the harness' requests inside a local copy of the task world (no
Docker), then grades the deliverable with the task's own vendored grader.

This is dev tooling only: it is never shipped in the submission and it never
touches the hidden test set.

    python3 local/run_task.py --task data-hall-mep-routing --run-id pilot1-a \
        --model deepseek-ai-deepseek-v4-1-flash-1017 --time-sec 3600

Records, per run, in runs/<run-id>/record.json:
  score (real grader), gates, tokens, wall time, final message, harness log.
"""
from __future__ import annotations

import argparse
import asyncio
import base64
import json
import os
import shlex
import shutil
import subprocess
import sys
import time
import traceback
from pathlib import Path

import websockets

ROOT = Path(__file__).resolve().parent.parent
AGENT = ROOT / "ple-agent"
TASKS = ROOT / "dataset" / "tasks"
WORLD = Path("/app/files")

MAX_OUT = 100_000
MAX_WRITE = 10 * 1024 * 1024

# Local runs must not see the task's grader or another run: the real container
# has only the world on disk, with the verifier in a separate image. bwrap
# reproduces that view; PLE_SANDBOX=0 disables it (debugging only).
BWRAP = shutil.which("bwrap")
SANDBOX = os.environ.get("PLE_SANDBOX", "1") != "0"
MASK = (ROOT / "dataset", ROOT / "runs", ROOT / "local")


def sandbox_argv(files_root: Path, workdir: Path, cmd: str):
    """bwrap view of the real container: system dirs read-only, the world
    writable at its own path and at /app/files + /filesystem, and *nothing* else
    under /home — no grader, no plans, no other run, no session logs. Absolute
    paths the harness prints still resolve."""
    for dest in ("/app/files", "/filesystem"):
        p = Path(dest)
        if p.is_symlink():
            p.unlink()          # a symlink cannot be a mount point
        p.mkdir(parents=True, exist_ok=True)
    argv = ["bwrap", "--ro-bind", "/", "/", "--dev", "/dev", "--proc", "/proc",
            "--tmpfs", "/tmp", "--tmpfs", "/home"]
    # re-create only the levels the world needs, then mount the world back
    for d in (ROOT.parents[2], ROOT.parents[1], ROOT.parents[0], ROOT,
              files_root.parents[1], files_root.parent, files_root):
        argv += ["--dir", str(d)]
    venv = ROOT / "venv-ifc"
    if venv.is_dir():
        argv += ["--ro-bind", str(venv), str(venv)]
    argv += ["--bind", str(files_root), str(files_root),
             "--bind", str(files_root), "/app/files",
             "--bind", str(files_root), "/filesystem"]
    argv += ["--chdir", str(workdir), "--", "bash", "-c", cmd]
    return argv


def hidden(path, world=None) -> bool:
  """Whether `path` lies in the grader / other-runs / dev-scripts tree.

  `world` is the current task's world: it is copied under `runs/`, so the
  blanket mask below hid every file the agent legitimately works on. Dev runs
  indexed 0 documents (26 KB of files, none readable) and the harness could not
  see a deliverable the agent had written. The world is the task's own view,
  so it answers to no mask; anything else in those trees still does.
  """
  try:
    p = Path(path).resolve()
  except (OSError, RuntimeError):
    return True
  if world is not None:
    try:
      p.relative_to(Path(world).resolve())
      return False
    except (ValueError, OSError):
      pass
  for m in MASK:
    try:
      p.relative_to(m.resolve())
      return True
    except (ValueError, OSError):
      continue
  return False



def tool_path(raw: str, workdir: Path) -> Path:
  """Resolve a tool path the way the container would.

  Inside the task container a relative tool path means "relative to the task
  workdir". The local runner's own cwd is the workspace root, so a relative
  path has to be joined here; otherwise `write_file("output/solution.py")`
  lands in <workspace>/output and the deliverable is missing from the task
  tree (seen twice: pilot1-a, dev10-data-hall-mep-routing).
  """
  p = Path(raw)
  return p if p.is_absolute() else workdir / p


def task_layout(task: str) -> tuple[Path, Path, str]:
    """(task dir, filesystem source, world subdir or '' for the root).

    The task.toml artifacts say which path inside /app/files the task writes
    to; /app/files itself means the world root, /app/files/<x>/... means the
    workdir is that subdirectory.
    """
    import tomllib

    tdir = TASKS / task
    # two layouts in the dev set: environment/filesystem (Harbor-exports) and
    # environment/files (the older compose tasks)
    fs = tdir / "environment" / "filesystem"
    if not fs.is_dir():
        fs = tdir / "environment" / "files"
    data = tomllib.loads((tdir / "task.toml").read_text())
    world = ""
    for art in data.get("artifacts") or []:
        if art == "/app/files":
            world = ""
            break
        if art.startswith("/app/files/"):
            world = art[len("/app/files/"):].split("/")[0]
            break
    if not fs.is_dir():
        raise SystemExit(f"no environment/filesystem under {tdir}")
    return tdir, fs, world


async def serve_client(ws, workdir: Path, record: dict, logf):
    """Evaluator side: answer exec/read_file/write_file until done/error."""
    instruction = (record["_task_dir"] / "instruction.md").read_text()
    task = {
        "type": "task",
        "instruction": instruction,
        "workdir": str(workdir),
        "limits": {
            "agent_timeout_sec": record["time_limit_sec"],
            "exec_timeout_sec": 600,
            "max_output_bytes": MAX_OUT,
            "max_write_bytes": MAX_WRITE,
        },
        "mcp_servers": [],
    }
    await ws.send(json.dumps(task))
    record["started_at"] = time.time()

    async def handle(msg):
        rid = msg.get("id")
        kind = msg.get("type")
        try:
            if kind == "exec":
                cmd = msg["command"]
                logf(f"EXEC {cmd[:400]}")
                t0 = time.time()
                argv = ["bash", "-c", cmd]
                if SANDBOX and BWRAP:
                    root = ROOT / "runs" / record["run_id"] / "files"
                    argv = sandbox_argv(root, workdir, cmd)
                try:
                    p = subprocess.run(
                        argv, cwd=str(workdir),
                        capture_output=True, text=True, timeout=min(msg.get("timeout_sec") or 120, 600),
                    )
                    out = (p.stdout or "") + (p.stderr or "")
                    if p.returncode != 0 and "bwrap:" in (p.stderr or ""):
                        logf(f"  !! sandbox: {p.stderr.strip()[:300]}")
                    rc, timed = p.returncode, False
                except subprocess.TimeoutExpired as e:
                    out = ((e.stdout or b"").decode("utf-8", "replace") if isinstance(e.stdout, bytes) else (e.stdout or ""))
                    rc, timed = 124, True
                dt = time.time() - t0
                record["tool_seconds"] += dt
                record["exec_count"] += 1
                logf(f"  -> rc={rc} {len(out)}b {dt:.1f}s")
                if len(out) > MAX_OUT:
                    out = out[:MAX_OUT]
                await ws.send(json.dumps({
                    "type": "result", "id": rid, "ok": True,
                    "exit_code": rc, "output": out,
                    "truncated": len(out) >= MAX_OUT, "timed_out": timed,
                }))
            elif kind == "read_file":
                path = tool_path(msg["path"], workdir)
                if hidden(path, workdir):
                    await ws.send(json.dumps({
                        "type": "result", "id": rid, "ok": False,
                        "error": f"{path}: no such file",
                    }))
                    return
                data = path.read_bytes()
                await ws.send(json.dumps({
                    "type": "result", "id": rid, "ok": True,
                    "content_b64": base64.b64encode(data).decode(),
                    "size": len(data), "truncated": False,
                }))
            elif kind == "write_file":
                path = tool_path(msg["path"], workdir)
                if hidden(path, workdir):
                    await ws.send(json.dumps({
                        "type": "result", "id": rid, "ok": False,
                        "error": f"{path}: no such directory",
                    }))
                    return
                data = base64.b64decode(msg.get("content_b64") or "")
                path.parent.mkdir(parents=True, exist_ok=True)
                with open(path, "ab" if msg.get("append") else "wb") as f:
                    f.write(data)
                record["write_count"] += 1
                await ws.send(json.dumps({
                    "type": "result", "id": rid, "ok": True,
                    "size": path.stat().st_size,
                }))
            else:
                await ws.send(json.dumps({
                    "type": "result", "id": rid, "ok": False,
                    "error": f"unsupported request {kind}",
                }))
        except Exception as exc:  # report, never kill the run
            logf(f"  !! {kind} failed: {type(exc).__name__}: {exc}")
            await ws.send(json.dumps({
                "type": "result", "id": rid, "ok": False,
                "error": f"{type(exc).__name__}: {exc}",
            }))

    pending = set()
    async for frame in ws:
        try:
            msg = json.loads(frame)
        except ValueError:
            continue
        t = msg.get("type")
        if t in ("exec", "read_file", "write_file"):
            pending.add(asyncio.create_task(handle(msg)))
        elif t == "log":
            logf(f"LOG {msg.get('text','')[:1500]}")
        elif t == "usage":
            record["usage"].append(msg)
            logf(f"USAGE {msg.get('input_tokens')} in / {msg.get('output_tokens')} out")
        elif t == "done":
            record["final_message"] = msg.get("final_message", "")
            record["status"] = "done"
            logf("DONE")
            break
        elif t == "error":
            record["status"] = "error"
            record["error"] = msg.get("message", "")
            logf(f"ERROR {record['error'][:1000]}")
            break
        elif t == "cancel":
            record["status"] = "cancelled"
            break
    for p in pending:
        p.cancel()
    record["ended_at"] = time.time()


def grade_frontier(ev: Path, run_dir: Path, python: Path, workdir: Path) -> dict:
    """Grades a frontier_eval task: the model file is the candidate, not a script.

    These tasks ship `candidate_destination.txt` (where the agent's file goes in
    the bench), `eval_command.txt` (the command template) and `copy_files.txt`
    (the context the grader needs), instead of an `evaluate_submission.py` that
    takes a `solution.py`.
    """
    spec = ev / "frontier_eval"
    dest = (spec / "candidate_destination.txt").read_text().strip()
    src = workdir / dest
    bench = run_dir / "bench"
    if bench.exists():
        shutil.rmtree(bench)
    shutil.copytree(ev, bench)
    if not src.is_file():
        return {"exec_status": "ERR_NO_SUBMISSION", "reason": f"no {dest} written",
                "combined_score": 0.0}
    for rel in (spec / "copy_files.txt").read_text().split():
        have = workdir / rel
        if not have.is_file():
            continue
        want = bench / rel
        want.parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(have, want)
    target = bench / dest
    target.parent.mkdir(parents=True, exist_ok=True)
    shutil.copyfile(src, target)
    tmpl = (spec / "eval_command.txt").read_text().strip()
    cmd = tmpl.replace("{python}", str(python)).replace(
        "{benchmark}", str(bench)).replace("{candidate}", str(target))
    cwd = bench / (spec / "eval_cwd.txt").read_text().strip()
    p = subprocess.run(shlex.split(cmd), cwd=str(cwd), capture_output=True,
                       text=True, timeout=1800)
    (run_dir / "grade.stdout.txt").write_text(p.stdout)
    (run_dir / "grade.stderr.txt").write_text(p.stderr)
    m = cwd / "metrics.json"
    if not m.is_file():
        return {"exec_status": "ERR_GRADE", "reason": "grader wrote no metrics",
                "combined_score": 0.0, "stderr": p.stderr[-2000:]}
    return json.loads(m.read_text())


def grade(task_dir: Path, run_dir: Path, python: Path, candidate: Path) -> dict:
    """Runs the task's vendored grader on the produced solution.py."""
    ev = task_dir / "tests" / "evaluator"
    bench = run_dir / "bench"
    if bench.exists():
        shutil.rmtree(bench)
    shutil.copytree(ev, bench)
    out = bench / "output"
    out.mkdir(parents=True, exist_ok=True)
    if candidate.is_file():
        shutil.copyfile(candidate, out / "solution.py")
    else:
        return {"exec_status": "ERR_NO_SUBMISSION", "reason": "no output/solution.py written",
                "combined_score": 0.0}
    cmd = [str(python), str(bench / "frontier_eval" / "evaluate_submission.py"),
           "--candidate", str(out / "solution.py"),
           "--benchmark-dir", str(bench),
           "--metrics-out", str(bench / "metrics.json"),
           "--artifacts-out", str(bench / "artifacts.json"),
           "--unsandboxed"]
    p = subprocess.run(cmd, capture_output=True, text=True, timeout=1800)
    (run_dir / "grade.stdout.txt").write_text(p.stdout)
    (run_dir / "grade.stderr.txt").write_text(p.stderr)
    m = bench / "metrics.json"
    if not m.is_file():
        return {"exec_status": "ERR_GRADE", "reason": "grader wrote no metrics",
                "combined_score": 0.0, "stderr": p.stderr[-2000:]}
    return json.loads(m.read_text())


async def main_async(a) -> int:
    # Fidelity with the task container: its Dockerfile installs
    # environment/requirements.txt, so `python3` inside exec must see
    # ifcopenshell/numpy. venv-ifc plays that role locally.
    if a.task_venv and (a.task_venv / "bin").is_dir():
        os.environ["PATH"] = f"{a.task_venv / 'bin'}:{os.environ.get('PATH', '')}"
        os.environ["VIRTUAL_ENV"] = str(a.task_venv)
    task_dir, fs_src, world_name = task_layout(a.task)
    run_dir = ROOT / "runs" / a.run_id
    if run_dir.exists() and not a.keep:
        shutil.rmtree(run_dir)
    files_root = run_dir / "files"
    files_root.mkdir(parents=True, exist_ok=True)
    shutil.copytree(fs_src, files_root, dirs_exist_ok=True)
    # The task ships attachments under environment/tools/files/<app-id>/ and the
    # real container serves them from an MCP app; this runner has no MCP, so put
    # them in the world where the brief says they are ("attached").
    tools_files = task_dir / "environment" / "tools" / "files"
    staged = 0
    if tools_files.is_dir():
        for app in sorted(tools_files.iterdir()):
            if not app.is_dir():
                continue
            for f in sorted(app.rglob("*")):
                if not f.is_file() or f.name.startswith("."):
                    continue
                dest = files_root / f.name
                if not dest.exists():
                    shutil.copyfile(f, dest)
                    staged += 1
    print(f"staged {staged} attachment(s) from environment/tools/files")
    workdir = files_root / world_name if world_name else files_root
    # the real container exposes the tree twice, as /app/files and /filesystem
    for link in (WORLD, Path("/filesystem")):
        link.parent.mkdir(parents=True, exist_ok=True)  # /app and / vanish on restart
        if link.is_symlink():
            link.unlink()
        elif link.exists():
            shutil.rmtree(link)
        link.symlink_to(files_root)

    log_path = run_dir / "harness.log"
    logfh = open(log_path, "a", buffering=1)

    def logf(text):
        logfh.write(f"{time.strftime('%H:%M:%S')} {text}\n")

    # The task's oracle client points at the Docker host, which this VM does not
    # have; serve the same protocol and the same 20-call budget on loopback.
    oracle_srv = None
    fev = task_dir / "tests" / "evaluator" / "frontier_eval"
    if a.oracle and (fev / "candidate_destination.txt").is_file():
        import oracle
        oracle_srv = oracle.wire(
            files_root, workdir, run_dir,
            lambda box, out: grade_frontier(fev.parent, out, a.grader_python, box),
            port=a.oracle_port,
            dest=(fev / "candidate_destination.txt").read_text().strip(),
            log=logf)

    record = {
        "run_id": a.run_id, "task": a.task, "model": a.model,
        "time_limit_sec": a.time_sec, "workdir": str(workdir),
        "usage": [], "exec_count": 0, "write_count": 0, "tool_seconds": 0.0,
        "instruction": "see task", "started_at": None, "ended_at": None,
        "status": None, "final_message": "", "_task_dir": task_dir,
    }
    port = a.port
    env = dict(os.environ)
    # the VM's NO_PROXY carries IPv6 forms this httpx version cannot parse,
    # and the task container has no egress proxy at all: drop them all.
    for k in ("NO_PROXY", "no_proxy", "HTTP_PROXY", "http_proxy",
              "HTTPS_PROXY", "https_proxy", "ALL_PROXY", "all_proxy"):
        env.pop(k, None)
    env["NO_PROXY"] = env["no_proxy"] = "localhost,127.0.0.1"
    env.update({
        "MODEL_NAME": a.model,
        "OPENAI_BASE_URL": a.base_url,
        "OPENAI_API_KEY": a.api_key,
        "PORT": str(port),
        "PYTHONUNBUFFERED": "1",
    })
    if a.effort:
        env["REASONING_EFFORT"] = a.effort
    env["MAX_OUTPUT_TOKENS"] = str(a.max_output_tokens)
    server_log = open(run_dir / "server.log", "w")
    srv = subprocess.Popen([str(a.python), str(AGENT / "serve.py")],
                           env=env, stdout=server_log, stderr=server_log)
    # wait for the listener
    for _ in range(120):
        try:
            r = subprocess.run(["bash", "-c", f"exec 3<>/dev/tcp/127.0.0.1/{port}"], timeout=2)
            if r.returncode == 0:
                break
        except Exception:
            pass
        await asyncio.sleep(0.5)
    try:
        async with websockets.connect(f"ws://127.0.0.1:{port}", max_size=16 << 20,
                                      ping_interval=None) as ws:
            await asyncio.wait_for(
                serve_client(ws, workdir, record, logf),
                timeout=a.time_sec + a.grace_sec,
            )
    except asyncio.TimeoutError:
        record["status"] = record.get("status") or "client_timeout"
        logf("CLIENT TIMEOUT")
    except Exception:
        record["status"] = record.get("status") or "client_error"
        logf("CLIENT ERROR " + traceback.format_exc())
    finally:
        srv.terminate()
        try:
            srv.wait(20)
        except subprocess.TimeoutExpired:
            srv.kill()
        server_log.close()
        if oracle_srv is not None:
            oracle_srv.shutdown()

    record["wall_seconds"] = round((record.get("ended_at") or time.time()) -
                                   (record.get("started_at") or time.time()), 1)
    record["prompt_tokens"] = sum(int(u.get("input_tokens") or 0) for u in record["usage"])
    record["completion_tokens"] = sum(int(u.get("output_tokens") or 0) for u in record["usage"])
    record["calls"] = len(record["usage"])
    logf(f"tokens: {record['prompt_tokens']} in / {record['completion_tokens']} out "
         f"in {record['calls']} calls")
    import tomllib
    grading = tomllib.loads((task_dir / "task.toml").read_text()).get(
        "metadata", {}).get("grading", "checks")
    if grading == "rubric":
        metrics = {"exec_status": "RUBRIC_PENDING",
                   "reason": "grade separately with local/grade_rubric.py"}
        logf("rubric task: skipping deterministic grade (use local/grade_rubric.py)")
    elif not (task_dir / "tests" / "evaluator").is_dir():
        metrics = {"exec_status": "ADAPTER_PENDING",
                   "reason": "grade separately with local/grade_corrino.py"}
        logf("corrino task: skipping inline grade (use local/grade_corrino.py)")
    else:
        ev = task_dir / "tests" / "evaluator"
        if (ev / "frontier_eval" / "candidate_destination.txt").is_file():
            logf(f"grading {a.task} (frontier_eval candidate) ...")
            metrics = grade_frontier(ev, run_dir, a.grader_python, workdir)
        else:
            logf(f"grading {a.task} ...")
            metrics = grade(task_dir, run_dir, a.grader_python,
                            workdir / "output" / "solution.py")
    record["metrics"] = metrics
    record["score"] = metrics.get("combined_score")
    logf(f"SCORE {record['score']} exec_status={metrics.get('exec_status')} "
         f"reason={str(metrics.get('reason'))[:300]}")
    record.pop("_task_dir", None)
    (run_dir / "record.json").write_text(json.dumps(record, indent=2))
    (run_dir / "final_message.txt").write_text(record.get("final_message") or "")
    logfh.close()
    print(json.dumps({k: record.get(k) for k in
                      ("run_id", "task", "model", "score", "status", "calls",
                       "prompt_tokens", "completion_tokens", "wall_seconds")}, indent=2))
    print(json.dumps(metrics, indent=2)[:3000])
    return 0


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--task", required=True)
    ap.add_argument("--run-id", required=True)
    ap.add_argument("--model", default="deepseek-ai-deepseek-v4-1-flash-1017")
    ap.add_argument("--base-url", default="http://127.0.0.1:8766/v1")
    ap.add_argument("--api-key", default=os.environ.get("PACKET_API_KEY", "local"))
    ap.add_argument("--effort", default="")
    ap.add_argument("--time-sec", type=int, default=3600)
    ap.add_argument("--grace-sec", type=int, default=300)
    ap.add_argument("--port", type=int, default=8791)
    ap.add_argument("--oracle", action=argparse.BooleanOptionalAction, default=True,
                    help="serve the task's L1 oracle client on loopback")
    ap.add_argument("--oracle-port", type=int, default=18200)
    ap.add_argument("--max-output-tokens", type=int, default=32000)
    ap.add_argument("--keep", action="store_true")
    ap.add_argument("--python", type=Path, default=Path(sys.executable))
    ap.add_argument("--task-venv", type=Path, default=ROOT / "venv-ifc",
                    help="venv whose bin/ is first on PATH for exec (task env)")
    ap.add_argument("--grader-python", type=Path,
                    default=ROOT / "venv-ifc" / "bin" / "python")
    a = ap.parse_args()
    raise SystemExit(asyncio.run(main_async(a)))


if __name__ == "__main__":
    main()
