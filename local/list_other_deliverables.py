"""What are the 'other' deliverables, and are they non-trivial?"""
import collections
import pathlib

ART = pathlib.Path("ple-agent/artifacts")
known = {".docx", ".xlsx", ".pptx", ".md", ".txt", ".csv", ".json", ".py",
         ".yaml", ".yml", ".svg", ".ifc"}
agg = collections.defaultdict(list)
for f in sorted(ART.rglob("*")):
    if f.is_file() and "files/" in str(f) and f.suffix.lower() not in known:
        agg[f.suffix.lower() or "<none>"].append((f.stat().st_size, str(f.relative_to(ART))))
for suf, items in sorted(agg.items()):
    sizes = sorted(s for s, _ in items)
    print(f"{suf:8s} {len(items):2d} file(s)  min={sizes[0]} max={sizes[-1]}")
    for s, p in items[:3]:
        print(f"         {s:>9} {p}")
