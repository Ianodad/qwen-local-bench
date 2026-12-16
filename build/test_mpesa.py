"""Hidden tests for the M-Pesa SMS parser. All samples are made up: fake codes, fake names, fake numbers."""
import importlib.util
import os
import sys
import sys

import pytest

HERE = os.path.dirname(os.path.abspath(__file__))
spec = importlib.util.spec_from_file_location("parser_under_test", os.path.join(HERE, "code.py"))
mod = importlib.util.module_from_spec(spec)
sys.modules["parser_under_test"] = mod  # needed by dataclasses / postponed annotations
spec.loader.exec_module(mod)
parse = mod.parse_mpesa_sms

CASES = [
    # sent to a person
    ("QWE1RT23YU Confirmed. Ksh1,250.00 sent to JANE WANJIKU 0700000001 on 3/12/26 at 2:15 PM. New M-PESA balance is Ksh3,400.50. Transaction cost, Ksh23.00.",
     {"transaction_code": "QWE1RT23YU", "amount": 1250.00, "party": "JANE WANJIKU", "date": "3/12/26", "balance": 3400.50}),
    ("PLM9OK87IJ Confirmed. Ksh300.00 sent to PETER OMONDI 0700000003 on 9/11/26 at 7:45 AM. New M-PESA balance is Ksh12,050.00. Transaction cost, Ksh7.00.",
     {"transaction_code": "PLM9OK87IJ", "amount": 300.00, "party": "PETER OMONDI", "date": "9/11/26", "balance": 12050.00}),
    ("BNM4VC56XZ Confirmed. Ksh45.50 sent to MARY AKINYI 0700000004 on 1/1/26 at 12:00 PM. New M-PESA balance is Ksh0.00. Transaction cost, Ksh0.00.",
     {"transaction_code": "BNM4VC56XZ", "amount": 45.50, "party": "MARY AKINYI", "date": "1/1/26", "balance": 0.00}),
    # received from a person
    ("RTY4UI56OP Confirmed. You have received Ksh500.00 from JOHN OTIENO 0700000002 on 4/12/26 at 9:01 AM. New M-PESA balance is Ksh4,000.00.",
     {"transaction_code": "RTY4UI56OP", "amount": 500.00, "party": "JOHN OTIENO", "date": "4/12/26", "balance": 4000.00}),
    ("LKJ2HG34FD Confirmed. You have received Ksh15,000.00 from GRACE NJERI 0700000005 on 15/10/26 at 4:30 PM. New M-PESA balance is Ksh15,320.75.",
     {"transaction_code": "LKJ2HG34FD", "amount": 15000.00, "party": "GRACE NJERI", "date": "15/10/26", "balance": 15320.75}),
    ("QAZ1WS23ED Confirmed. You have received Ksh75.00 from SAMUEL KIPROP 0700000006 on 22/8/26 at 8:08 AM. New M-PESA balance is Ksh980.00.",
     {"transaction_code": "QAZ1WS23ED", "amount": 75.00, "party": "SAMUEL KIPROP", "date": "22/8/26", "balance": 980.00}),
    # paid to a paybill
    ("ASD7FG89HJ Confirmed. Ksh2,000.00 paid to KPLC PREPAID. on 5/12/26 at 6:40 PM. New M-PESA balance is Ksh1,100.25. Transaction cost, Ksh34.00.",
     {"transaction_code": "ASD7FG89HJ", "amount": 2000.00, "party": "KPLC PREPAID", "date": "5/12/26", "balance": 1100.25}),
    ("WER5TY67UI Confirmed. Ksh1,499.00 paid to ZUKU FIBRE. on 30/9/26 at 10:10 AM. New M-PESA balance is Ksh600.00. Transaction cost, Ksh23.00.",
     {"transaction_code": "WER5TY67UI", "amount": 1499.00, "party": "ZUKU FIBRE", "date": "30/9/26", "balance": 600.00}),
    # paid to a till / buy goods (business name followed by a till number)
    ("ZXC1VB23NM Confirmed. Ksh350.00 paid to NAIVAS SUPERMARKET 123456 on 6/12/26 at 1:05 PM. New M-PESA balance is Ksh750.00.",
     {"transaction_code": "ZXC1VB23NM", "amount": 350.00, "party": "NAIVAS SUPERMARKET", "date": "6/12/26", "balance": 750.00}),
    ("TGB6YH78UJ Confirmed. Ksh2,750.00 paid to MAMA MBOGA SHOP 654321 on 12/7/26 at 5:55 PM. New M-PESA balance is Ksh3,010.00.",
     {"transaction_code": "TGB6YH78UJ", "amount": 2750.00, "party": "MAMA MBOGA SHOP", "date": "12/7/26", "balance": 3010.00}),
    # withdraw from an agent
    ("POI9UY87TR Confirmed.on 7/12/26 at 11:20 AM Withdraw Ksh1,000.00 from 100200 - WESTLANDS AGENT New M-PESA balance is Ksh800.00. Transaction cost, Ksh29.00.",
     {"transaction_code": "POI9UY87TR", "amount": 1000.00, "party": "WESTLANDS AGENT", "date": "7/12/26", "balance": 800.00}),
    ("MNB7VC65XZ Confirmed.on 18/6/26 at 3:33 PM Withdraw Ksh4,500.00 from 300400 - KISUMU LAKESIDE AGENT New M-PESA balance is Ksh250.00. Transaction cost, Ksh69.00.",
     {"transaction_code": "MNB7VC65XZ", "amount": 4500.00, "party": "KISUMU LAKESIDE AGENT", "date": "18/6/26", "balance": 250.00}),
    # lowercase "ksh", no space after Confirmed, large numbers
    ("HJK3LM45NB Confirmed. ksh120,000.00 sent to ALICE WANJIKU 0700000007 on 2/2/26 at 6:06 PM. New M-PESA balance is ksh5,000.00. Transaction cost, ksh108.00.",
     {"transaction_code": "HJK3LM45NB", "amount": 120000.00, "party": "ALICE WANJIKU", "date": "2/2/26", "balance": 5000.00}),
    # three-part name
    ("QSC4WD56EF Confirmed. You have received Ksh2,300.00 from BRIAN KIPTOO ROTICH 0700000008 on 11/11/26 at 11:11 AM. New M-PESA balance is Ksh2,450.00.",
     {"transaction_code": "QSC4WD56EF", "amount": 2300.00, "party": "BRIAN KIPTOO ROTICH", "date": "11/11/26", "balance": 2450.00}),
    # paybill with account-style business name
    ("EDC5RF67TG Confirmed. Ksh899.00 paid to SAFARICOM HOME FIBRE. on 25/5/26 at 9:45 PM. New M-PESA balance is Ksh101.00. Transaction cost, Ksh15.00.",
     {"transaction_code": "EDC5RF67TG", "amount": 899.00, "party": "SAFARICOM HOME FIBRE", "date": "25/5/26", "balance": 101.00}),
]


@pytest.mark.parametrize("sms,expected", CASES, ids=["case%02d" % (i + 1) for i in range(len(CASES))])
def test_parse(sms, expected):
    got = parse(sms)
    assert isinstance(got, dict), "must return a dict"
    assert set(got) == set(expected), "keys %r" % sorted(got)
    assert str(got["transaction_code"]).strip() == expected["transaction_code"]
    assert isinstance(got["amount"], float), "amount must be a float, got %r" % type(got["amount"]).__name__
    assert abs(got["amount"] - expected["amount"]) < 0.005, "amount %r" % got["amount"]
    assert " ".join(str(got["party"]).split()) == expected["party"], "party %r" % got["party"]
    assert str(got["date"]).strip() == expected["date"], "date %r" % got["date"]
    assert isinstance(got["balance"], float), "balance must be a float, got %r" % type(got["balance"]).__name__
    assert abs(got["balance"] - expected["balance"]) < 0.005, "balance %r" % got["balance"]
