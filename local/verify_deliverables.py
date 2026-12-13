"""Open every exported deliverable and prove it is a valid file of its type.

The kit checks layout and manifest, not whether a docx is a readable docx or an
IFC file parses. This walks ple-agent/artifacts/**, and for each file reports
empty files, non-UTF-8 text, broken ZIP-based Office files and IFC files that
ifcopenshell refuses. Run with venv-ifc/bin/python.
"""
import pathlib
import sys
import zipfile

ART = pathlib.Path("ple-agent/artifacts")
OFFICE = {".docx", ".xlsx", ".pptx"}
TEXT = {".md", ".txt", ".csv", ".json", ".py", ".yaml", ".yml", ".svg"}
problems = []
counts = {"ifc": 0, "office": 0, "text": 0, "zip": 0, "pdf": 0, "other": 0}

try:
    import ifcopenshell
except Exception as exc:  # pragma: no cover
    ifcopenshell = None
    print(f"! ifcopenshell unavailable: {exc}")

try:
    import pypdf as PDFLIB
except Exception:
    try:
        import PyPDF2 as PDFLIB
    except Exception:
        PDFLIB = None

for f in sorted(p for p in ART.rglob("*") if p.is_file()):
    if "files/" not in str(f):
        continue  # final_message.md / manifest.json handled by the kit
    size = f.stat().st_size
    suffix = f.suffix.lower()
    if size == 0:
        problems.append(f"EMPTY {f}")
        continue
    if suffix in OFFICE:
        counts["office"] += 1
        try:
            with zipfile.ZipFile(f) as z:
                bad = z.testzip()
            if bad:
                problems.append(f"CORRUPT-ZIP {f}: {bad}")
        except Exception as exc:
            problems.append(f"NOT-A-ZIP {f}: {exc}")
    elif suffix == ".ifc":
        counts["ifc"] += 1
        if ifcopenshell is None:
            continue
        try:
            model = ifcopenshell.open(str(f))
            n = len(list(model))
            if n == 0:
                problems.append(f"EMPTY-IFC {f}")
        except Exception as exc:
            problems.append(f"BAD-IFC {f}: {type(exc).__name__}: {exc}")
    elif suffix in TEXT:
        counts["text"] += 1
        try:
            body = f.read_text(encoding="utf-8")
        except UnicodeDecodeError as exc:
            problems.append(f"NOT-UTF8 {f}: {exc}")
            continue
        if len(body.strip()) < 16:
            problems.append(f"TOO-SHORT {f}: {len(body)} bytes")
    elif suffix == ".zip":
        counts["zip"] += 1
        try:
            with zipfile.ZipFile(f) as z:
                bad = z.testzip()
                names = z.namelist()
            if bad:
                problems.append(f"CORRUPT-ZIP {f}: {bad}")
            if not names:
                problems.append(f"EMPTY-ZIP {f}")
        except Exception as exc:
            problems.append(f"NOT-A-ZIP {f}: {exc}")
    elif suffix == ".pdf":
        counts["pdf"] += 1
        head = f.open("rb").read(5)
        tail = f.open("rb").read()[-2048:]
        if not head.startswith(b"%PDF"):
            problems.append(f"BAD-PDF-HEADER {f}: {head!r}")
        if b"%%EOF" not in tail:
            problems.append(f"TRUNCATED-PDF {f}: no %%EOF in last 2 KB")
        if PDFLIB is not None:
            try:
                reader = PDFLIB.PdfReader(str(f))
                if len(reader.pages) < 1:
                    problems.append(f"NO-PAGES {f}")
            except Exception as exc:
                problems.append(f"BAD-PDF {f}: {type(exc).__name__}: {exc}")
    else:
        counts["other"] += 1

print(f"checked ifc={counts['ifc']} office={counts['office']} pdf={counts['pdf']} "
      f"zip={counts['zip']} text={counts['text']} other={counts['other']}")
print(f"pdf parser: {'pypdf' if PDFLIB else 'header/EOF only'}")
print(f"{len(problems)} problem(s)")
for p in problems:
    print("  " + p)
sys.exit(1 if problems else 0)
