# Submission readiness — verified state

Last checked: 2026-12-01 04:55 UTC (commands run in this session, output pasted below).

## What the kit says

    cd ple-kit && ../venv-ifc/bin/python -m kit check ../ple-agent
    [PASS] submission.yaml: ple-agent: google-cloud/claude-opus-5-5, egress none
    [FAIL] model: not set: MODEL_PROXY_URL, MODEL_PROXY_KEY
    not ready: fix the FAIL lines above

The FAIL is environmental. `kit check` wants to run the harness against a live
model server; this VM has no Docker and no proxy serving the official
`google-cloud/<id>` names (the free packet.ai proxy serves `deepseek-v4-1-flash`
only). It is not a defect in the entry: `submission.yaml` passes, the secret scan
passes (`egress none`), and `serve.py` takes the model from `MODEL_NAME`.

    cd ple-kit && ../venv-ifc/bin/python -m kit artifacts ../ple-agent
    artifacts/: 29 of 29 dev tasks usable
    ok       <29 dev tasks>

All 29 dev tasks carry an artifact folder the kit accepts, and no
"harness changed after these artifacts were made" warning remains: the
`files/` trees, `final_message.md` and `manifest.json` were rebuilt from the
same harness tree the manifest records (`4fa36cae…`, commit `5f9aaf1`,
re-export committed as `af678ec`).

How each folder is chosen (mechanical, in `local/build_artifacts.py`): for every
task, every run that left a world on disk is diffed against the pristine
`environment/` tree, and the exporter keeps the run with the best reward that
changed a declared deliverable, breaking ties on the bytes delivered. The
chosen run id and its reward are recorded per task in `manifest.json`, so the
artifact is traceable to one graded run and nothing is hand-built.

## The gap list

| item | state |
|---|---|
| `submission.yaml` + `serve.py` | present, passes `kit validate` (model id confirmed by the kit) |
| no API keys in the repo | verified (`egress none`, no proxy env in entry) |
| writeup ≤ 2,000 words + 3 figures | 1,998 words (`wc -w`), 3 SVG figures, all from run data |
| figures laid out cleanly | 100 text boxes measured in a browser: 0 overlapping, 0 outside the canvas, 0 empty; 0 overflowing with the widest installed font forced on every label |
| package matches the ledger | 60/60 file blob hashes and 28/28 exported rewards equal the ledger's record for the same run id |
| figures match a regeneration | all three rebuilt from `runs/`: 100/100 labels identical, 0 drift (`scratch/fig_staleness.py`) — it caught a stale "58 runs" when the ledger held 59, and again after a run was excluded |
| no run reads its own grader | 77 harness logs swept; one hit — `dev2-permission-to-operate-memo` opened `tests/grader/criteria.json` through `/proc/<pid>/root`, scored 0.932 against three clean repeats at 0.114, and is flagged `contaminated: true` (excluded from the mean, the figures, the export) |
| dev-set artifacts | **29/29 — `kit artifacts` clean** |
| deliverables open as their own type | **60/60** — 24 Office, 5 PDF, 12 zip, 18 text, 1 IFC (`local/verify_deliverables.py`) |
| artifact reproduction scores | not run (needs Docker) |

## How the last three tasks got their artifacts

Rules forbid hand-building artifacts, so each one had to come from a run that
wrote a real submission:

1. `foundation-strategy` — `dev10` (0.3401) delivers. `dev23` and `dev37` died
   silently with no grade; the task was already covered, so no relaunch.
2. `data-hall-mep-routing` — `dev10` delivers; `pilot1-a` remains the honest
   0.0 data point (`ERR_CLASH: 42,778`, connectivity 0–18 %). The text-only
   model is the binding constraint here, not the harness.
3. `data-center-site-model` — five attempts, none graded (`grade.json` absent;
   `record.json` verdicts `EXTRACTION_FAILED` / `GEOMETRY_INVALID`). `dev28b`
   wrote a 12,202-byte `frontier__DCBim__p6_002/submission/model.ifc` over the
   1,098-byte stub, so it is the exported artifact — reward 0.0, and its own
   final message claims the file "passes the shipped checker" while the grader
   reports `SUB area 800 < 1000`. The artifact therefore records a real failure,
   not a success.

## Note on the declared model

Every number in the writeup is measured on `deepseek-v4-1-flash` (the free local
proxy). The entry declares `google-cloud/claude-opus-5-5` because the competition
accepts only the eleven `google-cloud/<id>` models and `serve.py` reads
`MODEL_NAME` from the environment, so the identical loop runs on the declared
model at evaluation. This is stated in the writeup's §1. The dev numbers are
therefore *indicative of the harness*, not a measurement of Opus 5.5.

## Not-measured class: tasks with programmatic rubric items

`solar-witness-test-package` (and any task whose rubric declares
`score.type = programmatic`) cannot be scored outside the container: `test.sh` runs
each item's `CHECK_CODE_B64` through `tools/verifiers/code_verifier.py` with a `ctx`
built from the shutdown **app snapshot** (`/.apps_data/...` SQL dumps) plus the
delivered files. A local run has no `/.apps_data` and no `snapshot.log` — its
`collect` hook never runs here — so `verify.py` exits `PROGRAMMATIC SCORES MISSING`
and the run is *not measured* rather than zero. `dev36` (132 calls, 6.55 M tokens,
21 min, docx edited in place) is such a run. `grade_harbor` reports
`submission_bytes: 0` for the same reason: the deliverable lives in the world
diff, not `output/`.

Tested rather than assumed (2026-12-01): the four items were re-run through the
task's own `code_verifier.py` with an empty `APPS_DATA_ROOT`. One item scored a
genuine 0.0; the other three came back `status: 'invalid'` with
`referenced tables ['oc_filecache', 'oc_mimetypes', 'a', 'cell', …] not found in
app database`, and `verify.py` treats `invalid` as fatal — the guard needs the
live Nextcloud schema, so an empty snapshot cannot be passed off as a score.
Fabricating those tables would be inventing app state, so the task stays
unmeasured; the attempt is kept as evidence in
`runs/dev36-solar-witness-test-package/verifier/programmatic_nodb_attempt/`.

## Deliverables open as their own type

The kit checks layout and manifest, not whether a `.docx` is a readable document
or an `.ifc` parses. `local/verify_deliverables.py` opens every file under
`artifacts/*/files/`:

    venv-ifc/bin/python local/verify_deliverables.py
    checked ifc=1 office=24 pdf=5 zip=12 text=18 other=0
    pdf parser: pypdf
    0 problem(s)

- Office files: opened as ZIP containers, `testzip()` clean.
- PDFs: `%PDF` header, `%%EOF` inside the last 2 KB, `pypdf.PdfReader` builds with ≥1 page.
- `submission.zip` deliverables (12): `testzip()` clean and non-empty.
- Text/CSV/JSON/SVG: valid UTF-8, not a stub.
- IFC: `ifcopenshell.open()` succeeds with entities present.

Parsing is not correctness: the one exported IFC is `data-center-site-model`'s
12,202-byte `model.ifc`, which opens fine and still fails the grader's
`SUB area 800 < 1000` check. This table says the package is not corrupt, not that
the answers are right.

## The package agrees with the ledger, hash by hash

    venv-ifc/bin/python scratch/audit_package.py
    tasks 29 | files checked 60 | ledger rows 85
    reward mismatches: 0
    hash mismatches: 0
    absent: 0
    null rewards: 1 | mean exported reward 0.3245 over 28

Every exported reward equals the `score` the ledger recorded for the same run id
(28 of 29; `solar-witness-test-package` is null by design). All 60 files match the
git blob hash the manifest stores for them — `sha1("blob <len>\0" + bytes)`,
recomputed here — and all 29 `final_message.md` files match theirs. Nothing under
`artifacts/` was edited after export, and no number in the manifest lacks a run
behind it.

Two means exist; only one is quoted. Mean reward across the 28 best runs exported
is **0.3245**, mean across all 63 scored dev runs is **0.2640**, which is the
number §6 of the writeup uses. The first is best-run-per-task, selection-biased by
construction, and is not a performance figure. One run sits outside both:
`dev2-permission-to-operate-memo` read its grader and is flagged, so its 0.932
lifts neither the exported set nor the mean; the artifact for that task now comes
from `dev33`, a clean repeat at 0.114.

## Figures measured, not eyeballed

No rasteriser is installed here and the vision tool refuses local and private
URLs, so the figures were checked two ways that do not need eyes:

    # 1. geometry from the source (approximate widths, catches overflow)
    python3 scratch/svg_box_check.py
    3 figures, 0 problem(s)

    # 2. real font metrics: the SVG is opened in a browser and every <text>
    #    box is read back with getBoundingClientRect(), then compared to the
    #    canvas and to every other box
    100 text boxes: 0 overlapping, 0 outside the canvas, 0 empty

    # 3. are they still the truth? regenerate all three from runs/ into a temp
    #    dir with the same generator and diff every label against the committed
    #    SVG (cosmetic edits cancel; data drift does not)
    architecture 37/37 SAME, score_vs_cost 31/31 SAME, failure_breakdown 34/34 SAME
    total label drift: 0

Check 3 is the one that pays. Figure 2 was still captioned "dev set, 58 runs"
while `runs/ledger.jsonl` held 59 — a figure that contradicted the ledger it was
drawn from, in a document whose whole claim is that the numbers come from runs.
One run had landed after the last figure build. The label now reads 59, and the
check is a gate: `total label drift: 0` before any export.

The second check found what the first could not: `failure_breakdown.svg` carried
six empty `<text></text>` placeholders from the generator (dead markup, 900 bytes,
rendered nothing). `scratch/strip_empty_text.py --write` removed them; the figure
re-measures at 34 text boxes, 0 problems.

Fonts were the next assumption to test: no figure carries an `@font-face`, so it
inherits whatever the judge's renderer has. Every label was re-set to the widest
installed face (DejaVu Sans, then Noto Sans and Noto Serif — 5–15 % wider than the
Arial metrics used for the first measurement) and re-measured:

    original: 0 overlapping, right slack 29.3 px, bottom slack 12 px  (fig 2)
    DejaVu:   0 overlapping, right slack 27.8 px, bottom slack 11 px  (fig 2)
    figures 1 and 3: 0 overlapping, ≥105 px right slack, ≥21 px bottom slack

That pass changed one thing: figure 2's caption sat 6 px from the bottom edge, so
it was moved up 6 px (`y` 512 → 506) and now clears it by 12 px in the original
face and 11 px in the widest one. The figures do not depend on the viewer's font.

## Declared model, checked against the kit's own list

    cd ple-kit && ../venv-ifc/bin/python -m kit models
    google-cloud/gemini-4-argon … google-cloud/llama-4-maverick   (eleven)

    ../venv-ifc/bin/python -m kit validate ../ple-agent
    ok: ple-agent, google-cloud/claude-opus-5-5 (Claude Opus 5.5); egress none

`kit validate` needs no Docker, so the hard bar "`model_api` is one of the eleven
`google-cloud/<id>` names" is verified here rather than deferred: the kit resolves
the name itself. `kit check`'s remaining FAIL is still only the proxy environment.

## What the evaluator's image actually contains

Read from `ple-kit`'s build contract rather than assumed:

    kit/builder/Dockerfile   FROM debian:bookworm (+ curl, git, xz-utils,
                             build-essential, python3 — no poppler-utils)
    kit/build.py             `install` runs as root with the internet, in a
                             container whose filesystem is discarded except
                             /opt/harness
    kit/stack.py             serve image = that builder image + ADD bundle.tar.gz

The venv at `/opt/harness/venv` (uv, from `requirements.txt`) is therefore the
only place a dependency can live: an `apt-get` in `install` would not survive
into the serve image.

Consequence, measured: Stage 2 has no `pdftotext`, so `docdigest` uses its stdlib
parser there. On 8 randomly sampled task PDFs that parser returned 0, 0 and 508
characters where poppler reads 2,717, 5,203 and 19,071 — three of eight files
lost to near-nothing (`scratch/pdf_fallback_probe.py`). The dev runs did not see
this, because this VM has poppler.

Fixed in `5f9aaf1`: `pypdfium2==5.15.2` is a declared dependency and is tried
after `pdftotext`, before the regex parser. Verified by emptying `PATH` so
`shutil.which("pdftotext")` fails (`scratch/p0_verify.py`): 8 of 8 sampled files
now read 1,769–165,145 characters at 1.00 character similarity to poppler, 0
files near-empty; 124 tests pass with the dependency installed. The manifest was
then re-stamped against the new tree (`local/build_artifacts.py` → tree
`4fa36cae…`, commit `5f9aaf1`, re-stamp committed as `af678ec`), and `kit
artifacts` reports 29/29 usable with no harness-changed warning.

## Stage-1 rubric coverage

The 100 points are judged on five axes; each is addressed where it can be
checked:

| axis | points | where |
|---|---|---|
| Insight & Failure Analysis | 25 | §4 three failure classes with weights; §4 the four falsified prompt arms |
| Engineering Reasoning | 25 | §2 verifier isolation; §6 making two container-only verifier families gradable |
| Cross-Model Generalizability | 15 | §6 "Across models" — what is model-blind vs transport-level; the 18-attempt drawing wall |
| Efficiency & Scaling | 20 | Figure 2; §5 token arms (11.18 → 8.88 M); §6 dev-set 579.1 M / 7.52 M a run |
| Clarity & Visuals | 15 | Figures 1–3, the three required; tables carry the run-level numbers |

## Next actions outside this VM

Nothing below can be done from here (no git remote, no Docker, competition
portal needs a logged-in browser).

1. **Publish the repo.** Create `SlametKoplingg/ple-agent` on GitHub from your
   phone, then in this VM:
   `git -C ple-agent remote add origin git@github.com:SlametKoplingg/ple-agent.git`
   and `git -C ple-agent push -u origin main` (local `HEAD` is `f5b85e1`, the
   `PLE_EARLY` worker rule; before it `270dc03` made the repair-round cap
   env-readable; the manifest re-stamp is `af678ec`; before it `5f9aaf1`
   read PDFs without poppler, `67c7f05` re-exported the artifacts and `3b464cb`
   added the verifier-evidence arm, default off — the working tree is clean).
2. **Writeup.** `docs/WRITEUP.md` (1,998 words) with `docs/figures/*.svg` — paste
   into the competition writeup field, upload the three SVGs as figures.
3. **Declared model.** Leave `google-cloud/claude-opus-5-5` in `submission.yaml`:
   the field accepts only the eleven `google-cloud/<id>` names, and `serve.py`
   reads `MODEL_NAME` at run time, so no code change is implied. The only open
   question is wording — the writeup already says plainly that the dev numbers
   were measured on `deepseek-v4-1-flash`.
4. **Freeze the harness.** Any edit to a `ple-agent/*.py` file changes the harness
   tree the manifest pins (`4fa36cae…`) and makes `kit artifacts` warn
   that the artifacts predate the harness. If you want a new batch of runs,
   re-export (`local/build_artifacts.py`) and re-commit in the same session.

