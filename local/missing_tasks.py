#!/usr/bin/env python3
"""List dev tasks that have no row in runs/ledger.jsonl yet."""
import collections
import json
import pathlib

ROOT = pathlib.Path(__file__).resolve().parents[1]
led = ROOT / "runs" / "ledger.jsonl"
have = {}
for line in led.read_text().splitlines():
    if not line.strip():
        continue
    d = json.loads(line)
    t = d.get("task")
    if t:
        have.setdefault(t, []).append(d)
tasks = sorted(p.name for p in (ROOT / "dataset" / "tasks").iterdir() if p.is_dir())
miss = [t for t in tasks if t not in have]
print("dev tasks:", len(tasks), "with ledger rows:", len(have))
print("never run:", len(miss))
for t in miss:
    print("  -", t)
