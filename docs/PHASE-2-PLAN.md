# Phase 2 plan — a proposal, not started

Status: **waiting for a decision.** The harness proposals below have not been run,
with one exception noted at the end of this section. The
submission package is frozen at `bbafb6a` (29/29 artifacts, writeup 1,998 raw /
1,893 stripped words),
and every change proposed below edits `ple-agent/serve.py` — which changes the
harness tree the artifact manifest pins (`2a7f2b74ea60ff58…`) and makes the
existing artifacts stale. So phase 2 must be run as one unit: edit → run the
batch → re-export with `local/build_artifacts.py` → re-commit.

> Staleness note, 2026-12-02 00:03 UTC: the numbers in this paragraph are from
> the plan's writing date. The harness is now at `f5b85e1` (tree ≠ the manifest's
> `5f9aaf1`), the writeup is 1,998 words, and the ledger holds 87 rows / 77
> scored, mean 0.2445 (re-graded: the grade venv was missing `pycel`/`pandas`/
> `PyMuPDF`, so three scores moved — see `STATE-CARD.md`, "grade venv"). The
> "measured data" paragraph below is the 52-run snapshot of 30 Nov; the
> proposals are unchanged.

Run to date: the verifier-side evidence gate (`PLE_VERIFIER_EVIDENCE=1`, a
verifier told to quote the record line behind each determination) was tried on
`fill-compaction-acceptance` as `dev43-compaction-evidence`: the verifier
rejected the memo and the run repaired it, leaving the score at 0.167 — inside
the 0.130–0.176 band of the five runs before it.

## What the measured data says

29 tasks, 52 scored dev runs, mean 0.2430, median 0.1852 (`devset_stats.py`;
one further run excluded — it read its grader, see `docs/SUBMISSION-READINESS.md`).
Median cost is 8.24 M input tokens a run; the cheapest useful runs are ~3.3 M
(`data-hall-device-takeoff`), the most expensive ~21.9 M (`lv-cable-sizing`).

Two failure classes do **not** need a new model:

1. **The deliverable's own arithmetic disagrees with its own inputs.**
   `engineers-estimate-check` (0.109, 5 of 10 criteria) fails on figures the
   harness could recompute:
   - "The required rounded bond figure is $5,384,000, but the memo states $5,411,000." (w 10)
   - "The required corrected Section 2 subtotal is $1,303,717.70, but the memo states $1,330,930.00." (w 10)
   - "The required quantity for item 2.36 is 10 EA, but the memo states 14 EA." (w 10)
   - "The required item 2.38 amount of $15,083.70 is absent; the memo does not price item 2.38 at all." (w 10)

2. **Required items are silently omitted.**
   `backfeed-energization-reply` (0.164, 6 of 17) misses four 9–10 point
   violations that the task's own inspection record enumerates — Type TC
   cable/raceway, Type USE above-ground enclosure, enamel-strut corrosion
   protection, tracker/inverter remediation. The letter answers the permit
   question and stops.

Both are harness-shaped problems: nothing in the loop obliges the worker to
re-derive a figure or to walk the brief's own enumeration before writing.

## P0 — the serve image has no PDF tools (new, measured)

Found by reading the kit's build contract, not by running the harness. Stage 2
runs the evaluator's image, not this VM, and the two are not the same:

    kit/builder/Dockerfile   FROM debian:bookworm  (no poppler-utils)
    kit/build.py:18          "`install` runs there as root, and /opt/harness
                              is packed"
    kit/stack.py:99          SERVE_DOCKERFILE = FROM {builder} + ADD bundle.tar.gz

`install` runs in a throwaway container; only `/opt/harness` survives into the
serve image. So `apt-get install poppler-utils` in `install` would be discarded,
and the venv at `/opt/harness/venv` is the only place a dependency can live.
Every dev run in the ledger happened on a VM that *does* have `pdftotext`, so the
dev numbers were produced in a richer environment than the one they will be
scored in.

How much that costs, measured on 8 random task PDFs (`scratch/pdf_fallback_probe.py`,
`scratch/pdfium_probe.py`): `docdigest` falls back to its own stdlib parser when
`pdftotext` is missing, and on 3 of the 8 that fallback yields almost nothing.

| file | poppler | stdlib fallback | pdfium |
|---|---|---|---|
| `PXA-2024-0002_Halbray_Commissioning…pdf` | 2,717 | **0** | 1,769 |
| `VD-07_SDS_pack.pdf` | 5,203 | **0** | 5,041 |
| `ERP-9_Engineering_Referral_Procedure.pdf` | 19,071 | **508** | 13,687 |
| other 5 | 13.7 k–217 k | 11.8 k–442 k | similar |
| mean similarity to poppler | 1.00 | **0.56** | **1.00** |

**Status: APPLIED (`5f9aaf1`, manifest re-stamped as `af678ec`).** P0 was written
as an applyable patch, not a paragraph: `scratch/p0-pdfium.patch` (46 lines,
`docdigest.py` + `requirements.txt`) passed `git apply --check` against `bbafb6a`
**without touching the tree**. Applied to a copy of the repo
(`scratch/p0-preview2/`), the offline suite was unchanged — 100 tests, OK, same as
the unpatched baseline — and with `PATH` emptied so `shutil.which("pdftotext")`
fails, i.e. the evaluator's condition, `pdf_text` returns:

    PXA-2024-0002_Halbray_Commissioning…pdf    0 →  1,769 chars
    VD-07_SDS_pack.pdf                         0 →  5,041 chars
    ERP-9_Engineering_Referral_Procedure.pdf 508 → 13,687 chars
    all 8 sampled files: ≥ 1,769 chars, 0 reading nothing, similarity to poppler 1.00

What pdfium gives up is poppler's `-layout` columns, so tables arrive as plain
text rather than aligned rows. That was measured rather than assumed
(`scratch/p0_tokens.py`): token coverage of poppler's output is 0.999 and
**numeric-token coverage is 1.000** — every number and unit survives, which is
what an estimate or a schedule check depends on.

P0 was applied alone rather than waiting for K1/K2: it is the one change whose
benefit does not depend on a model call, its verification is offline, and leaving
it out means the shipped harness reads nothing from some PDFs. The cost is one
re-export, paid here.

## Proposed change (one batch, two knobs) — measured, then dropped

- **K1 — arithmetic self-check.** Extract every dollar figure a paragraph states
  for itself, recompute the total, and block the final message while any figure
  disagrees. Nothing is read from the grader.
- **K2 — coverage self-check.** Enumerate the items the task brief lists and
  require the delivered document to name each one or state why it is out of
  scope.

Both were built (`ple-agent/selfcheck.py`, 18 tests), and then measured **before**
any token was spent on them, over the 29 exported artifacts
(`scratch/selfcheck_precision.py`, no model calls):

| check | result over 29 artifacts |
|---|---|
| K1 arithmetic | **0 findings.** Every delivered document's own totals reconcile. |
| K2 coverage | fires on 3 tasks — all of them the ones whose deliverable is a script or an IFC model, not a document (nothing to check) |

The task these were written for shows why the premise was wrong. On
`engineers-estimate-check` the memo's arithmetic is exact — carried $1,276,934.00
plus net change $53,996.00 equals its stated $1,330,930.00 — and it still scores
0.109, because the four failed items are *published values it never read*: item
2.38 is missing from its tables altogether, and it carries 14 EA for item 2.36
where the schedule publishes 10. That is a reading failure, not a summing one, and
no check on the finished file can see it.

K2 cannot be rescued from the sources either: the codes that would anchor it are
not recoverable as codes. `2.38` appears once in the improvement plans — as a
rainfall depth ("2.38 in., 100-yr 6-hr"), not as an item number — so a coverage
check built on source codes would fire on a hydrology figure and miss the item.

Both ship **off by default** (`PLE_SELFCHECK=1` enables them, document
extensions only), and the five-task batch below is **not run**: ≈43 M tokens
would have bought a lever that cannot reach the failure.

## Batch order and budget (superseded)

The table survives as the record of what was planned; the batch it describes was
cancelled by the measurement above. Baselines were the best scored run to date.

| # | task | baseline | cost | why it was first |
|---|---|---|---|---|
| 1 | `engineers-estimate-check` | 0.109 | 4.5 M | four 10-point items are arithmetic; the cleanest test of K1 |
| 2 | `backfeed-energization-reply` | 0.164 | 9.8 M | cleanest test of K2 (four 9–10 point omissions) |
| 3 | `fill-compaction-acceptance` | 0.157 | 8.3 M | disposition error; tests whether K2 helps when the item *is* named but mis-decided |
| 4 | `les-mesh-resolution` | 0.209 | 11.4 M | mid-table control, rubric family |
| 5 | `eor-review-corrections` | 0.225 | 9.1 M | verifier family, different checker path |

Success criterion was fixed in advance: at least two of the five tasks gain ≥0.10
over baseline. The measurement replaced the question: with no findings at all,
the ceiling of K1/K2 on this task set is zero before variance is considered.

## What replaces it — the citation arm

The failure the evidence does show is substitution: the worker writes its own
quantity or subtotal where the source publishes one. That cannot be checked after
the fact, so the rule goes in front of the worker while it reads
(`CITE_RULE` in `serve.py`, arm switched by `PLE_CITE=1`):

> Every number must be copied from a named source — file, sheet, row or item — or
> derived by arithmetic shown in the deliverable. Where a source publishes a
> quantity, unit price or amount, use it as published; never substitute an
> estimate. Where a register or schedule is the spine of the job, every line of it
> appears or is named as out of scope with the reason.

One task first (`engineers-estimate-check`, 4.5 M, the run that produced the
diagnosis), then the other four only if the score moves. Same success criterion,
same revert rule.

**Result — the citation arm (1 run): 0.10869565217391304.** Identical to the
baseline's 0.1087 (5.0/46.0), the same ten items passing and failing, at 5.98 M
input tokens and 2,126 s against 4.50 M and 649 s (+33 % tokens, 3.3× wall). The
memo changed shape — it quotes the schedule line, prices item 2.38, shows per-line
arithmetic — and the score did not move, because the four heavy items are
quantities the rubric derives and the sources never publish. **Positive result on
the criterion: zero. Arm not extended.**

## What the citation arm's text pointed at — the count arm

Its own memo counted **10 manholes** and still carried **14 EA**, having invented
the rule "no plan dimension, so the carried quantity stands". The failure was not
provenance; it was the agent overruling its own count. `COUNT_RULE`
(`PLE_COUNT=1`) states that a schedule line is extended by the noun its own
description names, that a differing count is a finding to report, and that no rule
preserving a carried quantity may be invented where the documents are silent.

| task | baseline | COUNT arm | Δ | tokens |
|---|---|---|---|---|
| `engineers-estimate-check` (rubric) | 0.1087 | **0.5435** | **+0.435** | 6.56 M in, 2,191 s |
| `data-hall-device-takeoff` (checks) | 0.1739 | 0.1739 | 0.000 | 3.64 M in, p 10/23 both |
| `lv-cable-sizing` (harbor) | 0.3415 | **0.1962** | **−0.145** | 7.10 M in, hard_pass 1.0 → 0.0 |

One run each. The rule cuts both ways and the mechanism is visible in each case:
it wins where the schedule was read and a line was mis-extended (2.36 → 10 EA,
2.38 → $15,083.70 = 22.02 VF, both derived rather than copied), does nothing where
the count lives in a drawing the text-only model cannot read, and loses where its
new count contradicts a hard compliance gate it had been passing (per-bundle diff:
family F21 flips to failed on all 22 bundles, F05 on 2, F02/F06/F15 on 3 each,
nothing gained; engineered items 29 → 24). Net across three
tasks: +0.29 on the sum, −0.03 on the mean, and a hard-gate regression that a
single run may or may not reproduce.

**Decision: no default-on.** The shipped harness stays at baseline; both rules stay
behind flags with their measurements in `PLE-HERMES-PROGRESS.md`. A per-task
selector would need the task's grading family and failure mode as inputs, which is
exactly the information an unseen submission does not have, so a rule that is right
on one task and wrong on another is not a lever — it is a coin.


P0 is measured before any model call, at zero token cost: re-run
`scratch/p0_verify.py` with `pdftotext` hidden from `PATH` once the pdfium
path is in `docdigest.pdf_text`, and require every sampled PDF to clear 200
characters. That is an environment test, not a score, so it does not depend on
one run's variance.

The figures regenerate from `runs/`, so they go stale the moment a run is
appended — which already happened once: figure 2 still said "58 runs" when the
ledger held 59. The gate is `scratch/fig_staleness.py`, which regenerates all
three into a temp directory and diffs every label against the committed SVG;
it must print **`total label drift: 0`** before any export, not merely before a
submission.

## After the batch

1. `local/build_artifacts.py` — re-export (the exporter already picks the best
   delivering run per task, so a better run replaces the artifact automatically).
2. `local/check_artifacts.py`, `venv-ifc/bin/python local/verify_deliverables.py`.
3. `cd ple-kit && ../venv-ifc/bin/python -m kit artifacts ../ple-agent` — must
   print `29 of 29 dev tasks usable` with no stale-harness warning, which it only
   does because the artifacts were rebuilt from the same tree.
4. Update `runs/ledger.jsonl` rows, the writeup's §6 numbers, the three figures
   (`local/make_figures.py`), and re-measure the word count.
5. Commit `ple-agent` and append a progress entry.

## Decisions needed from Slamet

- Start phase 2 at all, or ship the frozen package as the current submission and
  leave the harness alone?
- P0 (pdfium in the venv) is the one change whose benefit does not depend on this
  VM's model at all: it restores, in the evaluator's image, the text extraction
  every dev run already assumed. If only one thing is ever changed, this is it —
  it is 8.7 MB, one pinned wheel, and no new failure mode.
- The vision-model question (Neon for the three drawing-bound tasks:
  `data-hall-mep-routing`, `data-hall-mep-routing-offset`,
  `data-center-site-model` — 18 attempts, 14 of them scored 0.000, four never
  graded) stays with him; no harness change fixes a text-only model on a
  drawing task.
