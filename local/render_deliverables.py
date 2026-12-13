"""Stage a rubric task's declared renderings from the deliverable on disk.

Dev tooling only, never shipped. The official verifier never reads the
deliverable itself: the container's shutdown step renders it (Word -> PDF text,
the document's comments, the apps' database diff) and the judge reads those
renderings. This reproduces the parts that need no app container -- the
document's text and its comments -- so a local `grade_rubric.py` run can score
the trial instead of reading NOT DELIVERED.

A declared rendering this cannot make is left *unlogged*, which the verifier
reads as "never attempted" (rendering_failures): criteria that read it fail as
unevidenced, and the trial is still measured. Logging an attempt that produced
nothing would be read as a conversion that failed on our side, and the trial
would not be measured at all -- the honest outcome, but a useless one when the
missing rendering comes from a step this harness cannot run.

Usage:
  python3 local/render_deliverables.py --run-id dev2-x --task y
"""

from __future__ import annotations

import argparse
import json
import shutil
import subprocess
import sys
import zipfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "ple-agent"))

import docdigest  # noqa: E402  (stdlib-only text extraction: docx, pdf, xlsx)

WORLD_ROOTS = ("", "output")          # where a deliverable may land in the world
SOURCES = (".docx", ".doc", ".md", ".pdf", ".txt", ".rtf", ".odt")


def declared(task_dir: Path) -> list[str]:
    """The rendering names the task's criteria read (verify.declared_renderings)."""
    # verify.py's TASK_DIR is the tests/ folder, so the rubric lives there
    for base in (task_dir / "tests", task_dir):
        path = base / "grader" / "criteria.json"
        if path.is_file():
            break
    else:
        return []
    crit = json.loads(path.read_text(encoding="utf-8"))
    names = {r for c in crit.get("criteria", []) for r in (c.get("renderings") or [])}
    return sorted(n + ".txt" if n.lower().endswith(".pdf") else n
                  for n in names if n.lower().endswith((".pdf", ".txt")))


def find_source(world: Path, stem: str) -> Path | None:
    """The delivered file a rendering was to be made from, if it is there.

    A deliverable can land anywhere the engineer chose, not just the root: the
    estimate memo went to `Correspondence/Client/`, so the search is recursive
    and prefers the shallowest exact-name match.
    """
    found = []
    for suffix in SOURCES:
        for cand in world.rglob(f"{stem}*{suffix}"):
            if cand.is_file() and not cand.is_symlink():
                found.append(cand)
    if not found:
        return None
    found.sort(key=lambda p: (len(p.relative_to(world).parts), p.name != f"{stem}{p.suffix}", str(p)))
    return found[0]


def text_of(path: Path) -> str:
    """The document's text, as the verifier's PDF-to-text step would give it."""
    data = path.read_bytes()
    parts = docdigest.sections(path.name, data)
    if parts:
        return "\n\n".join(text for _, text in parts)
    return data.decode("utf-8", "replace")


def comments_of(path: Path) -> str:
    """The Word comments and tracked changes, when the file is a Word package.

    Only the comment parts: the document body reaches the judge through the PDF
    text rendering, and repeating it here would double its weight.
    """
    try:
        with zipfile.ZipFile(path) as zf:
            names = [n for n in zf.namelist()
                     if n.startswith("word/") and "comment" in n and n.endswith(".xml")]
            parts = []
            for name in sorted(names):
                body = zf.read(name).decode("utf-8", "replace")
                text = docdigest._xml_text(body).strip()
                if text:
                    parts.append(f"== {name}\n{text}")
            return "\n\n".join(parts) if parts else "(the document carries no comments)"
    except (zipfile.BadZipFile, OSError) as exc:
        return f"(not a Word package: {exc})"


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--run-id", required=True)
    ap.add_argument("--task", required=True)
    a = ap.parse_args()

    run_dir = ROOT / "runs" / a.run_id
    task_dir = ROOT / "dataset" / "tasks" / a.task
    world = run_dir / "files"
    rend = run_dir / "verifier" / "renderings"
    if not world.is_dir():
        print("no files/ under", run_dir)
        return 2
    wanted = declared(task_dir)
    if not wanted:
        print("no declared renderings:", a.task)
        return 0
    rend.mkdir(parents=True, exist_ok=True)
    log = []
    made = []
    for name in wanted:
        out = rend / name
        if out.is_file():
            made.append(name)
            continue
        if name.lower().endswith("_comments.txt"):
            stem = name[: -len("_comments.txt")]
            src = find_source(world, stem)
            if src and src.suffix.lower() in (".docx", ".doc", ".odt"):
                out.write_text(comments_of(src), encoding="utf-8")
                made.append(name)
                log.append(f"== docx_to_comments_and_changes: {src.name} -> {name}")
                log.append(f"== status 0 for {name}")
            continue
        stem = name[: -len(".pdf.txt")] if name.lower().endswith(".pdf.txt") else Path(name).stem
        src = find_source(world, stem)
        if src:
            out.write_text(text_of(src), encoding="utf-8")
            made.append(name)
            log.append(f"== pdf_to_text: {src.name} -> {name}")
            log.append(f"== status 0 for {name}")
    if log:
        with open(rend / "transform.log", "a", encoding="utf-8") as handle:
            handle.write("\n".join(log) + "\n")
    print(f"{a.task}: made {len(made)}/{len(wanted)} rendering(s): {', '.join(made) or 'none'}")
    print("unmade:", ", ".join(n for n in wanted if n not in made) or "none")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
