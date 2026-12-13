"""Static import audit: which third-party modules does each task's grader need,
and does venv-ifc have them?

Reads every *.py under dataset/tasks/<task>/tests and .../grading (the parts the
verifier actually executes), extracts top-level imports, filters to the ones that
are not installed in venv-ifc. Run this BEFORE running a task: a missing module
shows up later as a fake 0.0 score, which is the most expensive kind of bug in
this project.
"""
from __future__ import annotations

import ast
import json
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
TASKS = ROOT / "dataset" / "tasks"
PY = ROOT / "venv-ifc" / "bin" / "python"
SKIP_DIRS = {"verification", "__pycache__", "node_modules", ".git"}


def local_names(task_dir: Path) -> set[str]:
    names = {p.stem for p in task_dir.rglob("*.py")}
    for p in task_dir.rglob("*"):
        if p.is_dir() and p.name.isidentifier():
            names.add(p.name)
    return names


def imports_of(path: Path) -> set[str]:
    try:
        tree = ast.parse(path.read_text(encoding="utf-8", errors="ignore"))
    except SyntaxError:
        return set()
    mods: set[str] = set()
    for node in ast.walk(tree):
        if isinstance(node, ast.Import):
            for a in node.names:
                mods.add(a.name.split(".")[0])
        elif isinstance(node, ast.ImportFrom):
            if node.level == 0 and node.module:
                mods.add(node.module.split(".")[0])
    return mods


def main() -> int:
    stdlib = set(sys.stdlib_module_names)
    probe = (
        "import importlib.util,json,sys\n"
        "mods=json.loads(sys.argv[1])\n"
        "print(json.dumps([m for m in mods if importlib.util.find_spec(m) is None]))\n"
    )
    out: dict[str, list[str]] = {}
    all_missing: set[str] = set()
    for task in sorted(p for p in TASKS.iterdir() if p.is_dir()):
        wanted: set[str] = set()
        for sub in ("tests", "grading", "verifier", "evaluator"):
            d = task / sub
            if not d.is_dir():
                continue
            for py in d.rglob("*.py"):
                if any(part in SKIP_DIRS for part in py.parts):
                    continue
                wanted |= imports_of(py)
        wanted = {m for m in wanted if m and m not in stdlib}
        wanted -= local_names(task)
        if not wanted:
            continue
        r = subprocess.run([str(PY), "-c", probe, json.dumps(sorted(wanted))],
                           capture_output=True, text=True)
        missing = json.loads(r.stdout or "[]")
        if missing:
            out[task.name] = missing
            all_missing |= set(missing)

    print(json.dumps(out, indent=1, sort_keys=True))
    if all_missing:
        print("\nunion of missing modules:", " ".join(sorted(all_missing)))
        print("install with: venv-ifc/bin/pip install", " ".join(sorted(all_missing)))
    else:
        print("\nno missing modules")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
