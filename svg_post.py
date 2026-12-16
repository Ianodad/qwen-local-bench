#!/usr/bin/env python3
"""SVG test, steps 3 to 5, run on the box (needs matplotlib, Pillow, the codex CLI).
  python3 svg_post.py grids     side-by-side grids per prompt and one overview grid  -> charts/svg_*.png
  python3 svg_post.py blind     blind scoring with Codex; key kept in ../_svg_keys/   -> results/svg/blind_scores.json
  python3 svg_post.py summary   table and charts from checks, metas and blind scores  -> results/svg/svg_summary.*, charts/svg_*.png
"""
import csv, json, os, textwrap, random, re, secrets, shutil, subprocess, sys, tempfile

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from PIL import Image

HERE = os.path.dirname(os.path.abspath(__file__))
R = os.path.join(HERE, "results", "svg")
OUT = os.path.join(HERE, "charts")
os.makedirs(OUT, exist_ok=True)
KEYDIR = os.path.join(os.path.dirname(HERE), "_svg_keys")
PROMPTS = json.load(open(os.path.join(HERE, "svg", "prompts.json")))
RUBRIC = json.load(open(os.path.join(HERE, "svg", "rubric.json")))
KEYS = list(PROMPTS)
COL = {"qwen3.6-35b-a3b-4bit": "#0072B2", "qwen4-35b-a3b-4bit": "#E69F00"}
LABEL = {"qwen3.6-35b-a3b-4bit": "Qwen 3.6 35B-A3B (4-bit)", "qwen4-35b-a3b-4bit": "Qwen 4 35B-A3B (4-bit)"}
NAMES = list(COL)
TITLE = {"icon": "Simple icon (house)", "kenya_flag": "Kenyan flag", "pelican_bike": "Pelican riding a bicycle",
         "bar_chart": "Bar chart from given numbers", "matatu": "Matatu", "badge": "Logo badge with text",
         "analog_clock": "Analog clock at 3:45", "savanna_scene": "Detailed savanna sunset scene"}
plt.rcParams.update({"font.size": 15, "axes.titlesize": 19, "axes.labelsize": 16, "legend.fontsize": 14,
                     "axes.spines.top": False, "axes.spines.right": False, "figure.dpi": 150})


def meta(name, key):
    d = os.path.join(R, name, key)
    m = json.load(open(os.path.join(d, "meta.json")))
    c = json.load(open(os.path.join(d, "check.json")))
    return m, c, os.path.join(d, "render.png")


def reason(m, c):
    if m["truncated"]:
        return "No drawing: hit the token limit while thinking"
    if m["svg_bytes"] == 0:
        return "No drawing: no SVG in the answer"
    if not c["xml_valid"]:
        return "Not valid XML: " + c["xml_error"][:60]
    if not c["renders"]:
        return "Did not render: " + c["render_error"][:60]
    return ""


def draw_panel(ax, name, key, caption=True, small=False):
    m, c, png = meta(name, key)
    ax.set_xticks([]); ax.set_yticks([])
    for s in ax.spines.values():
        s.set_visible(True); s.set_color(COL[name]); s.set_linewidth(4)
    if c["renders"] and os.path.exists(png):
        ax.imshow(Image.open(png))
    else:
        ax.set_facecolor("#f2f2f2")
        ax.text(0.5, 0.5, textwrap.fill(reason(m, c), 24 if small else 34), ha="center", va="center", wrap=True, fontsize=11 if small else 14, transform=ax.transAxes,
                color="#444444")
    if caption:
        ax.set_xlabel("%d s, %s tokens%s" % (round(m["total_s"]), format(m["gen_tokens"], ","), ", hit the token limit" if m["token_limit_hit"] else ""),
                      fontsize=12 if small else 14)


def grids():
    for key in KEYS:
        fig, axes = plt.subplots(1, 2, figsize=(14, 7.6))
        for ax, name in zip(axes, NAMES):
            draw_panel(ax, name, key)
            ax.set_title(LABEL[name], color=COL[name], fontsize=20, fontweight="bold", pad=10)
        fig.suptitle(TITLE[key], fontsize=24, y=0.99)
        fig.text(0.5, 0.01, "Temperature 0, thinking on, 16,384 token limit. Drawings shown exactly as produced.", ha="center", fontsize=12, color="#555555")
        fig.tight_layout(rect=(0, 0.03, 1, 0.95))
        fig.savefig(os.path.join(OUT, "svg_%s.png" % key))
        plt.close(fig)
    fig, axes = plt.subplots(4, 4, figsize=(18, 15.5))
    for i, key in enumerate(KEYS):
        r, c0 = divmod(i, 2)
        for j, name in enumerate(NAMES):
            ax = axes[r][c0 * 2 + j]
            draw_panel(ax, name, key, caption=False, small=True)
            ax.set_title(LABEL[name], fontsize=12, color=COL[name], loc="left", fontweight="bold")
            if j == 0:
                ax.annotate(TITLE[key], xy=(0, 1), xytext=(0, 34), xycoords="axes fraction", textcoords="offset points", fontsize=15, color="#222222", fontweight="bold", annotation_clip=False)
    fig.suptitle("Same prompts, same settings: Qwen 3.6 35B-A3B (4-bit, blue) vs Qwen 4 35B-A3B (4-bit, orange)", fontsize=24, y=0.995)
    fig.tight_layout(rect=(0, 0, 1, 0.97), h_pad=2.2)
    fig.savefig(os.path.join(OUT, "svg_overview.png"))
    plt.close(fig)
    print("grids done")


def placeholder(path, text):
    fig = plt.figure(figsize=(9.6, 7.2), dpi=100)
    fig.patch.set_facecolor("#f2f2f2")
    fig.text(0.5, 0.5, text, ha="center", va="center", fontsize=22, color="#444444", wrap=True)
    fig.savefig(path)
    plt.close(fig)


def blind():
    os.makedirs(KEYDIR, exist_ok=True)
    work = tempfile.mkdtemp(prefix="svgblind-")
    rnd = random.Random(secrets.randbits(64))
    key, scores = {}, {}
    for k in KEYS:
        order = NAMES[:]
        rnd.shuffle(order)
        lab = {"A": order[0], "B": order[1]}
        key[k] = lab
        for L, name in lab.items():
            m, c, png = meta(name, k)
            dst = os.path.join(work, "%s_%s.png" % (k, L))
            if c["renders"] and os.path.exists(png):
                shutil.copy(png, dst)
            else:
                placeholder(dst, "No drawing was produced.\n(%s)" % reason(m, c).split(":")[0].replace("No drawing", "nothing to show"))
    json.dump(key, open(os.path.join(KEYDIR, "svg_key.json"), "w"), indent=1)
    for k in KEYS:
        prompt = ("You are a blind judge scoring two drawings (images A and B) made by different artists for the same brief. "
                  "Do NOT read any file other than the two attached images and do NOT run commands; judge only what you see.\n\n"
                  "BRIEF given to the artists: " + PROMPTS[k] + "\n\nCHECKLIST for this brief: " + RUBRIC["items"][k] +
                  "\n\nSCALE (integers only): " + RUBRIC["scale"] +
                  "\n\nImage 1 is drawing A and image 2 is drawing B. If an image just says that no drawing was produced, give it 0. "
                  "Reply with ONLY this JSON: {\"A\": {\"score\": <0-3>, \"reason\": \"<max 30 words>\"}, \"B\": {\"score\": <0-3>, \"reason\": \"<max 30 words>\"}}")
        a, b = [os.path.join(work, "%s_%s.png" % (k, L)) for L in "AB"]
        for attempt in range(2):
            p = subprocess.run([os.environ.get("CODEX_BIN", "codex"), "exec", "-m", "gpt-6.1-sol", "-s", "read-only", "--skip-git-repo-check",
                                "-C", work, "-i", a, "-i", b], input=prompt, capture_output=True, text=True, timeout=900)
            out = p.stdout
            got = None
            for mt in re.finditer(r"\{\s*\"A\".*?\}\s*\}", out, flags=re.S):
                try:
                    o = json.loads(mt.group(0))
                    if o["A"]["score"] in (0, 1, 2, 3) and o["B"]["score"] in (0, 1, 2, 3):
                        got = o
                except Exception:
                    pass
            if got:
                break
        scores[k] = {"raw_labels": got, "ok": bool(got)}
        open(os.path.join(KEYDIR, "codex_%s.txt" % k), "w").write(out[-6000:] + "\n" + p.stderr[-500:])
        print(k, got and (got["A"]["score"], got["B"]["score"]), flush=True)
    json.dump(scores, open(os.path.join(KEYDIR, "blind_scores_by_label.json"), "w"), indent=1)
    final = {}
    for k in KEYS:
        s = scores[k]["raw_labels"]
        if not s:
            continue
        for L in "AB":
            final.setdefault(key[k][L], {})[k] = {"score": s[L]["score"], "reason": s[L]["reason"]}
    final["_meta"] = {"reviewer": "codex exec -m gpt-6.1-sol -s read-only", "labels": "randomised per prompt, key stored outside suite in _svg_keys/svg_key.json"}
    json.dump(final, open(os.path.join(R, "blind_scores.json"), "w"), indent=1)
    shutil.copytree(work, os.path.join(KEYDIR, "blind_images"), dirs_exist_ok=True)
    print("blind done")


def summary():
    sc = json.load(open(os.path.join(R, "blind_scores.json")))
    rows, tab = [], {}
    for name in NAMES:
        for k in KEYS:
            m, c, _ = meta(name, k)
            s = sc.get(name, {}).get(k, {})
            row = {"model": name, "prompt": k, "valid_xml": c["xml_valid"], "has_viewbox": c["has_viewbox"], "renders": c["renders"],
                   "time_s": round(m["total_s"], 1), "tokens": m["gen_tokens"], "token_limit_hit": m["token_limit_hit"],
                   "svg_bytes": m["svg_bytes"], "score": s.get("score"), "reason": s.get("reason", "")}
            rows.append(row)
            tab.setdefault(name, {})[k] = row
    json.dump(rows, open(os.path.join(R, "svg_summary.json"), "w"), indent=1)
    with open(os.path.join(R, "svg_summary.csv"), "w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0]))
        w.writeheader(); w.writerows(rows)

    def grouped(vals, title, ylabel, fname, fmt, ylim=None, note=None, mark_failed=False):
        fig, ax = plt.subplots(figsize=(15, 7))
        n = len(NAMES); width = 0.8 / n
        for j, name in enumerate(NAMES):
            xs = [i + (j - (n - 1) / 2) * width for i in range(len(KEYS))]
            v = [vals(tab[name][k]) for k in KEYS]
            failed = [mark_failed and not tab[name][k]["renders"] for k in KEYS]
            bs = ax.bar(xs, [x or 0 for x in v], width * 0.95, color=COL[name], label=LABEL[name],
                        hatch=["///" if f else "" for f in failed], edgecolor=["#333333" if f else COL[name] for f in failed])
            for b, x, f in zip(bs, v, failed):
                lab = "?" if x is None else fmt.format(x)
                ax.text(b.get_x() + b.get_width() / 2, b.get_height(), lab + ("\n(attempt)" if f else ""), ha="center", va="bottom", fontsize=13)
        ax.set_xticks(range(len(KEYS)))
        ax.set_xticklabels([TITLE[k].replace(" (", "\n(").replace(" riding", "\nriding").replace(" from", "\nfrom").replace(" with", "\nwith").replace(" at ", "\nat ").replace("Detailed ", "Detailed\n") for k in KEYS], fontsize=11)
        ax.set_title(title, pad=16); ax.set_ylabel(ylabel)
        if ylim:
            ax.set_yticks([0, 1, 2, 3])
        top = max([vals(tab[n][k]) or 0 for n in NAMES for k in KEYS])
        ax.set_ylim(*(ylim or (0, top * 1.32)))
        ax.legend(frameon=False, loc="upper center", ncol=2, bbox_to_anchor=(0.5, 1.0))
        if note:
            fig.text(0.01, 0.01, note, fontsize=11, color="#555555")
        fig.tight_layout(rect=(0, 0.03, 1, 1))
        fig.savefig(os.path.join(OUT, fname)); plt.close(fig)

    note = "Scores 0 to 3 from a blind judge (Codex, model names hidden). Temperature 0, thinking on, 16,384 token limit."
    grouped(lambda r: r["score"], "Drawing score out of 3, higher is better", "Score (0 to 3)", "svg_scores.png", "{:.0f}", (0, 3.6), note)
    grouped(lambda r: r["time_s"], "Time per drawing attempt, lower is better", "Seconds (including thinking)", "svg_time.png", "{:.0f}",
            note="Seconds from prompt to the end of generation, including thinking. One run per prompt at temperature 0.\nHatched bars marked (attempt) are generations that gave no usable drawing.", mark_failed=True)
    grouped(lambda r: r["tokens"], "Tokens used per drawing attempt, lower is better", "Tokens (including thinking)", "svg_tokens.png", "{:,.0f}",
            note="The limit is 16,384 tokens. One run per prompt at temperature 0.\nHatched bars marked (attempt) are generations that gave no usable drawing.", mark_failed=True)
    print("summary done")


if __name__ == "__main__":
    {"grids": grids, "blind": blind, "summary": summary}[sys.argv[1]]()
