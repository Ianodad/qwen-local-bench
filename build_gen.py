#!/usr/bin/env python3
"""Build test, generation step: one model builds the 3 projects, N runs each.

Uses the same mlx-lm generation code and thinking handling as bench.py.
Saves results/builds/<model>/<project>/run<n>/{raw.txt, answer.txt, code.<ext>, meta.json}
"""
import argparse, json, os, re, sys, time, hashlib

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
from bench import prompt_ids, generate, split_thinking, timed_load  # noqa: E402

FENCE = "\x60\x60\x60"
EXT = {"todo": "html", "mpesa": "py", "notes": "py"}


def extract_code(answer, project):
    """Same rule for every model and project: the LAST fenced code block in the answer.
    If there is no fence, the whole answer."""
    # fences must start their own line, so inline triple backticks inside code do not end a block
    blocks = re.findall(r"(?m)^[ \t]*" + FENCE + r"[ \t]*[A-Za-z0-9_+-]*[ \t]*\n(.*?)^[ \t]*" + FENCE + r"[ \t]*$",
                        answer, flags=re.S)
    if blocks:
        return blocks[-1].strip("\n") + "\n", "last fenced block"
    return answer.strip() + "\n", "whole answer (no fence)"


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--model", required=True)
    ap.add_argument("--name", required=True)
    ap.add_argument("--runs", type=int, default=3)
    ap.add_argument("--max-tokens", type=int, default=16384)
    a = ap.parse_args()
    prompts = json.load(open(os.path.join(HERE, "build", "prompts.json")))
    model, tok, load_s = timed_load(a.model)
    log = lambda *x: print(*x, file=sys.stderr, flush=True)
    log("loaded", a.name, round(load_s, 2), "s")
    for project in ("todo", "mpesa", "notes"):
        for n in range(1, a.runs + 1):
            ids = prompt_ids(tok, prompts[project])
            g = generate(model, tok, ids, a.max_tokens)
            ans, think, trunc = split_thinking(g["text"], g["finish_reason"])
            code, how = ("", "no answer: thinking hit token limit") if trunc else extract_code(ans, project)
            out = os.path.join(HERE, "results", "builds", a.name, project, "run%d" % n)
            os.makedirs(out, exist_ok=True)
            open(os.path.join(out, "raw.txt"), "w").write(g["text"])
            open(os.path.join(out, "answer.txt"), "w").write(ans)
            open(os.path.join(out, "code." + EXT[project]), "w").write(code)
            meta = {"model": a.name, "project": project, "run": n, "max_tokens": a.max_tokens, "temp": 0.0,
                    "gen_tokens": g["gen_tokens"], "total_s": g["total_s"], "ttft_s": g["ttft_s"],
                    "gen_tps": g["gen_tps"], "finish_reason": g["finish_reason"], "truncated": trunc,
                    "thinking_chars": len(think), "extraction": how,
                    "code_sha256": hashlib.sha256(code.encode()).hexdigest()[:16],
                    "raw_sha256": hashlib.sha256(g["text"].encode()).hexdigest()[:16],
                    "time": time.strftime("%Y-%m-%d %H:%M:%S %Z")}
            json.dump(meta, open(os.path.join(out, "meta.json"), "w"), indent=1)
            log(project, n, meta["gen_tokens"], "tok", round(g["total_s"], 1), "s", g["finish_reason"], how)


if __name__ == "__main__":
    main()
