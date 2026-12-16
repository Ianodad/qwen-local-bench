#!/usr/bin/env python3
"""Agent test summary and chart from results/agent/<model>/{single,workflow}/*.json. Needs matplotlib."""
import glob, hashlib, json, os, statistics as st
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

HERE = os.path.dirname(os.path.abspath(__file__))
NAMES = ["qwen3.6-35b-a3b-4bit", "qwen4-35b-a3b-4bit"]
COL = {NAMES[0]: "#0072B2", NAMES[1]: "#E69F00"}
LABEL = {NAMES[0]: "Qwen 3.6 35B-A3B (4-bit)", NAMES[1]: "Qwen 4 35B-A3B (4-bit)"}
plt.rcParams.update({"font.size": 15, "axes.titlesize": 19, "axes.labelsize": 16, "legend.fontsize": 14,
                     "axes.spines.top": False, "axes.spines.right": False, "figure.dpi": 150})
S = {}
for n in NAMES:
    one = [json.load(open(f)) for f in sorted(glob.glob(os.path.join(HERE, "results", "agent", n, "single", "*.json")))]
    wf = [json.load(open(f)) for f in sorted(glob.glob(os.path.join(HERE, "results", "agent", n, "workflow", "*.json")))]
    S[n] = {
        "single_n": len(one), "single_pass": sum(r["passed"] for r in one), "single_turns": sum(r["n_turns"] for r in one),
        "single_calls": sum(r["n_calls"] for r in one), "single_invalid_calls": sum(r["invalid_calls"] for r in one),
        "single_loops": sum(r["end"] == "loop" for r in one), "single_token_limit": sum(r["token_limit_hit"] for r in one),
        "single_tokens": sum(r["gen_tokens"] for r in one), "single_s": round(sum(r["total_s"] for r in one), 1),
        "single_median_s": round(st.median(r["total_s"] for r in one), 1),
        "wf_n": len(wf), "wf_completed": sum(r["completed"] for r in wf), "wf_strict": sum(r["strict_success"] for r in wf),
        "wf_handoffs_ok": sum(r["handoffs_ok"] for r in wf), "wf_handoffs_total": sum(r["handoffs_total"] for r in wf),
        "wf_turns": sum(r["turns_total"] for r in wf), "wf_revisions": sum(r["revision_rounds"] for r in wf),
        "wf_loops": sum(r["loops"] for r in wf), "wf_tokens": sum(r["gen_tokens"] for r in wf),
        "wf_s": round(sum(r["total_s"] for r in wf), 1),
        "wf_token_limit_hits": sum(1 for r in wf if r["planner"]["truncated"]) + sum(1 for r in wf for p in r["passes"] if p["token_limit_hit"]),
        "wf_reviewer_correct": sum(1 for r in wf for p in r["passes"] if p.get("reviewer_correct")),
        "wf_reviewer_calls": sum(1 for r in wf for p in r["passes"] if p.get("reviewer")),
    }
json.dump(S, open(os.path.join(HERE, "results", "agent", "agent_summary.json"), "w"), indent=1)

fig, (a1, a2) = plt.subplots(1, 2, figsize=(16, 7), gridspec_kw={"width_ratios": [1.5, 1]})
groups = ["Single tasks\npassed (of 9)", "Workflows\ncorrect (of 3)", "Workflows, strict\n(of 3)", "Handoffs OK\n(of %d)" % S[NAMES[0]]["wf_handoffs_total"]]
w = 0.38
for j, n in enumerate(NAMES):
    s = S[n]
    vals = [s["single_pass"], s["wf_completed"], s["wf_strict"], s["wf_handoffs_ok"]]
    xs = [i + (j - 0.5) * w for i in range(4)]
    bs = a1.bar(xs, vals, w * 0.95, color=COL[n], label=LABEL[n])
    for b, v in zip(bs, vals):
        a1.text(b.get_x() + b.get_width() / 2, v, str(v), ha="center", va="bottom", fontsize=14)
a1.set_xticks(range(4)); a1.set_xticklabels(groups, fontsize=12)
a1.set_ylim(0, 11.5); a1.set_title("Agent test: tasks completed, higher is better", pad=14)
a1.legend(frameon=False, loc="upper center", ncol=2, bbox_to_anchor=(0.5, 1.0))
labs = ["Single tasks\n(9 tasks)", "Workflows\n(3 tasks)"]
for j, n in enumerate(NAMES):
    s = S[n]
    vals = [s["single_s"], s["wf_s"]]
    xs = [i + (j - 0.5) * w for i in range(2)]
    bs = a2.bar(xs, vals, w * 0.95, color=COL[n])
    for b, v in zip(bs, vals):
        a2.text(b.get_x() + b.get_width() / 2, v, "%d s" % round(v), ha="center", va="bottom", fontsize=14)
a2.set_xticks(range(2)); a2.set_xticklabels(labs, fontsize=12)
a2.set_ylim(0, max(S[n][k] for n in NAMES for k in ("single_s", "wf_s")) * 1.2)
a2.set_title("Total time, lower is better", pad=14); a2.set_ylabel("Seconds (including thinking)")
fig.text(0.01, 0.01, "Temperature 0, thinking on, 16,384 token limit per turn, max 10 turns per task. One run per task.", fontsize=11, color="#555555")
fig.tight_layout(rect=(0, 0.03, 1, 1))
os.makedirs(os.path.join(HERE, "charts"), exist_ok=True)
fig.savefig(os.path.join(HERE, "charts", "agent_test.png"))
print(json.dumps(S, indent=1))
P = {t["id"]: hashlib.sha256(t["prompt"].encode()).hexdigest()[:16] for t in __import__("agent_tasks").SINGLE + __import__("agent_tasks").WORKFLOWS}
print(json.dumps(P))
for f in ("agent_tasks.py", "agent_lib.py", "agent_run.py", "agent_selftest.py"):
    print(f, hashlib.sha256(open(os.path.join(HERE, f), "rb").read()).hexdigest())
