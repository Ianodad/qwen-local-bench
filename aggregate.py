#!/usr/bin/env python3
"""Turn results/<model>.json and results/<model>.load.jsonl into summary.json and CSV files. Stdlib only."""
import csv
import glob
import json
import os
import statistics

R = os.path.join(os.path.dirname(os.path.abspath(__file__)), "results")
CATS = ["math", "code", "instruction", "summary", "knowledge"]
summary = {}
for path in sorted(glob.glob(os.path.join(R, "*.json"))):
    if path.endswith("summary.json"):
        continue
    d = json.load(open(path))
    name = d["name"]
    loads = [json.loads(l) for l in open(os.path.join(R, name + ".load.jsonl")) if l.strip()]
    q = d.get("quality", [])
    s = {
        "env": d["env"], "settings": d["settings"],
        "load_s_runs": [l["load_s"] for l in loads],
        "load_s_median": statistics.median(l["load_s"] for l in loads),
        "weights_mem_gb": d["weights_mem_gb"],
        "max_rss_gb": d["max_rss_gb"],
        "speed": {k: dict(v["median"], prompt_tokens=v["prompt_tokens"]) for k, v in d["speed"].items()},
        "speed_runs": {k: v["runs"] for k, v in d["speed"].items()},
        "peak_mem_gb": max(v["median"]["peak_mem_gb"] for v in d["speed"].values()),
        "quality": {c: {"passed": sum(x["pass"] for x in q if x["cat"] == c),
                        "total": sum(1 for x in q if x["cat"] == c)} for c in CATS},
        "quality_overall": {"passed": sum(x["pass"] for x in q), "total": len(q)},
        "quality_median_gen_tokens": statistics.median(x["gen_tokens"] for x in q) if q else None,
        "quality_total_minutes": sum(x["total_s"] for x in q) / 60 if q else None,
        "quality_truncated": sum(x["truncated"] for x in q),
        "determinism_check": d.get("determinism_check"),
        "started": d["started"], "finished": d["finished"],
    }
    for c in CATS + ["overall"]:
        t = s["quality"][c] if c != "overall" else s["quality_overall"]
        t["pct"] = round(100 * t["passed"] / t["total"], 1) if t["total"] else None
    summary[name] = s
    with open(os.path.join(R, name + ".items.csv"), "w", newline="") as f:
        w = csv.writer(f)
        w.writerow(["id", "category", "pass", "gen_tokens", "seconds", "truncated", "detail"])
        for x in q:
            w.writerow([x["id"], x["cat"], int(x["pass"]), x["gen_tokens"], round(x["total_s"], 2), int(x["truncated"]), x["detail"]])

json.dump(summary, open(os.path.join(R, "summary.json"), "w"), indent=1)
with open(os.path.join(R, "results.csv"), "w", newline="") as f:
    w = csv.writer(f)
    w.writerow(["model", "metric", "value", "unit"])
    for name, s in summary.items():
        rows = [("load_time_median", s["load_s_median"], "s"), ("weights_memory", s["weights_mem_gb"], "GB"),
                ("peak_memory", s["peak_mem_gb"], "GB")]
        for k in ("short", "long"):
            sp = s["speed"][k]
            rows += [(k + "_prompt_tokens", sp["prompt_tokens"], "tokens"), (k + "_prompt_tps", sp["prompt_tps"], "tok/s"),
                     (k + "_gen_tps", sp["gen_tps"], "tok/s"), (k + "_ttft", sp["ttft_s"], "s")]
        for c in CATS + ["overall"]:
            t = s["quality"][c] if c != "overall" else s["quality_overall"]
            rows.append(("quality_" + c, t["pct"], "%% (%d/%d)" % (t["passed"], t["total"])))
        rows.append(("quality_median_gen_tokens", s["quality_median_gen_tokens"], "tokens"))
        for m, v, u in rows:
            w.writerow([name, m, round(v, 3) if isinstance(v, float) else v, u])
print(json.dumps({n: {"load": round(s["load_s_median"], 2), "peak": round(s["peak_mem_gb"], 2),
                      "short": {k: round(v, 2) for k, v in s["speed"]["short"].items()},
                      "long": {k: round(v, 2) for k, v in s["speed"]["long"].items()},
                      "quality": {c: s["quality"][c]["pct"] for c in CATS}, "overall": s["quality_overall"],
                      "med_tok": s["quality_median_gen_tokens"], "qmin": round(s["quality_total_minutes"] or 0, 1),
                      "trunc": s["quality_truncated"], "det": s["determinism_check"]} for n, s in summary.items()}, indent=1))
