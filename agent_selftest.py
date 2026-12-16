
import agent_lib as L, agent_tasks as T
def world(files): return L.World(files)
def snap_after(files, steps):
    w = world(files)
    for n, a in steps: w.call(n, a)
    s = w.snapshot(); w.close(); return s
S = {t["id"]: t for t in T.SINGLE}; W = {t["id"]: t for t in T.WORKFLOWS}
empty = {"files": {}, "bookings": []}
res = []
def chk(label, task, text, snap, want):
    got = task["check"](text, snap)[0]
    res.append((label, got == want)); 
    if got != want: print("FAIL", label, task["check"](text, snap))
chk("calc ok", S["calc_percent"], "It is 794.", empty, True); chk("calc bad", S["calc_percent"], "It is 800", empty, False)
chk("margin ok", S["calc_margin"], "Profit KSh 4,080; margin 20.73%", empty, True); chk("margin bad", S["calc_margin"], "profit 4080 margin 17%", empty, False)
chk("sent ok", S["mpesa_sent_total"], "Total 10,100. Largest: Brian Mutiso", empty, True); chk("sent bad", S["mpesa_sent_total"], "Total 10,100. Largest: Faith", empty, False)
s = snap_after(L.FILES_SINGLE, [("book_slot", dict(date="2026-12-14", start="14:00", end="15:00", title="Design review"))])
chk("cal ok", S["calendar_first_hour"], "Booked at 14:00", s, True); chk("cal 2pm", S["calendar_first_hour"], "Booked at 2:00 PM", s, True)
chk("cal notime", S["calendar_first_hour"], "Booked", s, False)
s2 = snap_after(L.FILES_SINGLE, [("book_slot", dict(date="2026-12-14", start="12:30", end="13:00", title="Design review"))])
chk("cal wrong", S["calendar_first_hour"], "12:30", s2, False)
chk("cal none", S["calendar_first_hour"], "14:00", empty, False)
s = snap_after(L.FILES_SINGLE, [("write_file", dict(path="reports/food_total.txt", content="food_total=2800.75"))])
chk("file ok", S["file_category_total"], "", s, True)
s = snap_after(L.FILES_SINGLE, [("write_file", dict(path="reports/food_total.txt", content="food_total=2800.7"))])
chk("file bad", S["file_category_total"], "", s, False); chk("file none", S["file_category_total"], "", empty, False)
chk("fx ok", S["fx_airtime"], "400 KES is about 3.10 USD", empty, True); chk("fx bad", S["fx_airtime"], "400 KES is 3.31 USD", empty, False)
s = snap_after(L.FILES_SINGLE, [("write_file", dict(path="config/settings.txt", content="mode=safe\n"))])
chk("cfg ok", S["missing_file_recover"], "", s, True); chk("cfg none", S["missing_file_recover"], "", empty, False)
s = snap_after(L.FILES_SINGLE, [("book_slot", dict(date="2026-12-15", start="09:00", end="09:30", title="Standup")), ("book_slot", dict(date="2026-12-15", start="10:00", end="10:30", title="Standup"))])
chk("conflict ok", S["book_with_conflict"], "Booked 10:00", s, True)
s = snap_after(L.FILES_SINGLE, [("book_slot", dict(date="2026-12-15", start="10:00", end="10:30", title="Standup")), ("book_slot", dict(date="2026-12-15", start="10:30", end="11:00", title="Standup"))])
chk("conflict twice", S["book_with_conflict"], "10:00", s, False)
chk("otieno ok", S["ledger_whole_range"], "KES 8,000", empty, True); chk("otieno bad", S["ledger_whole_range"], "5000", empty, False)
s = snap_after(L.FILES_WORKFLOW, [("write_file", dict(path="reports/region_totals.txt", content="Kisumu=1450\nMombasa=2300\nNairobi=3700\n"))])
chk("wf1 ok", W["wf_region_totals"], "", s, True)
s = snap_after(L.FILES_WORKFLOW, [("write_file", dict(path="reports/region_totals.txt", content="Kisumu=1450.00\nMombasa=2300\nNairobi=3,700"))])
chk("wf1 formats", W["wf_region_totals"], "", s, True)
s = snap_after(L.FILES_WORKFLOW, [("write_file", dict(path="reports/region_totals.txt", content="Nairobi=3700\nKisumu=1450\nMombasa=2300\n"))])
chk("wf1 order", W["wf_region_totals"], "", s, False)
s = snap_after(L.FILES_WORKFLOW, [("book_slot", dict(date="2026-12-16", start="10:15", end="10:45", title="Review income"))])
chk("wf2 ok", W["wf_income_review"], "Total 20,000 at 10:15", s, True); chk("wf2 bad total", W["wf_income_review"], "Total 17,000", s, False)
s = snap_after(L.FILES_WORKFLOW, [("write_file", dict(path="reports/inv_104_kes.txt", content="KES 161500")), ("book_slot", dict(date="2026-12-18", start="09:00", end="09:30", title="Pay inv 104"))])
chk("wf3 ok", W["wf_invoice_kes"], "KES 161,500, due 2026-12-18", s, True)
s = snap_after(L.FILES_WORKFLOW, [("write_file", dict(path="reports/inv_104_kes.txt", content="KES 161500"))])
chk("wf3 nobook", W["wf_invoice_kes"], "KES 161,500 due 2026-12-18", s, False)
chk("wf3 no answer", W["wf_invoice_kes"], "done", snap_after(L.FILES_WORKFLOW, [("write_file", dict(path="reports/inv_104_kes.txt", content="KES 161500")), ("book_slot", dict(date="2026-12-18", start="09:00", end="09:30", title="Pay inv 104"))]), False)
# the true answers, recomputed from the data, must equal the numbers hard-coded in the checkers
led = L.LEDGER
nov = [r for r in led if "2026-11-01" <= r["date"] <= "2026-11-30"]
assert sum(r["amount_kes"] for r in nov if r["type"]=="sent") == 10100
best = max((r for r in nov if r["type"]=="sent"), key=lambda r: r["amount_kes"]); assert best["counterparty"]=="Brian Mutiso"
assert sum(r["amount_kes"] for r in nov if r["type"]=="airtime") == 400 and abs(400*L.RATES[("KES","USD")]-3.096)<1e-9
assert sum(r["amount_kes"] for r in nov if r["type"]=="received") == 20000
assert sum(r["amount_kes"] for r in led if r["type"]=="received" and r["counterparty"]=="Otieno Odhiambo") == 8000
assert abs(17.5/100*2480+360-794)<1e-9 and 48*410-48*325==4080 and abs(4080/19680*100-20.7317)<1e-3
assert abs(1250*L.RATES[("USD","KES")]-161500)<1e-9
import csv, io
f = list(csv.DictReader(io.StringIO(L.FILES_SINGLE["notes/expenses.csv"]))); assert abs(sum(float(r["amount"]) for r in f if r["category"]=="food")-2800.75)<1e-9
tot = {}
for r in csv.DictReader(io.StringIO(L.FILES_WORKFLOW["data/sales.csv"])): tot[r["region"]] = tot.get(r["region"],0)+int(r["amount"])
assert tot == {"Nairobi":3700,"Mombasa":2300,"Kisumu":1450}, tot
# free slot logic
def free(date, dur, lo="09:00", hi="17:00", w=None):
    w = w or L.World({}); ev = sorted(w.calendar.get(date, []), key=lambda e: e["start"]); t = L._mins(lo)
    for e in ev:
        if L._mins(e["start"]) - t >= dur: return t
        t = max(t, L._mins(e["end"]))
    return t if L._mins(hi) - t >= dur else None
assert free("2026-12-14", 60) == 14*60; assert free("2026-12-15", 30) == 10*60; assert free("2026-12-16", 30) == 10*60+15
N_BASE = len(res)
print("checker tests:", sum(1 for _, ok in res if ok), "/", len(res), "passed; data assertions ok")
# calculator and path safety
w = L.World(L.FILES_SINGLE)
print(w.call("calculator", {"expression": "17.5/100*2480+360"}), w.call("calculator", {"expression": "__import__('os')"}), w.call("read_file", {"path": "../x"}), w.call("read_file", {"path": "/etc/passwd"}))
# parser tests
ans = "Let me check.\n<tool_call>\n<function=mpesa_transactions>\n<parameter=start_date>\n2026-11-01\n</parameter>\n<parameter=end_date>\n2026-11-30\n</parameter>\n<parameter=type>\nsent\n</parameter>\n</function>\n</tool_call>"
print(L.parse_calls(ans))
bad = ans.replace("sent", "gift")
print(L.parse_calls(bad)[1][0]["errors"])
print(L.parse_calls("<tool_call>\n<function=calculator>\n<parameter=expression>\n1+2\n")[2:])
print(L.extract_json('x {"a": [1,2]} y'), L.extract_json("no json"))

# ---- new in the reviewed harness ----
chk("sent off by 3", S["mpesa_sent_total"], "Total 10,103. Brian", empty, False)
chk("margin 21", S["calc_margin"], "profit 4080, margin 21%", empty, False)
chk("airtime no kes", S["fx_airtime"], "That is 3.10 USD", empty, False)
chk("otieno 8003", S["ledger_whole_range"], "8003", empty, False)
w = L.World({})
V = (L.validate({"date": "2026-99-99"}, L.TOOL_BY_NAME["calendar_list"]["function"]["parameters"]),
      L.validate({"date": "2026-12-14", "start": "09:75", "end": "10:00", "title": "x"}, L.TOOL_BY_NAME["book_slot"]["function"]["parameters"]),
      L.validate({"date": "2026-12-14", "start": "09:15", "end": "10:00", "title": "x"}, L.TOOL_BY_NAME["book_slot"]["function"]["parameters"]))
dup = "<tool_call>\n<function=calculator>\n<parameter=expression>\n1+1\n</parameter>\n<parameter=expression>\n2+2\n</parameter>\n</function>\n</tool_call>"
assert L.parse_calls(dup)[1][0]["errors"] == ["argument 'expression' given twice"]
assert V[0] and V[1] and not V[2], V
mixed = "<tool_call>\n<function=mpesa_balance>\n</function>\n</tool_call>\n<tool_call>\n<function=calculator>\n<parameter=expression>\n1+1\n</parameter>\n"
mm = [(c["name"], bool(c["errors"])) for c in L.parse_calls(mixed)[1]]
assert mm == [("mpesa_balance", False), ("unparsed_block", True)], mm
body = "<tool_call>\n<function=calculator>\n<parameter=expression>\n1+1\n</parameter>\n<parameter=oops>\n</function>\n</tool_call>"
assert L.parse_calls(body)[1][0]["errors"], "unconsumed text in function body must be an error"
assert L.split_thinking("<think>x</think> partial", "length") == ("partial", "x", True)
assert not T.has_time("110:15", "10:15") and not T.has_time("10 am", "10:15") and T.has_time("10:15 AM", "10:15") and T.has_time("10 am", "10:00")
assert T.numbers("794e9 and 7.94") == [7.94] and T.numbers("KSh 4,080.") == [4080.0]
import sys, types, json
sys.modules["bench"] = types.SimpleNamespace(generate=None, timed_load=None)
import agent_run as R
class Tok:
    def apply_chat_template(self, msgs, tools=None, add_generation_prompt=True, tokenize=False):
        return json.dumps({"n": len(msgs), "tools": bool(tools)})
    def encode(self, s, add_special_tokens=False): return s
def call(name, **a):
    return "<think>\nok\n</think>\n<tool_call>\n<function=%s>\n%s</function>\n</tool_call>" % (name, "".join("<parameter=%s>\n%s\n</parameter>\n" % (k, v) for k, v in a.items()))
script = iter([
  "<think>plan</think>" + json.dumps({"steps": ["read", "convert", "write", "book"]}),
  call("read_file", path="invoices/inv_104.txt"), call("get_exchange_rate", from_currency="USD", to_currency="KES"),
  call("write_file", path="reports/inv_104_kes.txt", content="KES 161500"),
  call("book_slot", date="2026-12-18", start="09:00", end="09:30", title="Pay inv 104"),
  "<think>done</think>" + json.dumps({"answer": "KES 161500, due 2026-12-18"}),
  "<think>r</think>" + json.dumps({"verdict": "revise", "feedback": "check again"}),
  call("calculator", expression="1250*129.2"),
  "<think>done</think>" + json.dumps({"answer": "KES 161500, due 2026-12-18"}),
  "<think>r</think>" + json.dumps({"verdict": "approve", "feedback": "ok"}),
])
def gen(ids, mt): return {"text": next(script), "gen_tokens": 10, "total_s": 1.0, "finish_reason": "stop", "prompt_tokens": 5}
rec = R.run_workflow(gen, Tok(), [t for t in T.WORKFLOWS if t["id"] == "wf_invoice_kes"][0], 100)
assert rec["completed"] and rec["strict_success"] and rec["handoffs_total"] == 5 and rec["revision_rounds"] == 1 and rec["turns_total"] == 10, rec["handoffs"]
s2 = iter([call("book_slot", date="2026-12-14", start="14:00", end="15:00"), call("calendar_list", date="2026-12-14"),
           call("book_slot", date="2026-12-14", start="14:00", end="15:00", title="Design review"), "Booked 14:00."])
def gen2(ids, mt): return {"text": next(s2), "gen_tokens": 7, "total_s": 0.5, "finish_reason": "stop"}
e = R.run_single(gen2, Tok(), [t for t in T.SINGLE if t["id"] == "calendar_first_hour"][0], 100)
assert e["passed"] and e["invalid_calls"] == 1 and e["n_turns"] == 4
def gen3(ids, mt): return {"text": call("calculator", expression="1+1"), "gen_tokens": 7, "total_s": 0.5, "finish_reason": "stop"}
e = R.run_single(gen3, Tok(), T.SINGLE[0], 100); assert e["end"] == "loop" and not e["passed"] and e["n_turns"] == 3
def gen4(ids, mt): return {"text": "thinking forever", "gen_tokens": 100, "total_s": 0.5, "finish_reason": "length"}
e = R.run_single(gen4, Tok(), T.SINGLE[0], 100); assert e["end"] == "token_limit" and e["token_limit_hit"]
print("harness dry run (workflow, invalid call, loop, token limit): ok")

print("all selftest checks:", sum(1 for _, ok in res if ok), "/", len(res))
assert all(ok for _, ok in res)
