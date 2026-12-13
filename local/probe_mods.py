"""Probe module availability across the local venvs (scipy/openpyxl/pandas/shapely/ifcopenshell)."""
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
MODS = ["scipy", "openpyxl", "pandas", "shapely", "ifcopenshell", "numpy"]
CODE = "import importlib,sys\nfor m in %r:\n try:\n  mod=importlib.import_module(m); print(' ok', m, getattr(mod,'__version__','?'))\n except Exception as e:\n  print(' --', m, type(e).__name__)\n" % MODS

for py in ["venv/bin/python", "venv-ifc/bin/python", "venv-grade/bin/python", "venv-hf/bin/python", "/usr/bin/python3"]:
    p = ROOT / py
    if not p.exists():
        print(f"== {py}: MISSING"); continue
    print(f"== {py}")
    r = subprocess.run([str(p), "-c", CODE], capture_output=True, text=True)
    print(r.stdout.strip() or r.stderr.strip()[:300])
