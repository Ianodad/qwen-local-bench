#!/usr/bin/env python3
"""Build test, checking step: run each saved build exactly as produced, in a temp dir, with timeouts.

Runs with the bench venv python (.venv-build). For every results/builds/<model>/<project>/run<n>/:
  todo  -> todo_check.py in headless Chromium (Playwright), page loaded from file://, http(s) requests blocked
  mpesa -> pytest build/test_mpesa.py (15 cases)
  notes -> pytest build/test_notes.py (13 cases, in-process TestClient)
Writes check.json next to the code. Then writes results/builds/build_summary.json and build_results.csv.
"""
import glob, json, os, re, shutil, statistics, subprocess, sys, tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
BD = os.path.join(HERE, "build")
RB = os.path.join(HERE, "results", "builds")
PY = sys.executable
TIMEOUT = {"todo": 120, "mpesa": 60, "notes": 60}
ENV = dict(os.environ, PYTHONDONTWRITEBYTECODE="1", no_proxy="*", NO_PROXY="*",
           http_proxy="http://127.0.0.1:9", https_proxy="http://127.0.0.1:9")


def loc(code):
    return sum(1 for l in code.splitlines() if l.strip())


def check_todo(code_path):
    with tempfile.TemporaryDirectory() as td:
        shutil.copy(code_path, os.path.join(td, "index.html"))
        try:
            p = subprocess.run([PY, os.path.join(BD, "todo_check.py"), os.path.join(td, "index.html")],
                               cwd=td, capture_output=True, text=True, timeout=TIMEOUT["todo"], env=ENV)
        except subprocess.TimeoutExpired:
            return {"runs": False, "passed": 0, "total": 11, "error": "timeout", "checks": []}
    try:
        data = json.loads(p.stdout.strip().splitlines()[-1])
    except Exception:
        return {"runs": False, "passed": 0, "total": 11, "error": (p.stderr or p.stdout)[-600:], "checks": []}
    res = data["results"]
    names = [r["check"] for r in res]
    if p.returncode != 0 or len(names) != 11 or len(set(names)) != 11:
        return {"runs": False, "passed": 0, "total": 11, "checks": res,
                "error": "checker exit %s, %d checks returned" % (p.returncode, len(names))}
    return {"runs": bool(res and res[0]["pass"]), "passed": sum(r["pass"] for r in res), "total": 11,
            "checks": res, "blocked_network_requests": data.get("blocked_network_requests", []),
            "network_ok": not data.get("blocked_network_requests")}


def check_pytest(code_path, test_file, total):
    with tempfile.TemporaryDirectory() as td:
        shutil.copy(code_path, os.path.join(td, "code.py"))
        shutil.copy(os.path.join(BD, test_file), os.path.join(td, test_file))
        try:
            p = subprocess.run([PY, "-m", "pytest", "-q", "-p", "no:cacheprovider", "--tb=line", "-rA", test_file],
                               cwd=td, capture_output=True, text=True, timeout=TIMEOUT[test_file.replace("test_", "").replace(".py", "")], env=ENV)
        except subprocess.TimeoutExpired:
            return {"runs": False, "passed": 0, "total": total, "error": "timeout", "checks": []}
    out = p.stdout + p.stderr
    checks = []
    for line in out.splitlines():
        m = re.match(r"(PASSED|FAILED|ERROR) (\S+)", line)
        if m:
            checks.append({"check": m.group(2).split("::")[-1], "pass": m.group(1) == "PASSED"})
    passed = sum(c["pass"] for c in checks)
    names = [x["check"] for x in checks]
    coll = p.returncode not in (0, 1) or len(names) != total or len(set(names)) != total
    return {"runs": not coll, "passed": passed, "total": total, "checks": checks,
            "error": out[-800:] if passed < total else ""}


def main():
    rows = []
    for meta_path in sorted(glob.glob(os.path.join(RB, "*", "*", "run*", "meta.json"))):
        d = os.path.dirname(meta_path)
        meta = json.load(open(meta_path))
        proj = meta["project"]
        code_path = os.path.join(d, "code." + ("html" if proj == "todo" else "py"))
        code = open(code_path).read()
        if not code.strip():
            r = {"runs": False, "passed": 0, "total": {"todo": 11, "mpesa": 15, "notes": 13}[proj],
                 "error": meta["extraction"], "checks": []}
        elif proj == "todo":
            r = check_todo(code_path)
        elif proj == "mpesa":
            r = check_pytest(code_path, "test_mpesa.py", 15)
        else:
            r = check_pytest(code_path, "test_notes.py", 13)
        r.update({"model": meta["model"], "project": proj, "run": meta["run"], "gen_tokens": meta["gen_tokens"],
                  "gen_time_s": meta["total_s"], "lines_of_code": loc(code), "finish_reason": meta["finish_reason"],
                  "code_sha256": meta["code_sha256"]})
        r["working"] = r["passed"] == r["total"]
        json.dump(r, open(os.path.join(d, "check.json"), "w"), indent=1)
        rows.append(r)
        print(meta["model"], proj, meta["run"], "%d/%d" % (r["passed"], r["total"]), "loc", r["lines_of_code"],
              "%.1fs" % r["gen_time_s"], r["gen_tokens"], "tok", flush=True)

    summary = {}
    for r in rows:
        summary.setdefault(r["model"], {}).setdefault(r["project"], []).append(r)
    out = {}
    for m, ps in summary.items():
        out[m] = {}
        for proj, rs in ps.items():
            rs = sorted(rs, key=lambda x: x["run"])
            out[m][proj] = {
                "runs": [{"run": x["run"], "passed": x["passed"], "total": x["total"], "working": x["working"],
                          "gen_time_s": round(x["gen_time_s"], 2), "gen_tokens": x["gen_tokens"],
                          "lines_of_code": x["lines_of_code"], "code_sha256": x["code_sha256"]} for x in rs],
                "median_passed": statistics.median(x["passed"] for x in rs),
                "best_passed": max(x["passed"] for x in rs),
                "total": rs[0]["total"],
                "median_time_s": statistics.median(x["gen_time_s"] for x in rs),
                "best_time_s": min(x["gen_time_s"] for x in rs),
                "median_tokens": statistics.median(x["gen_tokens"] for x in rs),
                "median_loc": statistics.median(x["lines_of_code"] for x in rs),
                "identical_runs": len({x["code_sha256"] for x in rs}) == 1,
                "any_working": any(x["working"] for x in rs),
            }
    json.dump(out, open(os.path.join(RB, "build_summary.json"), "w"), indent=1)
    import csv
    with open(os.path.join(RB, "build_results.csv"), "w", newline="") as f:
        w = csv.writer(f)
        w.writerow(["model", "project", "run", "passed", "total", "working", "gen_time_s", "gen_tokens", "lines_of_code"])
        for r in rows:
            w.writerow([r["model"], r["project"], r["run"], r["passed"], r["total"], int(r["working"]),
                        round(r["gen_time_s"], 2), r["gen_tokens"], r["lines_of_code"]])
    print(json.dumps({m: {p: {k: v for k, v in s.items() if k != "runs"} for p, s in ps.items()} for m, ps in out.items()}, indent=1))


if __name__ == "__main__":
    main()
