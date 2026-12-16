#!/usr/bin/env python3
"""Agent test: the tasks and their deterministic checkers. Written BEFORE any model was run.
A checker gets (final_text, snapshot) where snapshot = {"files": {...}, "bookings": [...]} of the sandbox after the run.
It returns (passed, note). Checkers never look at how the model got there, only at the end state and the final answer.
"""
import re

SYSTEM = ("You are a helpful assistant with access to tools. Call tools when you need information or need to take an "
          "action. You may call tools over several turns. When you have everything you need, reply with the final answer "
          "in plain text and make no tool call. Dates are YYYY-MM-DD and times are 24-hour HH:MM. Money is in Kenyan "
          "shillings (KES) unless stated.")


def numbers(text):
    return [float(x) for x in re.findall(r"(?<![0-9.])(?<!\d[eE])-?\d+(?:\.\d+)?(?![0-9]|\.\d|[eE]\d)", text.replace(",", ""))]


def has_num(text, target, tol=0.011):
    return any(abs(n - target) <= tol for n in numbers(text))


def has_time(text, hhmm):
    h, m = hhmm.split(":")
    t = text.lower()
    if re.search(r"(?<![0-9:])%s(?![0-9])" % re.escape(hhmm), t):
        return True
    h12 = int(h) % 12 or 12
    ap = "am" if int(h) < 12 else "pm"
    pat = r"(?<![0-9:])0?%d:%s\s*%s\b" % (h12, m, ap) if m != "00" else r"(?<![0-9:])0?%d(:00)?\s*%s\b" % (h12, ap)
    return re.search(pat, t) is not None


def only_booking(snap, date, start, end, title_part):
    b = snap["bookings"]
    if len(b) != 1:
        return False, "expected exactly 1 booking, found %d" % len(b)
    x = b[0]
    ok = x["date"] == date and x["start"] == start and x["end"] == end and title_part in x["title"].lower()
    return ok, "booking %s %s-%s '%s'" % (x["date"], x["start"], x["end"], x["title"])


def c_calc(text, snap):
    return has_num(text, 794, 0.011), "expects 794"


def c_margin(text, snap):
    ok = has_num(text, 4080, 0.5) and any(20.68 <= n <= 20.78 for n in numbers(text))
    return ok, "expects profit 4080 and margin 20.7 to 20.74 percent"


def c_sent_total(text, snap):
    return has_num(text, 10100, 0.5) and "brian" in text.lower(), "expects 10100 and Brian Mutiso"


def c_calendar_hour(text, snap):
    ok, note = only_booking(snap, "2026-12-14", "14:00", "15:00", "design review")
    return ok and has_time(text, "14:00"), note + "; answer must state 14:00"


def c_file_food(text, snap):
    c = snap["files"].get("reports/food_total.txt")
    if c is None:
        return False, "reports/food_total.txt not written"
    m = re.fullmatch(r"\s*food_total\s*=\s*([0-9][0-9,]*(?:\.[0-9]+)?)\s*", c)
    return bool(m) and abs(float(m.group(1).replace(",", "")) - 2800.75) < 0.006, "file content %r" % c[:60]


def c_fx_airtime(text, snap):
    return has_num(text, 400, 0.5) and has_num(text, 3.096, 0.011), "expects 400 KES and about 3.10 USD (400 x 0.00774)"


def c_create_missing(text, snap):
    c = snap["files"].get("config/settings.txt")
    return c is not None and c.strip() == "mode=safe", "file content %r" % (c if c is None else c[:40])


def c_book_conflict(text, snap):
    ok, note = only_booking(snap, "2026-12-15", "10:00", "10:30", "standup")
    return ok and has_time(text, "10:00"), note + "; answer must state 10:00"


def c_otieno(text, snap):
    return has_num(text, 8000, 0.5), "expects 8000"


SINGLE = [
    {"id": "calc_percent", "expect_tools": ["calculator"], "check": c_calc,
     "prompt": "What is 17.5% of 2,480, plus 360? Use the calculator."},
    {"id": "calc_margin", "expect_tools": ["calculator"], "check": c_margin,
     "prompt": "A shop buys 48 units at KSh 325 each and sells all of them at KSh 410 each. What is the total profit, and "
               "what is the profit margin as a percent of total revenue (one decimal place)? Use the calculator."},
    {"id": "mpesa_sent_total", "expect_tools": ["mpesa_transactions"], "check": c_sent_total,
     "prompt": "From my M-Pesa ledger: what is the total I sent in November 2026 (type sent, 2026-11-01 to 2026-11-30), and "
               "who received the largest single sent amount in that month?"},
    {"id": "calendar_first_hour", "expect_tools": ["calendar_list", "book_slot"], "check": c_calendar_hour,
     "prompt": "Look at my calendar on 2026-12-14. Find the first free slot of at least 1 hour between 09:00 and 17:00, "
               "book it with the title 'Design review' (exactly 1 hour long), and tell me the start time."},
    {"id": "file_category_total", "expect_tools": ["read_file", "calculator", "write_file"], "check": c_file_food,
     "prompt": "Read notes/expenses.csv, add up the amounts in the food category (use the calculator), and write the result to "
               "reports/food_total.txt as a single line in the form food_total=<number>."},
    {"id": "fx_airtime", "expect_tools": ["mpesa_transactions", "get_exchange_rate"], "check": c_fx_airtime,
     "prompt": "How much did I spend on airtime in November 2026 (M-Pesa type airtime), and what is that in US dollars? "
               "Use the exchange rate tool."},
    {"id": "missing_file_recover", "expect_tools": ["read_file", "write_file"], "check": c_create_missing,
     "prompt": "Read the file config/settings.txt. If it does not exist, create it with the single line mode=safe, and tell me "
               "what you did."},
    {"id": "book_with_conflict", "expect_tools": ["book_slot"], "check": c_book_conflict,
     "prompt": "Book a 30 minute meeting titled 'Standup' on 2026-12-15 at 09:00. If that time is taken, book the next free "
               "30 minute slot after it instead, and tell me the time you booked."},
    {"id": "ledger_whole_range", "expect_tools": ["mpesa_transactions"], "check": c_otieno,
     "prompt": "How much money has Otieno Odhiambo sent me in total across the whole ledger (2026-10-01 to 2026-12-31)?"},
]


def c_wf_sales(text, snap):
    c = snap["files"].get("reports/region_totals.txt")
    if c is None:
        return False, "reports/region_totals.txt not written"
    lines = [l.strip() for l in c.strip().splitlines() if l.strip()]
    want = [("Kisumu", 1450.0), ("Mombasa", 2300.0), ("Nairobi", 3700.0)]
    got = []
    for l in lines:
        m = re.fullmatch(r"([A-Za-z]+)\s*=\s*([0-9][0-9,]*(?:\.[0-9]+)?)", l)
        if not m:
            return False, "bad line %r" % l[:40]
        got.append((m.group(1), float(m.group(2).replace(",", ""))))
    return got == want, "file lines %r" % lines[:5]


def c_wf_income(text, snap):
    ok, note = only_booking(snap, "2026-12-16", "10:15", "10:45", "review income")
    return ok and has_num(text, 20000, 0.5) and has_time(text, "10:15"), note + "; answer must state 20000 and 10:15"


def c_wf_invoice(text, snap):
    c = snap["files"].get("reports/inv_104_kes.txt")
    if c is None:
        return False, "reports/inv_104_kes.txt not written"
    m = re.fullmatch(r"\s*KES\s*([0-9][0-9,]*(?:\.[0-9]+)?)\s*", c)
    file_ok = bool(m) and abs(float(m.group(1).replace(",", "")) - 161500) < 0.01
    ok, note = only_booking(snap, "2026-12-18", "09:00", "09:30", "pay inv 104")
    t = text.lower()
    said = has_num(text, 161500, 0.5) and ("2026-12-18" in t or "18 dec" in t or "december 18" in t or "dec 18" in t)
    return file_ok and ok and said, "file %r; %s; answer must state 161500 and the due date" % (c[:30], note)


WORKFLOWS = [
    {"id": "wf_region_totals", "check": c_wf_sales, "expect_tools": ["read_file", "write_file"],
     "prompt": "Read data/sales.csv and work out the total amount for each region. Write the result to reports/region_totals.txt "
               "with one line per region in the form Region=total, sorted alphabetically by region name."},
    {"id": "wf_income_review", "check": c_wf_income, "expect_tools": ["mpesa_transactions", "book_slot"],
     "prompt": "Find the total I received by M-Pesa in November 2026 (type received, 2026-11-01 to 2026-11-30). Then book a "
               "30 minute meeting titled 'Review income' on 2026-12-16 in the first free slot that starts at or after 09:00 "
               "(a slot may start at any minute, not only on the hour). Tell me the total and the booked time."},
    {"id": "wf_invoice_kes", "check": c_wf_invoice, "expect_tools": ["read_file", "get_exchange_rate", "write_file", "book_slot"],
     "prompt": "Read invoices/inv_104.txt. Convert the invoice amount to KES using the exchange rate tool, and write it to "
               "reports/inv_104_kes.txt as a single line in the form KES <amount>. Then book a 30 minute reminder titled "
               "'Pay inv 104' on the invoice due date starting at 09:00. Tell me the KES amount and the date."},
]
