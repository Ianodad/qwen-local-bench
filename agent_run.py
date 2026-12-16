#!/usr/bin/env python3
"""Agent test runner. One model, loaded once. Runs the 9 single-agent tasks, then the 3 planner/worker/reviewer workflows.
Settings are the same as the build and SVG tests: temperature 0, thinking on, 16,384 tokens per turn, the model's own chat
template with its own tool support. Resumable: a task whose result file exists is skipped.
Writes results/agent/<model>/single/<id>.json and results/agent/<model>/workflow/<id>.json
"""
import argparse, json, os, sys, time

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import agent_lib as L  # noqa: E402
import agent_tasks as T  # noqa: E402

MAX_TURNS = 10
import hashlib
HARNESS_SHA = hashlib.sha256(b"".join(open(os.path.join(HERE, n), "rb").read() for n in ("agent_lib.py", "agent_tasks.py", "agent_run.py", "bench.py"))).hexdigest()[:16]


def tool_text():
    return "\n".join("- %s: %s" % (t["function"]["name"], t["function"]["description"]) for t in L.TOOLS)


PLANNER = ("You are the PLANNER in a three-role team (planner, worker, reviewer). You cannot use tools yourself. The worker "
           "has these tools:\n" + tool_text() + "\nWrite a short plan of 1 to 6 steps that the worker can follow to complete "
           "the user's task. Reply with ONLY a JSON object of the form {\"steps\": [\"step 1\", \"step 2\"]}.")
WORKER = ("You are the WORKER in a three-role team (planner, worker, reviewer). Carry out the task by following the plan, using "
          "your tools. Dates are YYYY-MM-DD and times are 24-hour HH:MM. Money is in Kenyan shillings (KES) unless stated. "
          "When you are finished, reply with no tool call and ONLY a JSON object of the form {\"answer\": \"your final answer "
          "to the user\"}.")
REVIEWER = ("You are the REVIEWER in a three-role team (planner, worker, reviewer). You cannot use tools. You get the task, the "
            "plan, the worker's log of tool calls with their results, and the worker's final answer. Decide whether the worker "
            "completed the task fully and correctly. Reply with ONLY a JSON object of the form {\"verdict\": \"approve\", "
            "\"feedback\": \"...\"} or {\"verdict\": \"revise\", \"feedback\": \"what is wrong and what to do\"}.")


def make_gen(model, tok):
    from bench import generate
    return lambda ids, mt: generate(model, tok, ids, mt)


def one_shot(gen, tok, system, user, max_tokens):
    """A role with no tools: one generation."""
    msgs = [{"role": "system", "content": system}, {"role": "user", "content": user}]
    s = tok.apply_chat_template(msgs, add_generation_prompt=True, tokenize=False)
    g = gen(tok.encode(s, add_special_tokens=False), max_tokens)
    ans, think, trunc = L.split_thinking(g["text"], g["finish_reason"])
    return {"answer": ans, "truncated": trunc, "gen_tokens": g["gen_tokens"], "total_s": g["total_s"],
            "finish_reason": g["finish_reason"], "raw": g["text"]}


def log_text(eps):
    out = []
    for ep in eps:
        for t in ep["turns"]:
            for c in t["calls"]:
                out.append("%s(%s) -> %s" % (c["name"], json.dumps(c["args"]), c["result"]))
    return "\n".join(out) or "(no tool calls)"


def run_single(gen, tok, task, max_tokens):
    w = L.World(L.FILES_SINGLE)
    msgs = [{"role": "system", "content": T.SYSTEM}, {"role": "user", "content": task["prompt"]}]
    ep = L.run_episode(gen, tok, msgs, L.TOOLS, w, MAX_TURNS, max_tokens)
    snap = w.snapshot()
    w.close()
    ok, note = task["check"](ep["final"], snap)
    used = set(ep["tools_used"])
    tools_ok = all(t in used for t in task["expect_tools"])
    passed = bool(ok) and ep["end"] == "final" and tools_ok
    ep.update({"id": task["id"], "kind": "single", "passed": passed, "answer_correct": bool(ok) and ep["end"] == "final",
               "check_note": note, "snapshot": snap, "right_tools_used": tools_ok, "prompt": task["prompt"]})
    return ep


def run_workflow(gen, tok, task, max_tokens):
    w = L.World(L.FILES_WORKFLOW)
    rec = {"id": task["id"], "kind": "workflow", "prompt": task["prompt"], "handoffs": [], "passes": [], "turns_total": 0,
           "gen_tokens": 0, "total_s": 0.0, "notes": []}

    def add(x):
        rec["gen_tokens"] += x["gen_tokens"]
        rec["total_s"] += x["total_s"]

    # 1. planner
    p = one_shot(gen, tok, PLANNER, task["prompt"], max_tokens)
    add(p)
    rec["turns_total"] += 1
    rec["planner"] = {"answer": p["answer"], "truncated": p["truncated"], "gen_tokens": p["gen_tokens"], "total_s": p["total_s"], "raw": p["raw"]}
    pj = L.extract_json(p["answer"]) if not p["truncated"] else None
    steps = pj.get("steps") if pj else None
    h1 = isinstance(steps, list) and 1 <= len(steps) <= 6 and all(isinstance(s, str) and s.strip() for s in steps)
    rec["handoffs"].append({"name": "planner_to_worker", "ok": bool(h1)})
    plan_text = "\n".join("%d. %s" % (i + 1, s) for i, s in enumerate(steps)) if h1 else (p["answer"] or "(the planner produced no plan)")
    # 2. worker, 3. reviewer, with at most one revision round
    msgs = [{"role": "system", "content": WORKER},
            {"role": "user", "content": "TASK:\n%s\n\nPLAN:\n%s" % (task["prompt"], plan_text)}]
    feedback = None
    all_eps = []
    for rnd in (1, 2):
        if feedback is not None:
            msgs.append({"role": "user", "content": "The reviewer rejected your work. REVIEWER FEEDBACK:\n%s\n\nFix the problem (use tools if needed), "
                         "then reply with no tool call and ONLY the JSON {\"answer\": \"...\"}." % feedback})
        ep = L.run_episode(gen, tok, msgs, L.TOOLS, w, MAX_TURNS, max_tokens)
        all_eps.append(ep)
        rec["turns_total"] += ep["n_turns"]
        rec["gen_tokens"] += ep["gen_tokens"]
        rec["total_s"] += ep["total_s"]
        aj = L.extract_json(ep["final"]) if ep["end"] == "final" else None
        h2 = bool(aj) and isinstance(aj.get("answer"), str) and aj.get("answer").strip() != ""
        rec["handoffs"].append({"name": "worker_to_reviewer", "round": rnd, "ok": h2, "worker_end": ep["end"]})
        answer_text = str(aj["answer"]) if h2 else ep["final"]
        snap = w.snapshot()
        ok, note = task["check"](answer_text, snap)
        pas = {"round": rnd, "worker_end": ep["end"], "worker_turns": ep["n_turns"], "calls": ep["n_calls"],
               "invalid_calls": ep["invalid_calls"], "worker_final": ep["final"], "answer_text": answer_text,
               "checker_pass": bool(ok), "check_note": note, "snapshot": snap, "turns": ep["turns"], "token_limit_hit": ep["token_limit_hit"]}
        rec["passes"].append(pas)
        if ep["end"] != "final":
            rec["notes"].append("worker ended with %s in round %d, reviewer not called" % (ep["end"], rnd))
            break
        rv = one_shot(gen, tok, REVIEWER, "TASK:\n%s\n\nPLAN:\n%s\n\nWORKER LOG:\n%s\n\nWORKER FINAL ANSWER:\n%s" %
                      (task["prompt"], plan_text, log_text(all_eps), answer_text), max_tokens)
        add(rv)
        rec["turns_total"] += 1
        rj = L.extract_json(rv["answer"]) if not rv["truncated"] else None
        verdict = rj.get("verdict") if rj else None
        h3 = verdict in ("approve", "revise") and isinstance((rj or {}).get("feedback"), str)
        rec["handoffs"].append({"name": "reviewer_verdict", "round": rnd, "ok": h3})
        pas["reviewer"] = {"verdict": verdict, "feedback": (rj or {}).get("feedback", ""), "valid": h3, "truncated": rv["truncated"],
                           "gen_tokens": rv["gen_tokens"], "total_s": rv["total_s"], "raw": rv["raw"]}
        pas["reviewer_correct"] = h3 and ((verdict == "approve") == bool(ok))
        if verdict == "revise" and rnd == 1:
            feedback = (rj or {}).get("feedback", "") or "(no feedback given)"
            continue
        break
    last = rec["passes"][-1]
    used = {c["name"] for p_ in rec["passes"] for t_ in p_["turns"] for c in t_["calls"] if c["valid"]}
    rec["right_tools_used"] = all(t in used for t in task["expect_tools"])
    rec["answer_correct"] = bool(last["checker_pass"]) and last["worker_end"] == "final"
    rec["completed"] = rec["answer_correct"] and rec["right_tools_used"]
    rec["reviewer_approved_final"] = (last.get("reviewer") or {}).get("verdict") == "approve"
    # strict success: correct end state AND the final pass went through valid handoffs and the reviewer approved
    rec["strict_success"] = bool(rec["completed"] and rec["reviewer_approved_final"] and h1
                                 and all(h["ok"] for h in rec["handoffs"]))
    rec["revision_rounds"] = len(rec["passes"]) - 1
    rec["handoffs_ok"] = sum(1 for h in rec["handoffs"] if h["ok"])
    rec["handoffs_total"] = len(rec["handoffs"])
    rec["loops"] = sum(1 for x in rec["passes"] if x["worker_end"] == "loop")
    rec["snapshot"] = last["snapshot"]
    w.close()
    return rec


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--model", required=True)
    ap.add_argument("--name", required=True)
    ap.add_argument("--max-tokens", type=int, default=16384)
    ap.add_argument("--only", default="")
    ap.add_argument("--outdir", default="agent")
    a = ap.parse_args()
    from bench import timed_load
    model, tok, load_s = timed_load(a.model)
    print("loaded", a.name, round(load_s, 2), "s", file=sys.stderr, flush=True)
    gen = make_gen(model, tok)
    only = set(x for x in a.only.split(",") if x)
    for kind, tasks, fnc in (("single", T.SINGLE, run_single), ("workflow", T.WORKFLOWS, run_workflow)):
        d = os.path.join(HERE, "results", a.outdir, a.name, kind)
        os.makedirs(d, exist_ok=True)
        for task in tasks:
            if only and task["id"] not in only:
                continue
            f = os.path.join(d, task["id"] + ".json")
            if os.path.exists(f):
                old = json.load(open(f))
                if (old.get("harness_sha"), old.get("model_path"), old.get("max_tokens")) != (HARNESS_SHA, a.model, a.max_tokens):
                    sys.exit("existing result %s was made by a different harness version; refusing to resume" % f)
                print("skip", task["id"], file=sys.stderr, flush=True)
                continue
            t0 = time.perf_counter()
            rec = fnc(gen, tok, task, a.max_tokens)
            rec["model"] = a.name
            rec["model_path"] = a.model
            rec["harness_sha"] = HARNESS_SHA
            rec["wall_s"] = time.perf_counter() - t0
            rec["max_tokens"] = a.max_tokens
            rec["time"] = time.strftime("%Y-%m-%d %H:%M:%S %Z")
            json.dump(rec, open(f, "w"), indent=1)
            print(kind, task["id"], "pass" if rec.get("passed", rec.get("completed")) else "FAIL", "turns",
                  rec.get("n_turns", rec.get("turns_total")), "tok", rec["gen_tokens"], round(rec["wall_s"], 1), "s", file=sys.stderr, flush=True)


if __name__ == "__main__":
    main()
