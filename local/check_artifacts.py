"""Check artifacts/ against the rules in ple-kit/docs/artifacts.md.

The kit's own reviewer (`python -m kit artifacts`) needs python-dotenv, which is
not installable in this VM, so this reproduces the checks that matter for the
review: layout, declared deliverables, sizes, symlinks, and manifest agreement.
"""

from __future__ import annotations

import hashlib
import json
import os
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
ART = ROOT / "ple-agent" / "artifacts"
DEVSET = ROOT / "ple-kit" / "eval" / "dev_set.yaml"

MAX_MESSAGE = 1 << 20
MAX_FILE = 256 << 20
MAX_TOTAL = 512 << 20
MOUNTS = ("/filesystem", "/app/files")


def parse_devset(path: Path) -> dict[str, dict]:
    out: dict[str, dict] = {}
    cur = None
    for line in path.read_text(encoding="utf-8").splitlines():
        m = re.match(r"^- id:\s*(\S+)\s*$", line)
        if m:
            cur = m.group(1)
            out[cur] = {"deliverables": [], "final_message": False}
            continue
        if cur is None:
            continue
        m = re.match(r"^\s+deliverables:\s*\[(.*)\]\s*$", line)
        if m:
            out[cur]["deliverables"] = [
                s.strip().strip("'\"") for s in m.group(1).split(",") if s.strip()
            ]
            continue
        m = re.match(r"^\s+final_message:\s*(true|false)\s*$", line)
        if m:
            out[cur]["final_message"] = m.group(1) == "true"
    return out


def blob(path: Path) -> str:
    h = hashlib.sha1(b"blob %d\x00" % path.stat().st_size)
    with open(path, "rb") as fh:
        for chunk in iter(lambda: fh.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def covered(container_path: str, deliverables: list[str]) -> bool:
    for d in deliverables:
        for mount in MOUNTS:
            if d.rstrip("/") == mount:
                if container_path.startswith(mount + "/"):
                    return True
            elif d.startswith(mount + "/"):
                want = d[len(mount) + 1:].rstrip("/")
                if container_path == f"{mount}/{want}" or container_path.startswith(f"{mount}/{want}/"):
                    return True
    return False


def main() -> int:
    problems: list[str] = []
    devset = parse_devset(DEVSET)
    if not ART.is_dir():
        print("no artifacts/ directory")
        return 1
    man_path = ART / "manifest.json"
    manifest = json.loads(man_path.read_text()) if man_path.is_file() else None
    if manifest is None:
        problems.append("manifest.json missing")
    elif manifest.get("format") != 1:
        problems.append(f"manifest format {manifest.get('format')!r} != 1")

    dirs = sorted(p.name for p in ART.iterdir() if p.is_dir())
    total = 0
    for task in dirs:
        d = ART / task
        meta = devset.get(task)
        if meta is None:
            problems.append(f"{task}: not a dev-set task")
            continue
        msg = d / "final_message.md"
        if meta["final_message"] and not msg.is_file():
            problems.append(f"{task}: final_message.md missing but declared")
        if msg.is_file() and msg.stat().st_size > MAX_MESSAGE:
            problems.append(f"{task}: final_message.md over 1 MiB")
        listed = set()
        entry = (manifest or {}).get("tasks", {}).get(task)
        if entry is None:
            problems.append(f"{task}: no manifest entry")
        files_root = d / "files"
        n = 0
        for dirpath, dirnames, filenames in os.walk(d):
            for name in dirnames + filenames:
                p = Path(dirpath) / name
                if p.is_symlink():
                    problems.append(f"{task}: symlink {p.relative_to(d)}")
            for name in filenames:
                p = Path(dirpath) / name
                size = p.stat().st_size
                total += size
                n += 1
                if size > MAX_FILE:
                    problems.append(f"{task}: {p.relative_to(d)} over 256 MiB")
                if files_root in p.parents:
                    rel = p.relative_to(files_root).as_posix()
                    container = "/" + rel
                    listed.add(rel)
                    if not covered(container, meta["deliverables"]):
                        problems.append(f"{task}: {rel} outside the declared deliverables")
                    if entry and rel not in entry.get("files", {}):
                        problems.append(f"{task}: {rel} not in manifest")
                        continue
                    if entry and blob(p) != entry["files"].get(rel):
                        problems.append(f"{task}: {rel} blob differs from manifest")
        if entry:
            for rel in entry.get("files", {}):
                if rel not in listed:
                    problems.append(f"{task}: manifest lists missing {rel}")
        empty_msg = msg.is_file() and msg.stat().st_size == 0
        print(f"{task:44s} {n:3d} file(s)  msg={msg.stat().st_size if msg.is_file() else 0:6d} B"
              + ("  EMPTY MESSAGE" if empty_msg else ""))
    if total > MAX_TOTAL:
        problems.append(f"artifacts total {total / 1e6:.0f} MB over 512 MiB")

    print(f"\n{len(dirs)} task(s), {total / 1e6:.1f} MB")
    if problems:
        print(f"{len(problems)} problem(s):")
        for p in problems[:40]:
            print("  -", p)
        return 1
    print("manifest and layout agree; no problems found")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
