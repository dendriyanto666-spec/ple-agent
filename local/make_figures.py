#!/usr/bin/env python3
"""Builds the three writeup figures from real run artifacts (no hand numbers).

Inputs (all produced by local/run_task.py + the graders):
  runs/<id>/record.json  -- tokens, wall time, calls, status
  runs/<id>/grade.json   -- per-criterion rubric grades (rubric tasks)
  runs/<id>/grade.stdout.txt -- checks metrics (checks tasks)
  runs/<id>/task.txt     -- task id written by this script's consumer

Output: docs/figures/{architecture,score_vs_cost,failure_breakdown}.svg

Usage: python3 local/make_figures.py
"""
from __future__ import annotations

import json
import math
import os
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
RUNS = ROOT / "runs"
OUT = ROOT / "docs" / "figures"

BG = "#11161d"
FG = "#e8eef5"
DIM = "#8fa3b8"
ACC = "#4fb3ff"
WARN = "#ffb454"
BAD = "#ff5d5d"
OK = "#4fd18b"


def esc(s):
    return (str(s).replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;"))


def text(x, y, s, size=12, fill=FG, anchor="start", weight="normal"):
    return (f'<text x="{x:.1f}" y="{y:.1f}" font-family="Inter,Segoe UI,Helvetica,Arial" '
            f'font-size="{size}" fill="{fill}" text-anchor="{anchor}" '
            f'font-weight="{weight}">{esc(s)}</text>')


def rect(x, y, w, h, fill="none", stroke=DIM, rx=6, sw=1.2, dash=None):
    d = f' stroke-dasharray="{dash}"' if dash else ""
    return (f'<rect x="{x:.1f}" y="{y:.1f}" width="{w:.1f}" height="{h:.1f}" rx="{rx}" '
            f'fill="{fill}" stroke="{stroke}" stroke-width="{sw}"{d}/>')


def svg(width, height, body):
    return (f'<svg xmlns="http://www.w3.org/2000/svg" width="{width}" height="{height}" '
            f'viewBox="0 0 {width} {height}"><rect width="{width}" height="{height}" '
            f'fill="{BG}"/>' + "\n".join(body) + "</svg>")


def contaminated_runs() -> set:
    """Runs the ledger flags as having read their own grader: not measurements."""
    ledger = RUNS / "ledger.jsonl"
    if not ledger.exists():
        return set()
    out = set()
    for line in ledger.read_text().splitlines():
        if not line.strip():
            continue
        try:
            r = json.loads(line)
        except ValueError:
            continue
        if r.get("contaminated"):
            out.add(r.get("run_id"))
    return out


# `ifcgate*` arms are endpoint diagnostics, not measurements: they stalled on
# the proxy, never wrote a file, and graded the task's own 1,098-byte stub
# (EXTRACTION_FAILED / no_buildings). Plotting their 0.0 would report an
# infrastructure stall as a model score. Same rule as scratch/agg85.py.
DIAGNOSTIC_PREFIX = ("ifcgate",)


def is_diagnostic(run_id: str) -> bool:
    return str(run_id).startswith(DIAGNOSTIC_PREFIX)


def runs_data():
    out = []
    skip = contaminated_runs()
    for d in sorted(RUNS.iterdir()):
        if not d.is_dir():
            continue
        if d.name.startswith(("smoke", "canary")):
            continue  # probe runs, not measurements
        if d.name in skip:
            continue  # this run read its own grader; see ledger.jsonl

        rec = d / "record.json"
        if not rec.exists():
            continue
        try:
            r = json.loads(rec.read_text())
        except ValueError:
            continue
        usage = [u for u in r.get("usage", []) if u.get("type") == "usage"]
        tokens_in = sum(u.get("input_tokens", 0) for u in usage)
        tokens_out = sum(u.get("output_tokens", 0) for u in usage)
        score = None
        grade = d / "grade.json"
        if grade.exists():
            try:
                g = json.loads(grade.read_text())
                score = g.get("reward", g.get("combined_score", g.get("score")))
            except ValueError:
                pass
        if score is None:
            metrics = d / "bench" / "metrics.json"
            if metrics.exists():
                try:
                    score = json.loads(metrics.read_text()).get("combined_score")
                except ValueError:
                    pass
            if score is None and (d / "grade.stdout.txt").exists():
                try:
                    score = json.loads((d / "grade.stdout.txt").read_text()).get("combined_score")
                except ValueError:
                    pass
        score = (r.get("score") if r.get("score") is not None else score)
        out.append({
            "id": r.get("run_id", d.name),
            "task": r.get("task", "?"),
            "score": score,
            "in": tokens_in,
            "out": tokens_out,
            "calls": len(usage),
            "wall": r.get("wall_seconds") or 0,
            "status": r.get("status"),
        })
    # The ledger is the durable record (a run dir may be re-used or its
    # record.json lost when a session dies mid-run); merge it in by run id.
    ledger = RUNS / "ledger.jsonl"
    have = {row["id"] for row in out}
    if ledger.exists():
        for line in ledger.read_text().splitlines():
            try:
                l = json.loads(line)
            except ValueError:
                continue
            if l.get("run_id") in have or l.get("score") is None:
                continue
            have.add(l["run_id"])
            out.append({
                "id": l["run_id"], "task": l.get("task", "?"),
                "score": l.get("score"), "in": l.get("in_tokens", 0),
                "out": l.get("out_tokens", 0), "calls": l.get("calls", 0),
                "wall": l.get("wall_s") or 0, "status": l.get("exec_status"),
            })
    # Append-only ledger: the last row per run_id wins, and a run flagged
    # `excluded` (fair-play breach) or `contaminated` (disturbed measurement)
    # is dropped from every figure. Ungraded runs are dropped too — the figure
    # plots scores, not attempts.
    led = {}
    if ledger.exists():
        for line in ledger.read_text().splitlines():
            try:
                l = json.loads(line)
            except ValueError:
                continue
            if l.get("run_id"):
                led[l["run_id"]] = l
    keep = []
    for row in out:
        if is_diagnostic(row["id"]):
            continue
        l = led.get(row["id"])
        if l is not None:
            if l.get("excluded") or l.get("contaminated") or l.get("score") is None:
                continue
            row["score"] = l["score"]
        keep.append(row)
    return keep


# ---------------------------------------------------------------- fig 1 ----

def architecture():
    W, H = 980, 560
    b = []
    b.append(text(28, 40, "PLE harness: plan-work-verify, one task at a time", 20, FG, weight="600"))
    b.append(text(28, 64, "serve.py speaks the serve-v1 websocket protocol inside a 2 CPU / 4 GB container.",
                  13, DIM))

    # protocol box
    b.append(rect(28, 88, 250, 96, "#161d26", DIM))
    b.append(text(44, 114, "Evaluator", 14, FG, weight="600"))
    b.append(text(44, 136, "exec / read_file / write_file", 11, DIM))
    b.append(text(44, 154, "log / usage / done", 11, DIM))
    b.append(text(44, 172, "time limit per task", 11, DIM))

    # roles
    roles = [
        ("Planner", "reads the task, indexes the corpus,", "writes the plan (10% of budget)", 88, ACC),
        ("Worker", "builds the deliverable with bash +", "python; tools are read-only helpers", 232, OK),
        ("Verifier", "fresh context; opens the deliverable", "replies PASS or a gap list", 376, WARN),
    ]
    for name, l1, l2, y, col in roles:
        b.append(rect(300, y, 300, 110, "#161d26", col, sw=1.6))
        b.append(text(316, y + 28, name, 15, col, weight="600"))
        b.append(text(316, y + 50, l1, 11.5, FG))
        b.append(text(316, y + 68, l2, 11.5, FG))
        b.append(text(316, y + 90, "same model, own conversation", 10.5, DIM))

    b.append(f'<path d="M278 136 L300 143" stroke="{DIM}" stroke-width="1.2" marker-end="url(#a)"/>')
    b.append(f'<path d="M600 143 L628 143 L628 287 L600 287" stroke="{DIM}" stroke-width="1.2" fill="none" marker-end="url(#a)"/>')
    b.append(f'<path d="M600 287 L628 287 L628 431 L600 431" stroke="{DIM}" stroke-width="1.2" fill="none" marker-end="url(#a)"/>')
    b.append(f'<path d="M600 431 L628 431 L628 470 L450 470 L450 342" stroke="{WARN}" stroke-width="1.2" fill="none" stroke-dasharray="5 4" marker-end="url(#a)"/>')
    b.append(text(636, 404, "gap list", 10.5, WARN))
    b.append(text(636, 388, "(≤ 2 fix rounds)", 10.5, DIM))

    # tools
    tools = [
        ("bash", "shell in the task world"),
        ("read_file / write_file", "text files"),
        ("look", "one image to a vision model"),
        ("search_docs", "BM25 over PDF/DOCX/XLSX/EML/CSV"),
        ("digest_doc", "bounded structured view"),
    ]
    b.append(rect(28, 210, 250, 250, "#161d26", DIM))
    b.append(text(44, 236, "Tools", 14, FG, weight="600"))
    for i, (n, d) in enumerate(tools):
        y = 262 + i * 38
        b.append(text(44, y, n, 11.5, ACC if i >= 3 else FG))
        b.append(text(44, y + 15, d, 10.5, DIM))
    b.append(text(44, 448, "planner + verifier get read-only tools", 10, DIM))

    # gates
    b.append(rect(640, 88, 312, 96, "#161d26", BAD))
    b.append(text(656, 114, "Grading (hidden)", 14, BAD, weight="600"))
    b.append(text(656, 136, "checks: deterministic gates", 11, FG))
    b.append(text(656, 154, "rubric: 48 weighted criteria", 11, FG))
    b.append(text(656, 172, "one failed hard gate caps the score", 10.5, DIM))

    b.append(text(28, 528, "Budget split: plan 10% · work until 25% remains · "
                           "verify + up to 2 fix rounds in the last 25%", 11.5, DIM))
    b = [f'<defs><marker id="a" viewBox="0 0 10 10" refX="9" refY="5" markerWidth="6" '
         f'markerHeight="6" orient="auto"><path d="M0 0 L10 5 L0 10 z" fill="{DIM}"/></marker></defs>'] + b
    return svg(W, H, b)


# ---------------------------------------------------------------- fig 2 ----

def score_vs_cost(data):
    pts = [d for d in data if d["in"] > 0 and d["score"] is not None]
    W, H = 900, 520
    L, R, T, B = 90, 40, 82, 90
    pw, ph = W - L - R, H - T - B
    xs = [d["in"] / 1e6 for d in pts] or [1]
    xmax = max(xs) * 1.15
    b = [text(28, 40, "Score vs. prompt cost, real pilot runs", 20, FG, weight="600"),
         text(28, 64, "x = input tokens billed (M, cache reads included) · y = task score", 12, DIM)]
    for i in range(5):
        x = L + pw * i / 4
        b.append(f'<line x1="{x:.1f}" y1="{T}" x2="{x:.1f}" y2="{T + ph}" stroke="#25303c"/>')
        b.append(text(x, T + ph + 20, f"{xmax * i / 4:.1f}", 11, DIM, "middle"))
    for i in range(6):
        y = T + ph - ph * i / 5
        b.append(f'<line x1="{L}" y1="{y:.1f}" x2="{L + pw}" y2="{y:.1f}" stroke="#25303c"/>')
        b.append(text(L - 10, y + 4, f"{i / 5:.1f}", 11, DIM, "end"))
    b.append(text(L + pw / 2, H - 34, "input tokens (millions, cached reads included)", 12, DIM, "middle"))
    b.append(f'<text x="24" y="{T + ph / 2}" font-size="12" fill="{DIM}" text-anchor="middle" '
             f'transform="rotate(-90 24 {T + ph / 2})">score</text>')
    colours = {"data-hall-mep-routing": BAD, "fire-test-validation-memo": ACC}
    # Label a readable subset only: the pilots, the best two, the cheapest run
    # that clears the gate, and one zero.  Every other run is still plotted, and
    # the caption says how many are unlabelled -- 40 dots with 40 labels overlap.
    scored = sorted([d for d in pts if d["score"] is not None], key=lambda d: -d["score"])
    above = sorted([d for d in pts if (d["score"] or 0) >= 0.138], key=lambda d: d["in"])
    keep = {d["id"] for d in pts if d["id"].startswith("pilot")}
    keep |= {d["id"] for d in scored[:2]}
    if above:
        keep.add(above[0]["id"])
    zeros = [d for d in pts if d["score"] == 0]
    if zeros:
        keep.add(max(zeros, key=lambda d: d["in"])["id"])
    placed = []
    for d in pts:
        x = L + pw * (d["in"] / 1e6) / xmax
        y = T + ph - ph * (d["score"] or 0)
        col = colours.get(d["task"], OK)
        b.append(f'<circle cx="{x:.1f}" cy="{y:.1f}" r="7" fill="{col}" stroke="{BG}" stroke-width="1.5"/>')
        if d["id"] not in keep:
            continue
        label = f'{d["id"]}  {d["score"]:.3f}' if d["score"] is not None else d["id"]
        w = 6.2 * len(label)
        right = x > L + pw * 0.62
        lx, anchor = (x - 14, "end") if right else (x + 14, "start")
        bx = lx - w if right else lx
        # Stack a label out of the way rather than dropping it: try below, above,
        # then further out, and only skip if the plot has no free slot.
        for dy in (0, 16, -16, 32, -32):
            by = y + dy
            if by < T + 6 or by > T + ph + 6:
                continue
            if any(not (bx + w + 4 < px or bx - 4 > px + pwid or by + 14 < py or by - 30 > py) for px, pwid, py in placed):
                continue
            placed.append((bx, w, by))
            b.append(text(lx, by - 10, label, 11.5, FG, anchor))
            b.append(text(lx, by + 6, f'{d["in"]/1e6:.1f} M in · {d["wall"]/60:.0f} min', 10.5, DIM, anchor))
            break
    b.append(f'<circle cx="{L + 12}" cy="{H - 56}" r="6" fill="{BAD}"/>')
    b.append(text(L + 24, H - 52, "routing (vision) task", 11, DIM))
    b.append(f'<circle cx="{L + 168}" cy="{H - 56}" r="6" fill="{ACC}"/>')
    b.append(text(L + 180, H - 52, "memo (text) task", 11, DIM))
    b.append(f'<circle cx="{L + 296}" cy="{H - 56}" r="6" fill="{OK}"/>')
    b.append(text(L + 308, H - 52, f"dev set + pilot arms, {len(pts)} runs, {len(placed)} labelled", 11, DIM))
    b.append(text(L, H - 8, "Purpose: place every harness change on this plane. "
                            "A change that moves left without moving down is the only kind we ship.",
              11, DIM))
    return svg(W, H, b)


# ---------------------------------------------------------------- fig 3 ----

BUCKETS = [
    ("omits a required item", r"does not (?:state|address|establish|compare|retain|mention|quantify|"
                              r"identify|report|explain|give|list|apply|use)"
                              r"|omits|fails to (?:state|address|compare|establish)|leaves out|"
                              r"never (?:states|mentions|addresses)|is not stated|not named"),
    ("other", None),
    ("deliverable missing", r"no (?:such )?(?:file|deliverable|section)|missing (?:file|deliverable)|"
                            r"not present|absent"),
    ("wrong judgement", r"opposite|contradict|expressly (?:accepts|declines|leaves)|"
                        r"concludes the opposite|misreads|inverts"),
    ("form or headings", r"heading|section|format|layout|table form|structure"),
    ("wrong number carried", r"\$[\d,]+ ?(?:but|rather)|but the memo states|quantity for|"
                             r"states \$[\d,]+|should be \$[\d,]+|instead of \$?[\d,.]+"),
]


def bucket(reason):
    """Keyword bucket for one judge-written failure reason (same rule order as before)."""
    r = (reason or "").lower()
    for name, pat in BUCKETS:
        if pat and re.search(pat, r):
            return name
    return "other"


def dev_failures():
    """Every failed criterion on every rubric-family dev run, bucketed by reason."""
    rows = [json.loads(l) for l in (RUNS / "ledger.jsonl").read_text().splitlines() if l.strip()]
    latest = {}
    for x in rows:
        latest[x.get("run_id")] = x          # last row per run_id wins (re-grades, flags)
    runs = [x for x in latest.values()
            if x.get("family") in ("rubric", "rendered_rubric")
            and x.get("score") is not None
            and "pilot" not in x.get("run_id", "")
            and not is_diagnostic(x.get("run_id", ""))
            and not (x.get("excluded") or x.get("contaminated"))]
    counts, n, used = {}, 0, 0
    for r in runs:
        g = RUNS / r["run_id"] / "grade.json"
        if not g.exists():
            continue
        used += 1
        for x in json.loads(g.read_text()).get("grades", []):
            if x.get("passed"):
                continue
            n += 1
            k = bucket(x.get("reason"))
            counts[k] = counts.get(k, 0) + 1
    return counts, n, used


def failure_breakdown(data):
    W, H = 980, 600
    counts, dnfail, dnruns = dev_failures()
    b = [text(28, 40, "Where the points went: omission, not arithmetic", 20, FG, weight="600"),
         text(28, 64, "left: criteria the judge failed on the pilot memo · "
                      f"right: every failed criterion on the {dnruns} dev-set rubric runs", 12, DIM)]
    g = RUNS / "pilot2-a" / "grade.json"
    if g.exists():
        grades = json.loads(g.read_text())["grades"]
        fails = [(i, x) for i, x in enumerate(grades) if not x.get("passed")]
        total = sum(x.get("weight", 0) for x in grades)
        got = sum(x.get("weight", 0) for x in grades if x.get("passed"))
        b.append(text(28, 96, f"pilot 2: passed {got:.0f} / {total:.0f} weighted points "
                              f"({len(grades) - len(fails)} of {len(grades)} criteria)", 13, OK))
        y0, maxw = 140, max([x.get("weight", 0) for _, x in fails] + [1])
        for n, (i, x) in enumerate(fails):
            y = y0 + n * 66
            w = 330 * x.get("weight", 0) / maxw
            b.append(text(28, y + 4, f"#{i}", 12, DIM))
            b.append(rect(58, y - 10, w, 16, BAD + "55", BAD, rx=3))
            b.append(text(58 + w + 8, y + 4, f"w{x.get('weight', 0):.0f}", 11.5, WARN))
            b.append(text(58, y + 22, x.get("reason", "")[:62], 10.5, FG))
        lost = sum(x.get("weight", 0) for _, x in fails)
        b.append(text(28, H - 96, f"lost {lost:.0f} points to {len(fails)} criteria",
                      12, DIM))

    b.append(text(520, 96, f"dev set: {dnfail} failed criteria over {dnruns} rubric runs",
                  13, OK))
    y0, maxc = 140, max(list(counts.values()) + [1])
    order = ["omits a required item", "other", "deliverable missing", "wrong judgement",
             "form or headings", "wrong number carried"]
    for n2, k in enumerate(order):
        c = counts.get(k, 0)
        if not c:
            continue
        y = y0 + n2 * 52
        w = 330 * c / maxc
        b.append(rect(520, y - 12, w, 22, ACC + "44", ACC, rx=3))
        b.append(text(520 + w + 8, y + 4, f"{c}", 12, FG, weight="600"))
        b.append(text(520, y + 20, k, 11, FG))
        b.append(text(520 + 22, y + 20, "", 11, DIM))
    b.append(text(520, H - 60, "counts only — rubric weights differ per task and do not add up",
                  10.5, DIM))
    b.append(text(28, H - 24, f"Which metric moves: {counts.get('omits a required item', 0)} of {dnfail} "
                              f"failed criteria are a required statement never made; "
                              f"{counts.get('wrong number carried', 0)} are a wrong number.", 11.5, DIM))
    return svg(W, H, b)


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    skip = contaminated_runs()
    data = [d for d in runs_data() if d["id"] not in skip]
    print(f"plotting {len(data)} runs ({len(skip)} excluded as contaminated: {sorted(skip)})")
    (OUT / "architecture.svg").write_text(architecture())
    (OUT / "score_vs_cost.svg").write_text(score_vs_cost(data))
    (OUT / "failure_breakdown.svg").write_text(failure_breakdown(data))
    (ROOT / "docs" / "runs_snapshot.json").write_text(json.dumps(data, indent=1))
    for d in data:
        print(f'{d["id"]:12s} {d["task"]:28s} score={d["score"]} in={d["in"]/1e6:.2f}M '
              f'out={d["out"]/1e3:.0f}k calls={d["calls"]} wall={d["wall"]/60:.0f}min')
    print("wrote", OUT)


if __name__ == "__main__":
    main()
