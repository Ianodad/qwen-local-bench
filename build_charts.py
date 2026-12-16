#!/usr/bin/env python3
"""Build-test charts from results/builds/build_summary.json (matplotlib, Okabe-Ito palette)."""
import json
import os

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

HERE = os.path.dirname(os.path.abspath(__file__))
S = json.load(open(os.path.join(HERE, "results", "builds", "build_summary.json")))
OUT = os.path.join(HERE, "charts")
os.makedirs(OUT, exist_ok=True)
COL = {"qwen3.6-35b-a3b-4bit": "#0072B2", "qwen4-35b-a3b-4bit": "#E69F00"}
LABEL = {"qwen3.6-35b-a3b-4bit": "Qwen 3.6 35B-A3B (4-bit)", "qwen4-35b-a3b-4bit": "Qwen 4 35B-A3B (4-bit)"}
NAMES = [n for n in COL if n in S]
MISS_LABEL = {
    ("qwen3.6-35b-a3b-4bit", "mpesa"): "finished\nin 183 s,\n7/15 tests\npassed",
    ("qwen4-35b-a3b-4bit", "mpesa"): "hit the\ntoken limit\nat 298 s,\nno answer",
}
PROJ = [("todo", "To-do web app"), ("mpesa", "M-Pesa SMS parser"), ("notes", "Notes REST API")]
plt.rcParams.update({"font.size": 15, "axes.titlesize": 19, "axes.labelsize": 16, "legend.fontsize": 14,
                     "axes.spines.top": False, "axes.spines.right": False, "figure.dpi": 150})


def bars(title, ylabel, fname, value, label_fmt, note):
    fig, ax = plt.subplots(figsize=(11, 6.5))
    n = len(NAMES)
    width = 0.8 / n
    top = 0
    for j, name in enumerate(NAMES):
        xs = [i + (j - (n - 1) / 2) * width for i in range(len(PROJ))]
        vals = [value(S[name].get(p)) for p, _ in PROJ]
        nums = [v for v in vals if v is not None]
        top = max([top] + nums)
        bs = ax.bar(xs, [v or 0 for v in vals], width * 0.95, color=COL[name], label=LABEL[name])
        for b, v, (p, _) in zip(bs, vals, PROJ):
            cx = b.get_x() + b.get_width() / 2
            if v is None:
                # no working build: a labelled marker sits in this model's own slot
                txt = MISS_LABEL.get((name, p), "no working build")
                ax.plot([cx], [top * 0.02], marker="x", markersize=11, markeredgewidth=3, color=COL[name], zorder=3)
                ax.text(cx, top * 0.05, txt, ha="center", va="bottom", fontsize=12, color="#222222")
            else:
                ax.text(cx, b.get_height() + top * 0.01, label_fmt(v, S[name][p]), ha="center", va="bottom", fontsize=13)
    ax.set_xticks(range(len(PROJ)))
    ax.set_xticklabels([l for _, l in PROJ])
    ax.set_title(title, pad=16)
    ax.set_ylabel(ylabel)
    ax.set_ylim(0, top * 1.3 if top else 1)
    ax.legend(frameon=False, loc="upper center", ncol=2, bbox_to_anchor=(0.5, 1.0))
    fig.text(0.01, 0.01, note, fontsize=11, color="#555555")
    fig.tight_layout(rect=(0, 0.06, 1, 1))
    fig.savefig(os.path.join(OUT, fname))
    plt.close(fig)


bars("Hidden tests passed per project, higher is better", "Tests passed (median of 3 runs)", "build_tests_passed.png",
     lambda s: None if s is None else s["median_passed"],
     lambda v, s: "%g/%d" % (v, s["total"]) + ("" if v == s["best_passed"] else "\nbest %d" % s["best_passed"]),
     "Same prompt and settings for both models: temperature 0, thinking on, 16,384 token limit.")

bars("Time to a working build, lower is better", "Seconds, including the model's thinking", "build_time.png",
     lambda s: None if (s is None or not s["any_working"]) else s["median_time_s"],
     lambda v, s: "%.0f s" % v,
     "Median of 3 runs. Only builds that passed every hidden test count as working.\n"
     "Qwen 4 35B-A3B (4-bit) M-Pesa run 1 overlapped a 3,950 s Mac sleep (17:14 to 18:20 EAT). Its recorded 577 s is kept as recorded;\n"
     "whether the timer counted the sleep is unknown. Median of the other two runs only: 284 s (descriptive, not a replacement).")
print("ok")
