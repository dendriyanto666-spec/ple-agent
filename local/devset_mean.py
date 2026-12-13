"""Dev-set mean score from ledger best-per-task (indicative local grader)."""
import json, collections

ROOT = "/home/hatch/workspace/ple-hackathon"
led = [json.loads(l) for l in open(f"{ROOT}/runs/ledger.jsonl")]
by = collections.defaultdict(list)
for r in led:
    by[r["task"]].append(r)

best = {}
for t, rs in by.items():
    sc = [r["score"] for r in rs if isinstance(r.get("score"), (int, float))]
    if sc:
        best[t] = max(sc)

vals = sorted(best.values())
n = len(vals)
mean = sum(vals) / n
print("scored tasks: %d  mean=%.4f  median=%.4f  zero=%d  >=0.5=%d" % (
    n, mean, vals[n // 2], sum(1 for v in vals if v == 0), sum(1 for v in vals if v >= 0.5)))
print("mean over 29-task dev_set (unscored counted as 0): %.4f" % (sum(vals) / 29))
print("top5:", [(t, round(best[t], 3)) for t in sorted(best, key=best.get, reverse=True)[:5]])
print("bottom5:", [(t, round(best[t], 3)) for t in sorted(best, key=best.get)[:5]])
