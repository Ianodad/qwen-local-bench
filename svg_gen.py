#!/usr/bin/env python3
"""SVG test, generation step: one model draws every prompt in svg/prompts.json, one run per prompt.

Same generation code and thinking handling as bench.py and build_gen.py:
temperature 0, thinking on, 16,384 token limit, only the text after the last closing think tag is scored.
Saves results/svg/<model>/<prompt>/{raw.txt, answer.txt, drawing.svg, meta.json}
Optional --rerun <prompt>: generate that prompt a second time into results/svg_rerun/ to check determinism.
"""
import argparse, hashlib, json, os, re, sys, time

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
from bench import prompt_ids, generate, split_thinking, timed_load  # noqa: E402

FENCE = chr(96) * 3


def extract_svg(answer):
    """Same rule for every model and prompt:
    1. the last fenced code block that contains '<svg'
    2. else the last '<svg ... </svg>' span found anywhere in the answer
    3. else nothing."""
    blocks = re.findall(r"(?m)^[ \t]*" + FENCE + r"[ \t]*[A-Za-z0-9_+-]*[ \t]*\n(.*?)^[ \t]*" + FENCE + r"[ \t]*$",
                        answer, flags=re.S)
    for b in reversed(blocks):
        if "<svg" in b:
            return b.strip("\n") + "\n", "last fenced block containing <svg"
    spans = re.findall(r"<svg\b.*?</svg\s*>", answer, flags=re.S | re.I)
    if spans:
        return spans[-1].strip() + "\n", "last <svg>...</svg> span in answer"
    return "", "no svg found"


def run_one(model, tok, name, key, prompt, max_tokens, outdir):
    ids = prompt_ids(tok, prompt)
    g = generate(model, tok, ids, max_tokens)
    ans, think, trunc = split_thinking(g["text"], g["finish_reason"])
    svg, how = ("", "no answer: thinking hit token limit") if trunc else extract_svg(ans)
    os.makedirs(outdir, exist_ok=True)
    open(os.path.join(outdir, "raw.txt"), "w").write(g["text"])
    open(os.path.join(outdir, "answer.txt"), "w").write(ans)
    open(os.path.join(outdir, "drawing.svg"), "w").write(svg)
    meta = {"model": name, "prompt": key, "max_tokens": max_tokens, "temp": 0.0,
            "gen_tokens": g["gen_tokens"], "total_s": g["total_s"], "ttft_s": g["ttft_s"], "gen_tps": g["gen_tps"],
            "finish_reason": g["finish_reason"], "token_limit_hit": g["finish_reason"] == "length", "truncated": trunc,
            "thinking_chars": len(think), "extraction": how, "svg_bytes": len(svg.encode()),
            "svg_sha256": hashlib.sha256(svg.encode()).hexdigest()[:16],
            "raw_sha256": hashlib.sha256(g["text"].encode()).hexdigest()[:16],
            "time": time.strftime("%Y-%m-%d %H:%M:%S %Z")}
    json.dump(meta, open(os.path.join(outdir, "meta.json"), "w"), indent=1)
    print(key, meta["gen_tokens"], "tok", round(g["total_s"], 1), "s", g["finish_reason"], how, file=sys.stderr, flush=True)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--model", required=True)
    ap.add_argument("--name", required=True)
    ap.add_argument("--max-tokens", type=int, default=16384)
    ap.add_argument("--rerun", default="")
    a = ap.parse_args()
    prompts = json.load(open(os.path.join(HERE, "svg", "prompts.json")))
    model, tok, load_s = timed_load(a.model)
    print("loaded", a.name, round(load_s, 2), "s", file=sys.stderr, flush=True)
    for key, prompt in prompts.items():
        run_one(model, tok, a.name, key, prompt, a.max_tokens, os.path.join(HERE, "results", "svg", a.name, key))
    if a.rerun:
        run_one(model, tok, a.name, a.rerun, prompts[a.rerun], a.max_tokens,
                os.path.join(HERE, "results", "svg_rerun", a.name, a.rerun))


if __name__ == "__main__":
    main()
