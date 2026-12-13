# PLE state card — read this first on any resume

Updated 2026-12-02 14:39 WIB. Source of truth for numbers is `runs/ledger.jsonl`
and `docs/WRITEUP.md`; this card only says where the project stands.

## Is it done?

The in-VM work is finished. Everything Stage 1 asks for exists on disk and
passes every gate the kit can run without Docker:

| item | state |
|---|---|
| harness `ple-agent` | HEAD `5f2ba03`, tree clean: `f5b85e1` + the pre-call trim pass (`984f226`, off by default) + the `.ifc` gate (`5f2ba03`) that runs the task's own `ifccheck` on every delivered model and names an untouched stub instead of skipping it — 2 tests in `tests/test_deliverable.py`, suite 134 OK / 4 skipped; no remote, `gh` not authenticated |
| dev-set runs | 93 ledger rows, 84 scored run-ids: 76 dev runs over 28 of 29 tasks (solar not measurable here) + the 5 memo pilot arms + 2 `ifcgate*` endpoint diagnostics (excluded: 0.0 with the stub untouched) + `dev2-permission-to-operate-memo` (contaminated, excluded) |
| dev numbers (pilots excluded) | mean 0.2252, median 0.1739, max 0.9091, 51/76 >= 0.138 gate; best-per-task 0.3293; 16 zeros; 8 tasks on one run. Recomputed 14:35 WIB under one stated rule — scored, non-pilot, non-contaminated, `ifcgate*` diagnostics out (`scratch/agg_devset.py`, same rule as `scratch/agg85.py`). The earlier `mean 0.2248 / 50/75 / 0.3263` mixed a 71-row mean with a 75-row count; no subset of the ledger with n=75 has mean 0.2248. |
| dev variance | repeat arms on 8 tasks (>=3 arms each): within-task SD 0.000–0.182, median 0.017, mean 0.048. Three tasks reproduce to the digit (`backfeed-energization-reply` 0.1639 x4, `permission-to-operate-memo` 0.1136 x3, `data-center-site-model` 0.0000 x12); the widest is `engineers-estimate-check` 0.109–0.543 (n=4). **8 of 28 tasks rest on one scored run** (`scratch/variance.py`). Three tasks now have a second arm at their own 2,400 s budget: `roof-deck-design` 0.326 then 0.250 — the second arm delivered at all only because `PLE_EARLY` demanded a rough submission first, and it grades `mean_p` 0.625 with `hard_pass` 0.0, over the cost bound (237,886 against 167,228) and infeasible on every scenario, register recall 0.815 / precision 0.940; `cooling-water-flush-plan` 0.2583 then 0.1944 (a 0.064 spread for 4.08 M instead of 11.96 M), and `division-26-specifications` 0.1858, 0.0000, then 0.1707 once `package_gaps()` demanded real containers (the zero arm shipped six `.docx` as raw WordprocessingML XML — valid 0, 37 register tokens, recall 0.588; the arm that re-sealed them parsed at mean_p 0.44, recall 0.824). `mv-conveyance-study` 0.2504 then 0.2283 at the same budget (both arms re-graded after the grade-venv repair below): a 0.022 spread, so the task sits in one band and the earlier 0.185/0.131 pair that straddled the gate was the grader reading a workbook as empty, not the harness moving. |
| grade venv | repaired 2026-12-01: `pandas pycel pymupdf pypdf python-pptx pillow matplotlib pyyaml networkx tabulate XlsxWriter jinja2 reportlab` + `ifcopenshell 0.8.4.post1` installed into `venv-grade` (Python 3.12.3). Sixteen `checks` runs on adapter-backed tasks re-graded serially: 13 graded, **3 moved** (`mv-conveyance-study` dev7 0.1846→0.2504, dev63 0.1307→0.2283; `wind-diaphragm-shear` 0.2048→0.2159), 10 reproduced to the digit, 3 left as recorded (their `grade.json` carries `exec_status` `OK` in caps, which the updater does not rewrite — all three unchanged anyway). Log: `runs/regrade-checks.jsonl`; ledger backup `runs/ledger.jsonl.bak-*`. |
| artifacts | 29/29 tasks, 60 deliverable files, 3.1 MB (2.9 MiB), manifest pinned to tree `4fa36cae…` = commit `5f9aaf1`. `serve.py`/`docdigest.py` have moved since, so `kit artifacts` will warn "tasks from an earlier version of your harness" and still grade them — a warning, not a gate. |
| writeup | `docs/WRITEUP.md`, 2,000 words (`wc -w`), 3 SVG figures, all numbers traceable to `runs/` |
| gates | full suite 2026-12-01 12:22: `kit validate` ok · `kit artifacts` 29/29 · audit 0/0/0 mismatches · deliverables 60/60 · figure drift 0. `local/check_artifacts.py` re-run 16:20: 29 tasks, 3.1 MB, "manifest and layout agree; no problems found". Export↔run bytes re-checked 17:00: 60/60 identical, 0 differ (`scratch/artifacts_vs_run.py`). Figures regenerated 2026-12-02 07:37 UTC against the 93-row ledger: `dev set + pilot arms, 81 runs` (the cost plot keeps the pilot arms, labelled); `failure_breakdown` filters to non-pilot rubric-family dev runs (`432 failed criteria over 42 rubric runs` — dev53 is `checks`). `ifcgate*` is now excluded in `make_figures.py` as it is in `agg85.py`, so the figure and the writeup's "81 dev runs" are the same 81 rows. |
| clean-room import | `scratch/pkgcheck.py`: committed tree imports under kit's documented env |

## What is blocked, and why

1. **Push.** No git remote and no GitHub auth in this VM. Needs the user:
   `git -C ple-agent remote add origin git@github.com:SlametKoplingg/ple-agent.git`
   then `git -C ple-agent push -u origin main` (HEAD `f5b85e1`).
2. **Solar (`solar-witness-test-package`).** Its rubric scores four
   `programmatic` items from a live Nextcloud app snapshot (`/.apps_data`).
   Proven by running the task's own verifier: three items return `status:
   'invalid'` without the `oc_*` tables. Fabricating that schema is forbidden,
   so it stays **not measured**, not zero. Three runs (dev9, dev36, dev45) each
   produced a complete package and each failed only at the snapshot; dev45 also
   cleared the six in-scope transformers, the two non-carried cases and the
   SI-001/SI-002 cycle (`runs/dev45-solar-witness-test-package/final_message.txt`).
   Evidence: `runs/dev36-solar-witness-test-package/verifier/programmatic_nodb_attempt/`.
3. **Cable1 (`cable1-lv-cable-sizing`).** In-grader judge imports
   `JUDGE_CLIENT_REPO`, present only in the task container. Deterministic verdict
   survives at 0.1962 in `grade.failed.json`; not counted in the ledger.
4. **Re-grading: fixed 2026-12-01 17:05 WIB.** The recorded failure
   (`shutil.chown(results, 'grader', 'grader')` → `LookupError`) was two env
   gaps that every VM restart reopens — no `grader` user (uid 1000) and no
   `/usr/local/bin/python` — plus one real tooling bug: `local/grade_rubric.py`
   never staged `/tests`, `/grader`, `/filesystem`, `/app`, `/logs/verifier`
   itself, it inherited whatever an earlier run left behind. It now stages them
   per task, chmods the staged tree for the unprivileged grader, and points
   `TMPDIR` at `/tmp`. After a restart:
   `useradd -u 1000 -m -s /bin/sh grader; ln -sf /usr/bin/python3 /usr/local/bin/python`.
   Proof: re-grading `dev23-foundation-strategy` reproduced `0.3868462498173432`
   exactly (`scratch/dev23_regrade_result.json`).
5. **Docker** is impossible here (`DOCKER-DECISION.md`), so `kit check` (the
   Stage-1 container gate) cannot be run locally. `kit validate` is the closest
   proxy and passes.

## Do not redo on resume

- pilot1 / pilot2-a / 2-b / 2-c: all run, graded, written up (§3, §5).
- writeup, figures, artifact export, manifest stamp: done at `af678ec` (the
  manifest still records `5f9aaf1`; rebuilding `artifacts/` buys a provenance
  warning at most, so do not churn it without a reason).
- 29-task expansion: done; no task in the dev set is unrun.
- `PLE_BRIEF_ABSTRACTS` (on by default, `fa606c9`): **score-neutral everywhere it
  was measured** — fill-compaction dev44 0.1574 at 3.79 M in, solar dev45 3.96 M
  in against dev36's 6.55 M, backfeed 0.16393442622950818 both arms. The cost
  effect is not established: the two backfeed arms spent 6.76 M and 12.19 M for
  the same score, so run-to-run variance dominates any saving. Keep it on (it
  never cost score), but the writeup claims no token saving.
- The repair-round cap (`PLE_FIX_ROUNDS`, default 2): tested at 6 on
  `dev49-fixrounds`, and the loop still broke on a PASS verdict after one round,
  so the counter is not a lever. Do not run more arms on it.
- The 900 s budget arm (dev50, dev51): tested twice on the compaction memo, band-flat
  at a quarter of the tokens. Do not re-run; it is not a global setting.
- Solar in-container grading: impossible here; three runs, see blocker 2.
- Figure 3's data source is the ledger filter in `dev_failures()`
  (`local/make_figures.py`): it must keep `family in ("rubric",
  "rendered_rubric")`. With only `"rubric"` it silently drops dev44, ab-off,
  ab-on and dev48 and the figure reads 309/34 instead of the current **432
  failed criteria over 42 rubric runs**.
- The pre-call trim pass (`serve.py`: `TRIM_CHARS`, `TRIM_KEEP`, `TRIM_FRESH`,
  `async def trim`, 7 tests in `tests/test_trim.py`): **measured and turned off**
  (`PLE_TRIM_CHARS` defaults to `0`). On the same memo task the trim arm scored
  0.615 against 0.808 and billed 9.70 M input tokens against 8.88 M, with 3.42 M
  uncached against 0.63 M: rewriting the middle of the transcript throws away
  the prefix the provider had cached, and a cached token costs about a tenth of
  a fresh one. The code stays as the recorded negative result; do not re-enable
  it on a caching provider.
- The five prompt arms (§5, §6): measured, no score gain. Prompting is not the
  lever. §7 names what is next (mechanical contract checks, second model family,
  solar, re-grades) — but see the next section before building the first of them.

## Why the §7 "mechanical contract check" is not next

`scratch/selfcheck_precision.py`, re-run 2026-12-01 13:02 WIB over the 29
exported artifacts (no model call): `tasks 29 | any finding 15 | arithmetic 0 |
coverage 15`. The 15 coverage findings are structure, not signal:

- on `fire-test-validation-memo` — the task whose missed criteria motivated the
  idea — `brief_items` extracts **0** items, so the check has nothing to check
  there at all;
- the tasks that do fire (e.g. `foundation-strategy`, `frame-extension-method`,
  18 and 8 gaps) deliver no readable document (`0` chars read), so every item
  is "missing" by construction;
- arithmetic disagreements: 0 across all 29.

And the failure it is meant to catch is not a presence failure. Criterion #38
wanted the 13-minute lag **in prose**; the memo had it in a table. A presence
test sees the number and passes, or sees the table as text and passes — either
way it cannot express "right number, wrong place". Building it costs a tree
hash, an artifact re-export, a manifest re-stamp and a §6 rewrite, to re-test a
lever whose own probe says it is blind to the target. Hence: not now, and not
without a different mechanism (one that reads structure, not tokens).

## Hypotheses checked and closed 2026-12-01 13:15 WIB (no score lever found)

Four candidate explanations for the dev-set mean were tested against `runs/`
and the task sources. All four are dead; recorded so they are not re-tested.

1. **"The ledger rows were made by an older harness, so the mean describes
   code we no longer ship."** `scratch/version_audit.py` maps each row's `at`
   to the newest author timestamp <= it: 72 rows, 9 commit groups, group means
   0.1087 (`8ac646b`) to 0.4402 (`bffe0cf`), 1 row with no `at`
   (`dev47-device-takeoff`, 0.13913). **0 rows are attributable to HEAD
   `af678ec`** — but `git diff 3b464cb..af678ec` is `docdigest.py`'s pdfium
   fallback, `requirements.txt` and `artifacts/`: no change to the
   planner/worker/verifier path, so the rows describe the same scoring code.
   Caveat: the grouping assumes a clean tree at each author date.
2. **"PDF tasks were graded by a harness that could not read PDFs."** Dead:
   `/usr/bin/pdftotext` exists here, so pre-fix runs could read them; the
   pdfium fallback matters for the kit image, not for the recorded scores.
3. **"`permission-to-operate-memo` caps at 0.11 because we deliver `.docx`
   while the rubric reads `Corwyn_PTO_Memo.pdf`."** Dead: the grading path
   renders the docx (task `verify.py` -> LibreOffice), and `dev33`'s rendered
   text is 28,048 chars - longer than the 0.932 run's 22,217. The render
   happened; format is not the gap.
4. **"The judge only sees the head of long deliverables."** Dead: `dev33`'s
   longer text still scored 0.1136, and its evidence quotes come from §11 as
   well as §1.

**What those four runs actually say.** Three concluded "Permission to Operate
can issue on 08/04/2025"; the judge quoted §1 and failed every criterion that
depends on it (0.1136 x3). The run that concluded the opposite scored 0.9318.
A stated conclusion the record contradicts is a failure class §4 does not name
(candidate §4(d)). It stays queued: the one available cut went to the measured
gate datum instead (`mv-conveyance-study` 0.185 → 0.131), which is evidence
rather than a name.

**Zeros are not spread.** All 14 zero-score runs sit on the three drawing-bound
tasks (`data-center-site-model` 11, `data-hall-mep-routing` 2, `-offset` 1).
No document task holds a zero.

5. **"Add a 're-read your determination against the record' step."** Not run,
   and should not be: it is the same kind of change as the prompt-text arms
   that moved nothing, and the PTO error is a reasoning error over facts that
   were already in context, not a missing instruction. If this class is
   attacked at all, it needs a mechanism (extract the stated conclusion, then
   test it against the cited record entries), not another sentence in the
   prompt.

## The zeros are three different failures, counted — 2026-12-01 14:05 WIB

`scratch/ifc_census.py` opens every `submission/model.ifc` from the 18
`data-center-site-model` runs with `ifcopenshell` (all parse; none corrupt).
Eleven of those runs were graded and all eleven scored zero:

- **6 never wrote the file** — the shipped 1,098-byte stub, 15 entities, zero
  buildings (`dev15 dev18 dev19 dev22 dev26 dev28d`). Not a wrong design: no
  design. Cheapest of them spent 37 k input tokens and stopped.
- **4 wrote a seven-building model the geometry check rejected** (`dev17`
  11,192 B / 9 storeys, `dev28` 10,770 B / 9, `dev28b` 12,202 B / 11, `dev28c`
  10,946 B / 9). `IfcSpace` count is zero in all four and in every other run.
- **1 wrote a model with no storeys and no units** (`dev25`, 10,606 B) — the
  `unit resolution failed: entity instance of type 'IFC4.IfcSIUnit' has no
  attribute 'Units'` error in its log is that missing unit assignment.

So "the model can't do 3D" is not the finding. Six runs never attempted the
deliverable; five attempted and stopped one iteration short of correct.

**The gate used to skip exactly those six in silence** — `ifc_gaps()` treated a
file byte-identical to the task's stub as "not delivered yet", so the run never
heard the one sentence that matters. Fixed in `5f2ba03`: the gate now emits
`[FAIL] file:unchanged_stub`. Diagnostic only — the six no-attempt runs are all
on the vision-bound task, where the defect cannot be repaired without seeing the
drawings. `ifcgate3` (1,800 s, after the gate was in place but before this
message) spent 13 calls and 3 stalls to reach 0.000; a probe in the same
session measured why: a 45 k-char prompt (15,350 tokens) with a one-sentence
answer took 32.7 s and billed 3,989 completion tokens, 0 cached — at 90 k the
call runs for minutes, which is what the stalls are.

**The task hands the agent an oracle and it goes unused.** `Task.md` ships
`oracle_client.py` with a 20-call budget, returning `IFC_INVALID` /
`EXTRACTION_FAILED` plus `item:code` tokens, then `FEASIBLE|INFEASIBLE|
SCHEMA_INVALID|GEOMETRY_INVALID`. Across all 18 logs only `dev28b` ever
records a returned verdict (one `FEASIBLE`, on a draft the verifier later
found non-compliant at 800 m² against a 1,000 m² minimum). Every other run
mentions the tool only because the prompt does.

**Where runs die: on the reviewer's sentence.** `scratch/verifier_tail.py`
counts tool actions after the last `LOG verifier:` line. 55 of 63 runs keep
working (3–43 actions). **10 stop dead**, 5 of them zeros. `dev28b` is the
specimen: verifier at 23:58:35 naming the exact defect, `DONE` in the same
second, the last 200 s of a 1,500 s budget unspent. `scratch/verifier_value.py`:
verifier-passed
runs average 0.4217 (n=9) against 0.2869 (n=48) for flagged ones — the
reviewer carries signal, yet passed `dev17` and `pilot1-a`, both 0.000.

**Consequence for the next lever.** Do not add another prompt line. The one
mechanism these three findings share is that the loop is allowed to finalise
while a named defect is still open and time remains. The loop rule ("a late
verdict still buys a repair") is now in `serve.py` behind `PLE_LATE_FIX=1`,
default off; it hands the worker what is left less a step to save and report.

**How often it can fire (measured, `scratch/latefix_window.py`).** The gates are
arithmetic, not a guess: a fix round starts only at `left >= 0.125*total + 120`
(`time_for(until(CHECK_SHARE/2))`), the off arm then breaks unless
`left - 240 >= 120`, and the on arm repairs while `left >= 240`. So the flag
changes an outcome only in `0.125*total+120 <= left < 360`, which **cannot
happen for a budget ≥ 1,920 s**. Across the 65 runs that carry a reviewer
verdict: 10 ended PASS, 13 saw the verdict after the round gate, 40 repaired in
both arms, and **2 are in the window** — `dev44-fill-compaction-abstracts`
(1,500 s, verdict at 313 s left) and `dev45-solar-witness-test-package`
(1,500 s, 327 s left), both `DONE` in the same second.

**The A/B the card used to name was unmeasurable.** `dev28b` saw its last
verdict with 200 s left, below the on arm's own 240 s floor, so both arms break
there; `dev28e` never produced a verdict at all. The measurement was moved to
`dev48-latefix-fill-compaction` (same task and 1,500 s budget as dev44 0.1574,
`PLE_LATE_FIX=1`), the only kind of run where the flag can act — and it too
missed the window: verdicts at 709 s and 527 s left, so the on branch was the
off branch, and 0.1204 (85 calls, 3.52 M in, 1,040.7 s) is a repeat of the same
configuration, not an A/B. Fill-compaction now spans 0.1204–0.1759 over eight
runs, and this run is the low end. It also stopped 459 s before its budget with
`MAX_FIX_ROUNDS = 2` spent: the first verdict named three failures and a repair
round followed, then a second verdict and a second round, and the loop
finalised instead of starting a third. The grade still fails 19 of 28 items
(13 of 108 weighted points, 0.1204).

**Conclusion on the lever.** With two candidate runs in 65, and a run budget
under 1,920 s needed for the flag to do anything, its measurable surface is too
small to justify more runs. `PLE_LATE_FIX` stays at its default off; the honest
line in any report is that the loop rule was implemented and never got a
diverging run to test it.

## The budget, tested at 15 minutes — 2026-12-01 21:15 WIB

The reviewer costs tokens and the clock is the only price the harness controls,
so `fill-compaction-acceptance` was run twice at a 900 s budget (dev50-cheap900,
dev51-cheap900b) against the same task's nine arms at 1,500–2,700 s.

Result — **the score saturates before the clock does**: 0.1528 mean over two
900 s arms on 1.32 M input tokens, 0.1505 over four 1,500 s arms on 4.40 M, and
0.1528 over four 2,400 s arms on 8.43 M. Same band, six times the tokens. Below
~1,300 s the review round is arithmetically unreachable (`time_for(until(0.125))`
needs ≥ 232.5 s left at `MIN_STEP_SEC = 120`): dev50 ended with 215 s left and no
verdict at all; dev51's verdict arrived at the buzzer with no repair round. Both
scored inside the band (0.1759 — the task's best, on 0.55 M tokens — and 0.1296).

So the cost lever is real but modest and task-shaped: on a task whose rubric
rewards a careful single draft, the reviewer is pure cost. It is not a general
setting — the drawing-bound and checks tasks need the full budget — and a
submission that runs 15 minutes everywhere would trade score for tokens on the
tasks that do need a repair round. Do not re-run this arm; two runs, band-flat.

## The repair-round cap, tested directly — 2026-12-01 20:00 WIB

dev48 ended 459 s early with `MAX_FIX_ROUNDS = 2` spent and 19 items failing, so
the cap looked like the binding limiter. `serve.py` now reads
`PLE_FIX_ROUNDS` (`int(os.environ.get("PLE_FIX_ROUNDS") or 2)`), so the count can
be raised for one run without touching the default.

A/B shape: same task, same 1,500 s budget, same model, `PLE_FIX_ROUNDS=6`
(`dev49-fixrounds`), against dev48's cap-2 configuration. Result — the cap was
**not** what bound the run: verdicts came at 735 s and 455 s left, the first
named two internal inconsistencies, one 240 s repair followed, and the second
verdict was **PASS**, so the loop broke on the verifier with the counter at 1 of
6. Score 0.1667 (18/108, 17 of 28 items failing), 79 calls, 3.27 M in / 93 k out,
1,044.7 s — the cheapest fill-compaction run recorded and mid-band on score
(eleven arms, 0.1204–0.1759, band width 0.056). So: raising the cap is not a lever
either, and the earlier "the cap, not the clock, is the binding limiter" line is
withdrawn — the cap bound dev48 only because that run's verifier kept finding
gaps. Two runs, one repair round each ending in PASS versus non-PASS, is variance
at this n; no further arms on the counter.

## If asked to raise the score

The binding constraint is the text-only endpoint: three drawing-bound tasks,
18 attempts, 14 zeros. That is the vision-model decision, which belongs to the
user and is not taken here. Harness-side levers were tried and did not move the
score; any new arm needs its own run id + `local/grade_rubric.py` before it is
believed.

## Runner defect found and fixed — 2026-12-01 13:39 WIB

`local/run_task.py` resolved a tool `path` with `Path(...)` against the launching
cwd (the workspace root), not the run workdir, so a relative `write_file` wrote
outside the task tree. Two occurrences in 93 logs (`pilot1-a`, 2026-11-28
15:31; `dev10-data-hall-mep-routing`, 2026-11-29 09:01); both agents noticed and
recovered, so no delivered artifact is wrong and no score is invalid.
`tool_path()` now joins the workdir for relative paths and leaves absolute ones
untouched; `scratch/test_tool_path.py` passes 4/4.

The two stray files at the workspace root (`output/solution.py` 55,284 B,
`output/_b1.py`) are that defect's output, not hand-built answers: the big one
carries the same timestamp as dev10's `write_file` log line and shares 77.7% of
its lines with the delivered file because the agent then rewrote it in place.
Archived with the evidence at `scratch/orphans/2026-11-29_dev10-write-escape/`.
**This does not explain the zeros:** 2 of 93 runs used a relative path and
neither is one of the 11 `data-center-site-model` zeros.

**Operational note (watchdog era).** The chat session is restarted by the
user-side watchdog every few minutes, so a 30-40 minute harness run must be
detached (`setsid nohup ... &` with its own log) or it dies with the session;
poll it on the next resume. A detached run still lands on disk under
`runs/<run_id>/` — but **`run_task.py` does not append to the ledger**
(`grep -n ledger local/run_task.py` returns nothing), so a finished run is
invisible to every report until `python3 scratch/append_ledger.py --run-id <id>
--task <task>` is run by hand after `local/grade_rubric.py`. Confirmed the hard
way on `dev51-cheap900b`: run and grade both exited 0, the row only appeared
once appended.

**Log noise that is not a failure.** `run_task.py` pre-flights its websocket
port (`--port`, default 8791) by probing `/dev/tcp/127.0.0.1/8791`; on a cold
start that prints `bash: connect: Connection refused` about ten times before the
runner binds its own server. Harmless — the run that produced those lines
(`dev51-cheap900b`) went on to 51 calls and 0.1296. Do not read the refusals as
a proxy or model failure.
