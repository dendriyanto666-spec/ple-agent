# Draft insert for §6 (cross-model generalizability, ~120 words)

Stage-1 rubric gives 15 points to "Cross-Model Generalizability". The current
writeup has none: one model, honest about it. What can be said without new runs:

- The harness is model-agnostic by construction: every role is a prompt against
  an OpenAI-compatible endpoint, `MODEL_NAME` is an env var, and nothing in
  `serve.py` assumes a tokenizer, a context window, or a vision channel. Swapping
  in a model with vision changes one branch: the planner is told drawings exist
  and the worker is allowed to read them.
- The two levers we measured are properties of the task, not the model:
  (a) the deliverable contract (what path, what sections, what must be stated)
  is text a judge can read, so enforcement works the same for any writer;
  (b) context economy is bounded by corpus size, which is fixed by the task.
- What does NOT transfer is the modality result: our 0.00 on the routing task is
  a text-only-model result, and a vision model would not reproduce it. That is
  the argument for the separate vision decision, not for the harness.
- Honest limit: one model, one run per arm. The paper's own sweep (Opus 5.5 +
  Claude Code at 50.6 %) suggests the model term dominates the harness term by
  roughly an order of magnitude, which is why we spent the budget on the two
  levers that survive a model swap rather than on tuning for ours.

Deadline check before merging: keep total <= 2000 words.
