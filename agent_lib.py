#!/usr/bin/env python3
"""Agent test harness: tool schemas, deterministic simulated backends, parser, validator and episode loop.
Standard library only. The model call is injected (gen_fn) so the loop can be unit tested without a model.
Same code, same settings for every model: temperature 0, thinking on, 16,384 token limit per turn.
"""
import ast, copy, datetime, json, operator, os, re, shutil, tempfile

DATE = {"type": "string", "pattern": r"^\d{4}-\d{2}-\d{2}$", "description": "Date as YYYY-MM-DD"}
TIME = {"type": "string", "pattern": r"^\d{2}:\d{2}$", "description": "Time of day as HH:MM, 24-hour"}
CCY = {"type": "string", "enum": ["KES", "USD", "EUR", "GBP"]}


def fn(name, desc, props, required):
    return {"type": "function", "function": {"name": name, "description": desc,
            "parameters": {"type": "object", "properties": props, "required": required, "additionalProperties": False}}}


TOOLS = [
    fn("calculator", "Evaluate an arithmetic expression. Supports + - * / ** % and parentheses. Returns the number.",
       {"expression": {"type": "string", "description": "For example (12 + 3) * 4"}}, ["expression"]),
    fn("mpesa_transactions", "List M-Pesa transactions (newest last) between two dates, inclusive, optionally of one type.",
       {"start_date": DATE, "end_date": DATE,
        "type": {"type": "string", "enum": ["sent", "received", "paid", "airtime", "withdraw"],
                 "description": "Optional filter"}}, ["start_date", "end_date"]),
    fn("mpesa_balance", "Get the current M-Pesa balance in KES.", {}, []),
    fn("calendar_list", "List the calendar events on one date.", {"date": DATE}, ["date"]),
    fn("book_slot", "Book a calendar slot. Fails if it overlaps an existing event.",
       {"date": DATE, "start": TIME, "end": TIME, "title": {"type": "string"}}, ["date", "start", "end", "title"]),
    fn("get_exchange_rate", "Get the exchange rate: how many units of to_currency one unit of from_currency buys.",
       {"from_currency": CCY, "to_currency": CCY}, ["from_currency", "to_currency"]),
    fn("list_files", "List the files and folders in a folder of the workspace. Use . for the top folder.",
       {"directory": {"type": "string"}}, ["directory"]),
    fn("read_file", "Read a text file from the workspace.", {"path": {"type": "string"}}, ["path"]),
    fn("write_file", "Write a text file in the workspace (creates folders, replaces an existing file).",
       {"path": {"type": "string"}, "content": {"type": "string"}}, ["path", "content"]),
]
TOOL_BY_NAME = {t["function"]["name"]: t for t in TOOLS}

# ---- fixed made-up data -------------------------------------------------------------------------
_LEDGER_RAW = [
    ("2026-10-29", "sent", "Wanjiku Kamau", 1200), ("2026-11-02", "received", "Otieno Odhiambo", 5000),
    ("2026-11-03", "sent", "Wanjiku Kamau", 800), ("2026-11-05", "airtime", "Safaricom", 100),
    ("2026-11-07", "paid", "KPLC Prepaid", 2500), ("2026-11-09", "sent", "Brian Mutiso", 3500),
    ("2026-11-12", "received", "Akinyi Ouma", 12000), ("2026-11-14", "airtime", "Safaricom", 250),
    ("2026-11-15", "sent", "Faith Njeri", 1500), ("2026-11-18", "paid", "Naivas Supermarket", 4200),
    ("2026-11-21", "received", "Otieno Odhiambo", 3000), ("2026-11-24", "sent", "Brian Mutiso", 2000),
    ("2026-11-26", "airtime", "Safaricom", 50), ("2026-11-28", "sent", "Wanjiku Kamau", 2300),
    ("2026-12-01", "received", "Akinyi Ouma", 8000), ("2026-12-03", "sent", "Faith Njeri", 600),
]


def _build_ledger():
    bal, out = 20000, []
    for i, (d, t, who, amt) in enumerate(_LEDGER_RAW, 1):
        bal += amt if t == "received" else -amt
        out.append({"id": "TX%04d" % i, "date": d, "type": t, "counterparty": who, "amount_kes": amt, "balance_after_kes": bal})
    return out


LEDGER = _build_ledger()

CALENDAR = {
    "2026-12-14": [("Team sync", "09:00", "10:30"), ("Client call", "11:00", "12:30"), ("Lunch", "13:00", "14:00")],
    "2026-12-15": [("Team sync", "09:00", "09:30"), ("Inbox triage", "09:30", "10:00")],
    "2026-12-16": [("Budget", "09:00", "10:00"), ("Break", "10:00", "10:15"), ("Supplier call", "11:00", "12:00")],
}
RATES = {("KES", "USD"): 0.00774, ("USD", "KES"): 129.2, ("KES", "EUR"): 0.00712, ("EUR", "KES"): 140.4,
         ("KES", "GBP"): 0.00611, ("GBP", "KES"): 163.7, ("USD", "EUR"): 0.92, ("EUR", "USD"): 1.087,
         ("USD", "GBP"): 0.79, ("GBP", "USD"): 1.266, ("EUR", "GBP"): 0.858, ("GBP", "EUR"): 1.166}
FILES_SINGLE = {
    "notes/expenses.csv": "date,category,amount\n2026-11-01,food,450\n2026-11-02,transport,200\n2026-11-03,food,1250.50\n"
                          "2026-11-05,airtime,100\n2026-11-08,food,780\n2026-11-09,transport,350\n2026-11-12,food,320.25\n",
    "notes/readme.txt": "Personal expense notes for November 2026.\n",
}
FILES_WORKFLOW = {
    "data/sales.csv": "region,product,amount\nNairobi,tea,1200\nMombasa,tea,800\nNairobi,coffee,2200\nKisumu,coffee,500\n"
                      "Mombasa,coffee,1500\nNairobi,tea,300\nKisumu,tea,950\n",
    "invoices/inv_104.txt": "Invoice 104\nSupplier: Mara Tents Ltd\nAmount: USD 1250\nDue: 2026-12-18\n",
}

_OPS = {ast.Add: operator.add, ast.Sub: operator.sub, ast.Mult: operator.mul, ast.Div: operator.truediv,
        ast.Pow: operator.pow, ast.Mod: operator.mod}


def _calc(node):
    if isinstance(node, ast.Expression):
        return _calc(node.body)
    if isinstance(node, ast.Constant) and isinstance(node.value, (int, float)) and not isinstance(node.value, bool):
        return node.value
    if isinstance(node, ast.BinOp) and type(node.op) in _OPS:
        a, b = _calc(node.left), _calc(node.right)
        if isinstance(node.op, ast.Pow) and abs(b) > 100:
            raise ValueError("exponent too large")
        return _OPS[type(node.op)](a, b)
    if isinstance(node, ast.UnaryOp) and isinstance(node.op, (ast.USub, ast.UAdd)):
        v = _calc(node.operand)
        return -v if isinstance(node.op, ast.USub) else v
    raise ValueError("unsupported expression")


def _mins(t):
    h, m = t.split(":")
    return int(h) * 60 + int(m)


class World:
    def __init__(self, files):
        self.dir = tempfile.mkdtemp(prefix="agentbox-")
        for p, c in files.items():
            fp = os.path.join(self.dir, p)
            os.makedirs(os.path.dirname(fp), exist_ok=True)
            open(fp, "w").write(c)
        self.calendar = {d: [{"title": t, "start": s, "end": e} for (t, s, e) in ev] for d, ev in CALENDAR.items()}
        self.bookings = []
        self.log = []

    def close(self):
        shutil.rmtree(self.dir, ignore_errors=True)

    def _path(self, rel):
        if not isinstance(rel, str) or os.path.isabs(rel):
            raise ValueError("path must be a relative path inside the workspace")
        full = os.path.realpath(os.path.join(self.dir, rel))
        if not (full == os.path.realpath(self.dir) or full.startswith(os.path.realpath(self.dir) + os.sep)):
            raise ValueError("path is outside the workspace")
        return full

    def snapshot(self):
        files = {}
        for root, _, names in os.walk(self.dir):
            for n in names:
                fp = os.path.join(root, n)
                files[os.path.relpath(fp, self.dir)] = open(fp, errors="replace").read()
        return {"files": files, "bookings": copy.deepcopy(self.bookings)}

    def call(self, name, a):
        """Run a (schema-valid) tool call. Returns a JSON-able dict; errors come back as {"error": ...}."""
        try:
            r = getattr(self, "t_" + name)(**a)
        except Exception as e:
            r = {"error": "%s: %s" % (type(e).__name__, e)}
        self.log.append({"tool": name, "args": a, "ok": "error" not in r})
        return r

    def t_calculator(self, expression):
        v = _calc(ast.parse(expression.strip(), mode="eval"))
        if isinstance(v, float) and v == int(v) and abs(v) < 1e15:
            v = int(v)
        elif isinstance(v, float):
            v = round(v, 10)
        return {"result": v}

    def t_mpesa_transactions(self, start_date, end_date, type=None):
        rows = [r for r in LEDGER if start_date <= r["date"] <= end_date and (type is None or r["type"] == type)]
        return {"count": len(rows), "transactions": rows}

    def t_mpesa_balance(self):
        return {"balance_kes": LEDGER[-1]["balance_after_kes"], "as_of": LEDGER[-1]["date"]}

    def t_calendar_list(self, date):
        return {"date": date, "events": sorted(self.calendar.get(date, []), key=lambda e: e["start"])}

    def t_book_slot(self, date, start, end, title):
        s, e = _mins(start), _mins(end)
        if not (0 <= s < e <= 24 * 60):
            return {"error": "invalid time range"}
        for ev in self.calendar.get(date, []):
            if s < _mins(ev["end"]) and _mins(ev["start"]) < e:
                return {"error": "conflict with '%s' %s-%s" % (ev["title"], ev["start"], ev["end"])}
        self.calendar.setdefault(date, []).append({"title": title, "start": start, "end": end})
        self.bookings.append({"date": date, "start": start, "end": end, "title": title})
        return {"booking_id": "B%03d" % len(self.bookings), "date": date, "start": start, "end": end, "title": title}

    def t_get_exchange_rate(self, from_currency, to_currency):
        if from_currency == to_currency:
            return {"rate": 1}
        return {"from": from_currency, "to": to_currency, "rate": RATES[(from_currency, to_currency)]}

    def t_list_files(self, directory):
        p = self._path(directory)
        if not os.path.isdir(p):
            return {"error": "no such folder: %s" % directory}
        return {"directory": directory, "entries": sorted(n + ("/" if os.path.isdir(os.path.join(p, n)) else "") for n in os.listdir(p))}

    def t_read_file(self, path):
        p = self._path(path)
        if not os.path.isfile(p):
            return {"error": "FileNotFound: %s" % path}
        return {"path": path, "content": open(p, errors="replace").read()}

    def t_write_file(self, path, content):
        p = self._path(path)
        os.makedirs(os.path.dirname(p), exist_ok=True)
        open(p, "w").write(content)
        return {"written": path, "bytes": len(content.encode())}


# ---- parsing and validation (same rules for every model) -----------------------------------------
CALL_RE = re.compile(r"<tool_call>\s*<function=([^>\s]+)>(.*?)</function>\s*</tool_call>", re.S)
PARAM_RE = re.compile(r"<parameter=([^>\s]+)>\n?(.*?)\n?</parameter>", re.S)


def _coerce(val, schema):
    t = schema.get("type")
    if t == "string":
        return val
    v = val.strip()
    if t == "integer":
        return int(v)
    if t == "number":
        f = float(v)
        return int(f) if f == int(f) and re.fullmatch(r"-?\d+", v) else f
    if t == "boolean":
        if v.lower() in ("true", "false"):
            return v.lower() == "true"
        raise ValueError("not a boolean")
    if t in ("array", "object"):
        return json.loads(v)
    return val


def validate(args, schema):
    errs = []
    props = schema.get("properties", {})
    for r in schema.get("required", []):
        if r not in args:
            errs.append("missing required argument '%s'" % r)
    for k, v in args.items():
        if k not in props:
            errs.append("unknown argument '%s'" % k)
            continue
        p = props[k]
        t = p.get("type")
        ok = {"string": isinstance(v, str), "number": isinstance(v, (int, float)) and not isinstance(v, bool),
              "integer": isinstance(v, int) and not isinstance(v, bool), "boolean": isinstance(v, bool)}.get(t, True)
        if not ok:
            errs.append("argument '%s' must be %s" % (k, t))
            continue
        if "enum" in p and v not in p["enum"]:
            errs.append("argument '%s' must be one of %s" % (k, p["enum"]))
        if "pattern" in p and isinstance(v, str):
            if not re.search(p["pattern"], v):
                errs.append("argument '%s' does not match the required format" % k)
            elif p["pattern"] == DATE["pattern"]:
                try:
                    datetime.date.fromisoformat(v)
                except ValueError:
                    errs.append("argument '%s' is not a real calendar date" % k)
            elif p["pattern"] == TIME["pattern"] and not (int(v[:2]) < 24 and int(v[3:]) < 60):
                errs.append("argument '%s' is not a real time of day" % k)
    return errs


def parse_calls(ans):
    """Returns (content_before_calls, calls, parse_problem). Each call: name, args, errors (list)."""
    first = ans.find("<tool_call>")
    if first < 0:
        return ans.strip(), [], ""
    content = ans[:first].strip()
    calls = []
    for name, body in CALL_RE.findall(ans):
        errs, args = [], {}
        tool = TOOL_BY_NAME.get(name)
        if tool is None:
            errs.append("unknown tool '%s'" % name)
        schema = tool["function"]["parameters"] if tool else {"properties": {}}
        seen_k = set()
        for k, v in PARAM_RE.findall(body):
            if k in seen_k:
                errs.append("argument '%s' given twice" % k)
            seen_k.add(k)
            try:
                args[k] = _coerce(v, schema.get("properties", {}).get(k, {"type": "string"}))
            except Exception as e:
                args[k] = v
                errs.append("argument '%s' could not be read as %s" % (k, schema["properties"][k].get("type")))
        if PARAM_RE.sub("", body).strip():
            errs.append("unparsed text inside the function block")
        if tool and not errs:
            errs += validate(args, schema)
        calls.append({"name": name, "args": args, "errors": errs})
    for _ in range(ans.count("<tool_call>") - len(calls)):
        calls.append({"name": "unparsed_block", "args": {}, "errors": ["a <tool_call> block could not be parsed"]})
    problem = "" if calls else "a <tool_call> block was present but could not be parsed"
    return content, calls, problem


def extract_json(text):
    """Same rule for every role: the last fenced block that parses as a JSON object, else the span from the
    first '{' to the last '}'. Returns a dict or None."""
    fence = chr(96) * 3
    for b in reversed(re.findall(r"(?m)^[ \t]*" + fence + r"[ \t]*[A-Za-z0-9]*[ \t]*\n(.*?)^[ \t]*" + fence, text, flags=re.S)):
        try:
            o = json.loads(b)
            if isinstance(o, dict):
                return o
        except Exception:
            pass
    i, j = text.find("{"), text.rfind("}")
    if 0 <= i < j:
        try:
            o = json.loads(text[i:j + 1])
            if isinstance(o, dict):
                return o
        except Exception:
            pass
    return None


def split_thinking(text, finish_reason):
    close = "</think>"
    if close in text:
        think, ans = text.rsplit(close, 1)
        return ans.strip(), think.replace("<think>", "").strip(), finish_reason == "length"
    if finish_reason == "length":
        return "", text, True
    return text.replace("<think>", "").strip(), "", False


def run_episode(gen_fn, tok, messages, tools, world, max_turns=10, max_tokens=16384, loop_limit=3):
    """gen_fn(ids, max_tokens) -> dict like bench.generate. Mutates messages. Ends on: final (no tool call),
    turn_cap, token_limit (no answer after thinking), loop (same call 3 times)."""
    turns, seen, final, end = [], {}, "", "turn_cap"
    for t in range(1, max_turns + 1):
        s = tok.apply_chat_template(messages, tools=tools or None, add_generation_prompt=True, tokenize=False)
        ids = tok.encode(s, add_special_tokens=False)
        g = gen_fn(ids, max_tokens)
        ans, think, trunc = split_thinking(g["text"], g["finish_reason"])
        rec = {"turn": t, "prompt_tokens": g.get("prompt_tokens"), "gen_tokens": g["gen_tokens"], "total_s": g["total_s"],
               "finish_reason": g["finish_reason"], "thinking_chars": len(think), "answer": ans, "calls": [], "raw": g["text"]}
        turns.append(rec)
        if trunc:
            end = "token_limit"
            break
        content, calls, problem = parse_calls(ans)
        if not calls:
            if problem or "<tool_call>" in ans:
                rec["parse_problem"] = problem
                messages.append({"role": "assistant", "content": ans})
                messages.append({"role": "user", "content": "Error: your tool call could not be parsed. Use the exact tool call format."})
                continue
            final, end = ans, "final"
            messages.append({"role": "assistant", "content": ans})
            break
        messages.append({"role": "assistant", "content": content,
                         "tool_calls": [{"type": "function", "function": {"name": c["name"], "arguments": c["args"]}} for c in calls]})
        looped = False
        for c in calls:
            if c["errors"]:
                res = {"error": "invalid call: " + "; ".join(c["errors"])}
            else:
                res = world.call(c["name"], c["args"])
            key = c["name"] + json.dumps(c["args"], sort_keys=True) + json.dumps(res, sort_keys=True)
            seen[key] = seen.get(key, 0) + 1
            if seen[key] >= loop_limit:
                looped = True
            rec["calls"].append({"name": c["name"], "args": c["args"], "valid": not c["errors"], "errors": c["errors"],
                                 "result": json.dumps(res)})
            messages.append({"role": "tool", "content": json.dumps(res)})
        if looped:
            end = "loop"
            break
    allc = [c for r in turns for c in r["calls"]]
    return {"end": end, "final": final, "turns": turns, "n_turns": len(turns), "n_calls": len(allc),
            "invalid_calls": sum(1 for c in allc if not c["valid"]),
            "parse_problems": sum(1 for r in turns if r.get("parse_problem")),
            "tools_used": sorted({c["name"] for c in allc if c["valid"]}),
            "gen_tokens": sum(r["gen_tokens"] for r in turns), "total_s": sum(r["total_s"] for r in turns),
            "token_limit_hit": any(r["finish_reason"] == "length" for r in turns)}
