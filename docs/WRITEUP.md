# Eyes, gates, and a smaller context: two real tasks against a plan-work-verify harness

*Numbers from `record.json` / `grade.json`.*

## 1. What the harness has to do

Each of the 85 evaluation tasks is an engineering project folder — drawings,
CAD, schedules, code citations, correspondence, standards — and the deliverable is
billable work: a calculation package, a design review, a revised model, a
validation memo, a cost spreadsheet. Grading families: deterministic `checks` (hard gates, all-or-nothing) and weighted
`rubric`s scored by a judge (48 criteria). One failed hard gate caps a
task at 0.4; failed criteria cost half the score.

Every number comes from one model, `deepseek-v4-1-flash` behind a local proxy, in
the evaluation's 2 CPU / 4 GB budget; the entry declares
`google-cloud/claude-opus-5-5`, and `serve.py` reads `MODEL_NAME` (§6). The
paper's ablation puts ~50 points between models and 0.7–12 between harnesses, so
every change must be cheap, measurable and defensible on cost.

## 2. Architecture

![Figure 1](figures/architecture.svg)

*Figure 1 — the harness. A planner reads the task and corpus index and writes
a plan (10 % of the budget); a worker builds the deliverable with `bash`, `python`
and the document tools; a verifier starts from a fresh conversation, opens the
deliverable, and replies `PASS` or a numbered gap list driving up to two fix
rounds. Every role is the same model in
its own conversation.*

The verifier sees only the task, plan, summary and files; one that inherits the
reasoning agrees (§4).

## 3. Two pilots, two modalities

Both pilots use one harness and `local/run_task.py` — the evaluator side of the
serve-v1 protocol against a real copy of the world, then the task's vendored
grader.

| | `data-hall-mep-routing` | `fire-test-validation-memo` |
|---|---|---|
| deliverable | IFC4 model built by `solution.py` | Word memo + calculation CSV |
| grading | checks (schema, clash, connectivity) | rubric, 48 criteria / 208 points |
| score | **0.00** | **0.798** (166/208) |
| input tokens | 5.31 M | 11.18 M |
| calls / wall | 111 / 23 min | 149 / 15 min |
| verifier said | PASS | PASS |
| actually | 42,778 clashes, 0–18 % row coverage | 5 criteria missed |

![Figure 2](figures/score_vs_cost.svg)

*Figure 2 — every run on the plane the prize scores: score against billed prompt
tokens; the spread is modality, not harness.*

On the memo task — pure document forensics — the
harness passes 43 of 48 criteria first try, arithmetic included: 181 °C, both
crossing times, the +13 min displacement, the 11.8 min acceptance limit and the
validation uncertainty, every number with a unit. On the routing task the model produced a *schema-valid* IFC4 from
scratch and failed every physical gate: 42,778 solid clashes, 20 of 22 CRAHs
unreached, route length +25.9 % over L_opt. The difference: the second
task's facts live in seven PNG drawings, and this model is text-only — image
parts are dropped at the endpoint (the reply says "no image
was provided"; `prompt_tokens` stays at 54). It wrote
pixel-analysis code, reconstructed a plausible room and shipped it: model
selection, not a harness fix.

## 4. Failure analysis

![Figure 3](figures/failure_breakdown.svg)

*Figure 3 — left, the 42 weighted points the memo lost; right, all 432 criteria
the 42 dev-set rubric runs failed. 177 of them are a statement never made; three
are a wrong number.*

Three failure classes, ordered by cost:

**(a) Required statements that were never made.** The memo never stated the
prediction direction or the wildfire-restriction scope (w20 combined), never said
the run carries no identifier (w8), and gave the 13-minute mean lag only in a
table, not prose (w4). One more (#23, w10) is the opposite: it closed a checklist
item the evidence does not support. All five are *contract* misses — the right
physics, the wrong bookkeeping.

**(b) A verifier with no ground truth.** Both pilots ended with `PASS`.
The routing verifier had `bash` and `ifcopenshell` and could have counted clashes;
the memo verifier reviewed a summary that read as complete. With no
ground truth or requirement list, `PASS` was the cheapest answer.

**(c) Context that grows until the early documents are far away.** The memo run
spent 61 % of its prompt tokens on calls already over 100 k, peaking at
181 k, because it `cat`-ed 52 documents into the conversation. Two consequences:
cost, and context rot — a procedure read at minute two sits 150 k
tokens behind the sentence written at minute twelve.

## 5. What we changed, and what it did

We built `docdigest.py` against that 181 k context: PDF text by poppler, else
pdfium — poppler absent in the serve image, where a fallback read nothing
from 3 of 8 PDFs — DOCX with headings and
tables, XLSX sheets, EML, CSV; a chunked BM25 index (`search_docs`, six hits
≈ 2.5 KB) and a bounded digest (`digest_doc`, 1,800 chars); twenty-one tests.

Three arms, same task, same model, same budget:

| arm | change | score | criteria | input tokens | peak ctx |
|---|---|---|---|---|---|
| 2-a | baseline | 0.798 | 43/48 | 11.18 M | 181 k |
| 2-b | tools + reworded worker prompt | 0.591 | 37/48 | 5.98 M | 93 k |
| 2-c | tools + file index in the brief, original wording | **0.808** | 44/48 | 8.88 M | 124 k |

Two findings. **A tool nobody calls changes nothing:** the model used `pdftotext`
and `sed -n` itself — though it called `search_docs` unprompted on a
twenty-document cost study, so adoption is task-shaped.
**Structure does:** the file inventory removes the blind crawl; 2-c is 21 % cheaper
with the best score. 2-b lost 0.207 as the tokens halved: one run cannot separate
prompt from variance; 2-a and 2-c differ by
0.010 across 2.3 M tokens. Repeats on `permission-to-operate-memo` give 0.114,
0.114, 0.114. A fourth read `criteria.json`
and scored 0.932; excluded everywhere. The score turns on one
10-point determination (may PTO issue on 08/04/2025), which the model gets wrong
every time — once opening "Yes" and closing "no". With the index off, the same 0.114 took 8.8 M, not 6.6 M.
`fill-compaction-acceptance` 0.120 to 0.259 over twelve runs,
`les-mesh-resolution` 0.209 → 0.232 hold within 0.06; `mv-conveyance-study`
0.250 → 0.228 holds; `shoring-design-verification`
0.484 → 0.311, `solar-supplemental-review` 0.909 → 0.714,
`footing-settlement-verification` 0.677 → 0.290 do not. Token changes are
measured; score changes are a switch on the determination.

Two arms moved when the grader learned to read: without two libraries it read
workbook formulas as empty and nine families scored zero on work that was
there. Re-grading sixteen runs moved three, up to 0.098.

Two rule arms, one run each. A **citation rule** (each number copied from
a named source or derived by arithmetic shown in the deliverable) left the estimate
memo's score at 0.109, at +33 % tokens. A **counting rule** (extend a
line by what its description names; a differing count is a finding) scored 0.543
there, +0.435, and 0.196 on `lv-cable-sizing`, −0.145, losing a hard gate the
baseline passed. Task-shaped: it ships off.

## 6. Generalization

The dev set is 29 tasks: 12 `checks`, 3 `checks-judge`, 14 `rubric`.
Twenty ship a container-only verifier in two shapes — `harbor_adapter.py`, and
`verify.py` beside a scoring engine — both grade here:
`local/grade_corrino.py` and `local/grade_harbor.py` mirror `/tests`, `/grader`,
`/filesystem`, `/logs/verifier`, stage the tests world-readable, create the
`grader` user the verifier drops to, and run the task's `test.sh`. An empty
`submission.zip` grades 0.0, the honesty check.
`local/run_batch.py` runs one task at a time.

First three dev tasks, contract on (score = the paper-scored reward, not
`combined_score`):

| task | score | exec | calls | input tokens | wall |
|---|---|---|---|---|---|
| cooling-water-flush-plan | 0.258 | ok | 168 | 11.96 M | 24.9 min |
| data-hall-device-takeoff | 0.174 | ok | 94 | 3.30 M | 31.6 min |
| division-26-specifications | 0.186 | ok | 211 | 19.62 M | 28.5 min |

All three are valid; a missing scipy explains the takeoff's first 0.0. At its own
budget the flush plan scores 0.194 on 4.08 M.

On the takeoff task the re-score reads `p=10/23`,
`h=5/14`, `O'=1.0` — objective optimal, the 0.6 term gated to zero, so the score
collapses to `0.4·p`. The other two forfeit a hard binding (`R06` on the flush
plan, all four sections on the division-26 spec). The agent fails not to
optimise but to enumerate what it must satisfy — §4(a).

Two more diverge: an offset-routing IFC shipped with 150
strict-EXPRESS errors its own script called clean; `lv-cable-sizing` graded 0.342
on its own verifier, misread by our batch path.

Three rubric tasks first read 0.00: the verifier scores
*renderings* made at shutdown; a local render step staging text
and comments lifts those runs to 0.114, 0.677, 0.109. The model
writes competent documents but loses mechanically —
a mandated comparison never made (liquid limit 40–41 against the GIR's 34–39), a
form requirement dropped (renamed headings, a hold-point clause unaddressed),
arithmetic not re-derived from the sheet (a bond at $5,411,000 where $5,384,000 was
required). Unchecked delivery, not incapacity.

That became a lever. `deliverable_gap()` reads the paths the instruction asks
for and, after the worker step, names the first that does not exist, so the
engineer writes it from work already done. `package_gaps()` fails any `.docx`
that is not a zip and spends a round naming it. The harness writes nothing;
two `roof-deck-design` arms ended with no file; a rough-submission rule still produced one (0.25).

28 of 29 tasks scored; 81 dev runs, mean 0.246, median 0.176, max 0.909, 55
above the 0.138 gate; best per task 0.331. A dev run costs 7.5 M tokens.
Seventeen scored zero: 12 on `data-center-site-model`, two on the
`data-hall-mep-routing` offset, two on its base (one the vision pilot), one on
`division-26-specifications`: six `.docx` were raw XML; real containers give
0.186 and 0.171.

Budget saturates: the compaction memo averaged 0.150–0.153 at 1.3 M,
4.4 M and 8.4 M tokens (2×15, 4×25, 4×40 minutes); below 1,300 s there is time
for a verdict, no round to act.

Local grading skips the container's `collect` hook, so graders needing
hook-produced artefacts find none (four tasks, mean 0.265, no zeros). Every
number a lower bound.

`data-center-site-model`: sixteen attempts, all zero.

Rubric runs span 0.109–0.909, most 0.11–0.54. Repeat arms: within-task SD
0.000–0.182, median 0.017; the capacity task split 0.487/0.231, the weaker
arm never opening case tracking. The compaction memo, twelve arms,
0.120–0.259: its rubric asks what the record lacks, the agent reports the
fill passing; no arm clears 28 of its 108 points.
Prompt arms moved behaviour, not score: a record-audit line, a quote-the-record
verifier, a bias line, a citation rule. The lever that paid was context:
one line per document in the brief (mail subject included, 1.6 k characters)
kept the score at 0.157 and cut the run from 7.4 M to 3.79 M input tokens; a second
task kept its score and spent 80% more, so the saving is not general. Cutting
stale tool results mid-run lost: 9.70 M
tokens against 8.88 M, 0.615 against 0.808. Rewriting the transcript drops the
cached prefix, and a cached token costs a tenth of a fresh one.

**Across models.** Prompts and tools are model-blind; the only
model-dependent code is transport: a reasoning-effort table, a Claude-only cache
marker, image parts. The dev numbers came from
`deepseek-v4-1-flash`, text-only and open-weight, through the same role prompts
the entry declares for Claude Opus 5.5, so a swap is a `MODEL_NAME` change.
Two image-bound tasks dominate failures: 20 attempts, 16 zeros, because the
endpoint drops images; a second model family is untested.

## 7. Next

The contract runs on every task unless `PLE_CONTRACT=0`. A fifth arm rejected
the memo over a citation the files lack and left the same 15 failing. Next, in order: turn each
contract item into a check
the worker runs and the verifier repeats, not a sentence both read; the
not-measured `solar-witness-test-package`, whose four programmatic criteria
read a live Nextcloud snapshot this VM lacks; a second model family; and re-grades
after grading changes.

