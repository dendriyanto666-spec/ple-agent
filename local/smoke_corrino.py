#!/usr/bin/env python3
"""Smoke: grade an empty submission.zip through the corrino adapter path."""
import json
import subprocess
import sys
import zipfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
world = "final_batch4__mechanical_task5_pcw_flush_mop__blind"
out = ROOT / "runs" / "smoke-corrino" / "files" / world / "output"
out.mkdir(parents=True, exist_ok=True)
with zipfile.ZipFile(out / "submission.zip", "w"):
    pass
p = subprocess.run([sys.executable, str(ROOT / "local" / "grade_corrino.py"),
                    "--task", "cooling-water-flush-plan", "--run-id", "smoke-corrino"],
                   capture_output=True, text=True)
print(p.stdout[-3000:])
print("STDERR", p.stderr[-2000:])
print("exit", p.returncode)
