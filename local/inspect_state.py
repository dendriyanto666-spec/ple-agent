"""Dev-set coverage: dev_set.yaml ids vs artifacts manifest vs ledger scores."""
import json, os, re, collections

ROOT = "/home/hatch/workspace/ple-hackathon"

ds = open(f"{ROOT}/ple-kit/eval/dev_set.yaml").read()
ids = re.findall(r"^\s*-\s*(?:id:\s*)?([a-z0-9][a-z0-9\-]+)\s*$", ds, re.M)
ids = [i for i in ids if i not in ("tasks", "eval", "dev_set")]
print("dev_set entries:", len(ids))

man = json.load(open(f"{ROOT}/ple-agent/artifacts/manifest.json"))
mids = [t["id"] if isinstance(t, dict) else t for t in man["tasks"]]
print("manifest ids:", len(mids))
print("in dev_set not in manifest:", sorted(set(ids) - set(mids)))
print("in manifest not in dev_set:", sorted(set(mids) - set(ids)))

led = [json.loads(l) for l in open(f"{ROOT}/runs/ledger.jsonl")]
by = collections.defaultdict(list)
for r in led:
    by[r["task"]].append(r)
print("\ntask | runs | best_score | min_in_tok | family | grading")
for t in sorted(by):
    rs = by[t]
    sc = [r["score"] for r in rs if isinstance(r.get("score"), (int, float))]
    tok = [r["in_tokens"] for r in rs if isinstance(r.get("in_tokens"), int)]
    print("%-34s %2d  %-7s %-9s %-14s %s" % (
        t, len(rs), ("%.3f" % max(sc)) if sc else "-",
        ("%.2fM" % (min(tok) / 1e6)) if tok else "-",
        rs[-1].get("family"), rs[-1].get("grading")))
print("\ntasks with a run:", len(by), "/ dev_set", len(ids))
print("dev_set tasks never run:", sorted(set(ids) - set(by)))
