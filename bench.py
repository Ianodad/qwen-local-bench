#!/usr/bin/env python3
"""qwen-bench: measure one MLX model on this Mac.

Modes:
  --load-only   load the model in this fresh process, print load time as JSON, exit.
  (default)     load, run speed tests (short and long prompt, 1 warm-up + N timed runs),
                then the quality suite, and write one JSON file.
Run one model per process so two models are never in memory at once.
"""
import argparse
import json
import os
import platform
import resource
import statistics
import subprocess
import sys
import time

import mlx.core as mx
import mlx_lm
from mlx_lm import load, stream_generate
from mlx_lm.sample_utils import make_sampler

from items import ITEMS, check_item, full_prompt

SPEED_MAX_TOKENS = 256
QUALITY_MAX_TOKENS = 8192
GB = 1024 ** 3

SHORT_PROMPT = (
    "Kenya is a country in East Africa with a coastline on the Indian Ocean. Its capital, Nairobi, "
    "is a regional hub for business, technology and transport. Farming is a large part of the economy, "
    "with tea, coffee and flowers among the main exports, and tourism brings visitors to its national parks. "
    "In a few sentences, explain why a city like Nairobi might attract technology start-ups."
)

PLACES = ["Nyeri", "Kitui", "Embu", "Kakamega", "Garissa", "Lamu", "Narok", "Meru", "Bungoma", "Voi"]
CROPS = ["maize", "beans", "tea", "coffee", "sorghum", "cassava", "bananas", "millet", "avocados", "mangoes"]


def long_prompt(n_records=None):
    n_records = n_records or int(os.environ.get("QB_LONG_RECORDS", "94"))
    lines = []
    for i in range(n_records):
        p = PLACES[i % 10]
        c = CROPS[(i * 3) % 10]
        lines.append("Record %d: Farm group %d near %s grows %s on %d acres, sells to %d buyers, and reported "
                     "rainfall of %d mm last season." % (i + 1, i + 1, p, c, 20 + (i * 7) % 180, 3 + (i * 5) % 40,
                                                          300 + (i * 37) % 900))
    return ("Below is a list of farm records.\n\n" + "\n".join(lines) +
            "\n\nIn three sentences, describe the general pattern in these records.")


def prompt_ids(tok, user):
    s = tok.apply_chat_template([{"role": "user", "content": user}], add_generation_prompt=True, tokenize=False)
    return tok.encode(s, add_special_tokens=False)


def generate(model, tok, ids, max_tokens):
    sampler = make_sampler(temp=0.0)
    t0 = time.perf_counter()
    ttft = None
    parts = []
    last = None
    for r in stream_generate(model, tok, ids, max_tokens=max_tokens, sampler=sampler):
        if ttft is None:
            ttft = time.perf_counter() - t0
        parts.append(r.text)
        last = r
    total = time.perf_counter() - t0
    return {
        "text": "".join(parts),
        "ttft_s": ttft,
        "total_s": total,
        "prompt_tokens": last.prompt_tokens,
        "prompt_tps": last.prompt_tps,
        "gen_tokens": last.generation_tokens,
        "gen_tps": last.generation_tps,
        "peak_mem_gb": last.peak_memory,
        "finish_reason": last.finish_reason,
    }


def split_thinking(text, finish_reason):
    """Return (answer, thinking, truncated). Applied identically to both models.

    Both chat templates open a think block inside the prompt, so the output holds the
    thinking, then a closing think tag, then the answer. We keep only the text after the
    LAST closing tag. If there is no closing tag and generation hit the token limit, the
    model never finished thinking: the answer is empty and the item is scored as a fail.
    """
    close = "</think>"
    if close in text:
        think, ans = text.rsplit(close, 1)
        return ans.strip(), think.replace("<think>", "").strip(), False
    if finish_reason == "length":
        return "", text, True
    return text.replace("<think>", "").strip(), "", False


def env_info(model_path):
    def sh(cmd):
        try:
            return subprocess.run(cmd, shell=True, capture_output=True, text=True, timeout=60).stdout.strip()
        except Exception:
            return ""
    info = {
        "chip": sh("sysctl -n machdep.cpu.brand_string"),
        "ram_gb": round(int(sh("sysctl -n hw.memsize") or 0) / GB, 1),
        "macos": sh("sw_vers -productVersion") + " (" + sh("sw_vers -buildVersion") + ")",
        "python": platform.python_version(),
        "mlx": mx.__version__,
        "mlx_lm": mlx_lm.__version__,
        "transformers": sh("'" + sys.executable + "' -c 'import transformers;print(transformers.__version__)'"),
        "model_path": model_path,
    }
    du = sh("du -sk '%s'" % model_path).split()
    info["model_size_gb"] = round(int(du[0]) / 1024 ** 2, 2) if du else None
    for f in ("config.json", "model.safetensors.index.json"):
        info["sha256_" + f] = sh("shasum -a 256 '%s/%s' | cut -c1-16" % (model_path, f))
    try:
        cfg = json.load(open(os.path.join(model_path, "config.json")))
        info["model_type"] = cfg.get("model_type")
        q = cfg.get("quantization", {})
        info["quant"] = {"bits": q.get("bits"), "group_size": q.get("group_size")}
    except Exception:
        pass
    return info


def timed_load(path):
    mx.reset_peak_memory()
    t0 = time.perf_counter()
    model, tok = load(path)
    mx.synchronize()
    return model, tok, time.perf_counter() - t0


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--model", required=True)
    ap.add_argument("--name", required=True)
    ap.add_argument("--out")
    ap.add_argument("--load-only", action="store_true")
    ap.add_argument("--runs", type=int, default=3)
    ap.add_argument("--skip-quality", action="store_true")
    ap.add_argument("--only", help="comma-separated item ids (debugging)")
    a = ap.parse_args()

    if a.load_only:
        model, tok, secs = timed_load(a.model)
        print(json.dumps({"name": a.name, "load_s": secs, "active_mem_gb": mx.get_active_memory() / GB,
                          "peak_mem_gb": mx.get_peak_memory() / GB}))
        return

    res = {"name": a.name, "env": env_info(a.model), "started": time.strftime("%Y-%m-%d %H:%M:%S %Z"),
           "settings": {"temp": 0.0, "speed_max_tokens": SPEED_MAX_TOKENS, "quality_max_tokens": QUALITY_MAX_TOKENS,
                        "runs": a.runs,
                        "chat_template": "model's own template, add_generation_prompt=True, thinking left on (default)"}}
    model, tok, secs = timed_load(a.model)
    res["load_in_bench_s"] = secs
    rendered = tok.apply_chat_template([{"role": "user", "content": "hi"}], add_generation_prompt=True, tokenize=False)
    res["template_tail"] = rendered[-40:]
    res["template_opens_think"] = rendered.rstrip().endswith("<think>")
    res["weights_mem_gb"] = mx.get_active_memory() / GB
    log = lambda *x: print(*x, file=sys.stderr, flush=True)

    res["speed"] = {}
    for label, text in (("short", SHORT_PROMPT), ("long", long_prompt())):
        ids = prompt_ids(tok, text)
        generate(model, tok, ids, SPEED_MAX_TOKENS)  # warm-up, not counted
        runs = []
        for i in range(a.runs):
            mx.reset_peak_memory()
            g = generate(model, tok, ids, SPEED_MAX_TOKENS)
            g.pop("text")
            runs.append(g)
            log(label, i, {k: round(v, 3) if isinstance(v, float) else v for k, v in g.items()})
        med = {k: statistics.median(r[k] for r in runs)
               for k in ("ttft_s", "prompt_tps", "gen_tps", "peak_mem_gb", "total_s", "gen_tokens")}
        res["speed"][label] = {"prompt_tokens": runs[0]["prompt_tokens"], "runs": runs, "median": med}

    if not a.skip_quality:
        only = set(a.only.split(",")) if a.only else None
        qa = []
        for it in ITEMS:
            if only and it["id"] not in only:
                continue
            g = generate(model, tok, prompt_ids(tok, full_prompt(it)), QUALITY_MAX_TOKENS)
            ans, think, trunc = split_thinking(g["text"], g["finish_reason"])
            ok, detail = (False, "thinking hit token limit") if trunc else check_item(it, ans)
            qa.append({"id": it["id"], "cat": it["cat"], "pass": bool(ok), "detail": detail, "answer": ans,
                       "thinking_chars": len(think), "gen_tokens": g["gen_tokens"], "total_s": g["total_s"],
                       "gen_tps": g["gen_tps"], "finish_reason": g["finish_reason"], "truncated": trunc,
                       "raw": g["text"]})
            log(it["id"], "PASS" if ok else "FAIL", detail, g["gen_tokens"], "tok", round(g["total_s"], 1), "s")
        res["quality"] = qa
        # determinism spot check: re-run the first item of each category and compare the full output text
        firsts = {}
        for q in qa:
            firsts.setdefault(q["cat"], q)
        det = {}
        for cat, q in firsts.items():
            it = next(i for i in ITEMS if i["id"] == q["id"])
            g = generate(model, tok, prompt_ids(tok, full_prompt(it)), QUALITY_MAX_TOKENS)
            det[q["id"]] = g["text"] == q["raw"]
        res["determinism_check"] = det
        log("determinism", det)

    res["max_rss_gb"] = resource.getrusage(resource.RUSAGE_SELF).ru_maxrss / GB  # bytes on macOS
    res["finished"] = time.strftime("%Y-%m-%d %H:%M:%S %Z")
    with open(a.out, "w") as f:
        json.dump(res, f, indent=1)
    log("wrote", a.out)


if __name__ == "__main__":
    main()
