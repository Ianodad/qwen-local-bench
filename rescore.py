#!/usr/bin/env python3
"""Re-score saved raw model outputs with the current checkers in items.py (no model is loaded).

Each results/<model>.json keeps every raw output, so checker fixes can be applied after a run
without re-running the models. The score from run time is kept as pass_at_run.
"""
import glob
import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
from items import ITEMS, check_item  # noqa: E402

BYID = {i["id"]: i for i in ITEMS}


def split_thinking(text, finish_reason):  # same rule as bench.py
    close = "</think>"
    if close in text:
        think, ans = text.rsplit(close, 1)
        return ans.strip(), think.replace("<think>", "").strip(), False
    if finish_reason == "length":
        return "", text, True
    return text.replace("<think>", "").strip(), "", False


for path in sorted(glob.glob(os.path.join(HERE, "results", "*.json"))):
    if path.endswith("summary.json"):
        continue
    d = json.load(open(path))
    changed = 0
    for q in d.get("quality", []):
        ans, think, trunc = split_thinking(q["raw"], q["finish_reason"])
        ok, detail = (False, "thinking hit token limit") if trunc else check_item(BYID[q["id"]], ans)
        q.setdefault("pass_at_run", q["pass"])
        if bool(ok) != q["pass"]:
            changed += 1
            print(d["name"], q["id"], q["pass"], "->", bool(ok), detail)
        q["pass"], q["detail"], q["answer"] = bool(ok), detail, ans
    json.dump(d, open(path, "w"), indent=1)
    print(d["name"], "rescored,", changed, "changed")
