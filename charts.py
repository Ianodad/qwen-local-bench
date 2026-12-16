#!/usr/bin/env python3
"""Draw the charts from results/summary.json. Needs matplotlib (run anywhere it is installed)."""
import json
import os

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

HERE = os.path.dirname(os.path.abspath(__file__))
S = json.load(open(os.path.join(HERE, "results", "summary.json")))
OUT = os.path.join(HERE, "charts")
os.makedirs(OUT, exist_ok=True)
# Okabe-Ito colorblind-friendly palette
COL = {"qwen3.6-35b-a3b-4bit": "#0072B2", "qwen4-35b-a3b-4bit": "#E69F00"}
LABEL = {"qwen3.6-35b-a3b-4bit": "Qwen 3.6 35B-A3B (4-bit)", "qwen4-35b-a3b-4bit": "Qwen 4 35B-A3B (4-bit)"}
NAMES = [n for n in ["qwen3.6-35b-a3b-4bit", "qwen4-35b-a3b-4bit"] if n in S]
plt.rcParams.update({"font.size": 15, "axes.titlesize": 19, "axes.labelsize": 16, "legend.fontsize": 14,
                     "axes.spines.top": False, "axes.spines.right": False, "figure.dpi": 150})


def grouped(groups, values_by_model, title, ylabel, fname, fmt="{:.0f}", ylim=None, note=None):
    fig, ax = plt.subplots(figsize=(11, 6.5))
    n = len(NAMES)
    width = 0.8 / n
    for j, name in enumerate(NAMES):
        xs = [i + (j - (n - 1) / 2) * width for i in range(len(groups))]
        vals = values_by_model[name]
        bars = ax.bar(xs, vals, width * 0.95, color=COL[name], label=LABEL[name])
        for b, v in zip(bars, vals):
            ax.text(b.get_x() + b.get_width() / 2, b.get_height(), fmt.format(v), ha="center", va="bottom", fontsize=14)
    ax.set_xticks(range(len(groups)))
    ax.set_xticklabels(groups)
    ax.set_title(title, pad=16)
    ax.set_ylabel(ylabel)
    if ylim:
        ax.set_ylim(*ylim)
    else:
        ax.set_ylim(0, max(max(v) for v in values_by_model.values()) * 1.3)
    ax.legend(frameon=False, loc="upper center", ncol=2, bbox_to_anchor=(0.5, 1.0))
    if note:
        fig.text(0.01, 0.01, note, fontsize=11, color="#555555")
    fig.tight_layout(rect=(0, 0.03, 1, 1))
    fig.savefig(os.path.join(OUT, fname))
    plt.close(fig)


NOTE = "%s, %s GB RAM, MLX. Median of 3 runs." % (S[NAMES[0]]["env"]["chip"], int(S[NAMES[0]]["env"]["ram_gb"]))
grouped(["Short question", "Long document (~4k tokens)"],
        {n: [S[n]["speed"]["short"]["gen_tps"], S[n]["speed"]["long"]["gen_tps"]] for n in NAMES},
        "Writing speed: tokens per second, higher is better", "Tokens per second", "speed_writing.png", note=NOTE)
grouped(["Short question", "Long document (~4k tokens)"],
        {n: [S[n]["speed"]["short"]["prompt_tps"], S[n]["speed"]["long"]["prompt_tps"]] for n in NAMES},
        "Reading speed: prompt tokens per second, higher is better", "Tokens per second", "speed_reading.png", note=NOTE)
grouped(["Short question", "Long document (~4k tokens)"],
        {n: [S[n]["speed"]["short"]["ttft_s"], S[n]["speed"]["long"]["ttft_s"]] for n in NAMES},
        "Wait before the first generated token, lower is better", "Seconds", "time_to_first_token.png", fmt="{:.2f}",
        note=NOTE + "\nThe timer stops at the first generated token, which can be part of the model's thinking, not the first word of the answer.")
# Units: peak_mem_gb is mlx-lm's last.peak_memory, which is bytes / 1e9 (decimal GB).
# weights_mem_gb was computed by bench.py as active memory / 2**30, so it is GiB. Convert it to decimal GB.
GIB_TO_GB = 1024 ** 3 / 1e9
grouped(["Peak memory while running", "Model weights alone"],
        {n: [S[n]["peak_mem_gb"], S[n]["weights_mem_gb"] * GIB_TO_GB] for n in NAMES},
        "MLX memory used, lower is better", "Gigabytes (GB, 1 GB = 10^9 bytes)", "memory.png", fmt="{:.1f}",
        note=NOTE.replace("Median of 3 runs.", "MLX memory allocation, not total system RAM."))
grouped(["Load time"], {n: [S[n]["load_s_median"]] for n in NAMES},
        "Time to load the model, lower is better", "Seconds", "load_time.png", fmt="{:.1f}", note=NOTE)
CATS = ["math", "code", "instruction", "summary", "knowledge"]
CATL = ["Math", "Coding", "Following\ninstructions", "Summaries", "Knowledge"]
grouped(CATL, {n: [S[n]["quality"][c]["pct"] for c in CATS] for n in NAMES},
        "Share of test questions answered correctly, higher is better", "Percent correct", "quality_by_category.png",
        ylim=(0, 130), note="%d questions in total, checked automatically. Thinking mode on." % S[NAMES[0]]["quality_overall"]["total"])

grouped(["Time to answer all 42 questions"], {n: [S[n]["quality_total_minutes"]] for n in NAMES},
        "Total time to finish the quiz, lower is better", "Minutes", "quiz_time.png", fmt="{:.1f}",
        note="Includes the model's hidden thinking. Same 42 questions, same settings.")
grouped(["Tokens written per question (median)"], {n: [S[n]["quality_median_gen_tokens"]] for n in NAMES},
        "How much each model writes per answer, thinking included", "Tokens", "tokens_per_answer.png", fmt="{:.1f}",
        note="Median over the 42 quiz questions.")

fig, ax = plt.subplots(figsize=(10, 7))
for n in NAMES:
    x = S[n]["speed"]["short"]["gen_tps"]
    y = S[n]["quality_overall"]["pct"]
    ax.scatter([x], [y], s=500, color=COL[n], label=LABEL[n], zorder=3, edgecolor="black", linewidth=1)
    ax.annotate("%s\n%.0f tok/s, %.0f%%" % (LABEL[n], x, y), (x, y), textcoords="offset points", xytext=(0, 22),
                ha="center", fontsize=14)
xs = [S[n]["speed"]["short"]["gen_tps"] for n in NAMES]
ys = [S[n]["quality_overall"]["pct"] for n in NAMES]
ax.set_xlim(0, max(xs) * 1.3)
ax.set_ylim(max(0, min(ys) - 30), 108)
ax.set_xlabel("Writing speed, tokens per second (further right is faster)")
ax.set_ylabel("Questions correct, % (higher is better)")
ax.set_title("Speed vs quality: top right is best", pad=16)
fig.text(0.01, 0.01, "Writing speed: median of 3 short-question speed runs. Quality: share of the 42 quiz questions correct, a separate run.", fontsize=11, color="#555555")
ax.grid(alpha=0.3)
fig.tight_layout(rect=(0, 0.03, 1, 1))
fig.savefig(os.path.join(OUT, "speed_vs_quality.png"))
plt.close(fig)
print("charts:", sorted(os.listdir(OUT)))
