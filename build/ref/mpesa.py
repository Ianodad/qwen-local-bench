import re


def parse_mpesa_sms(sms):
    code = sms.split()[0]
    end = r"(?:\s+\d{6,})?(?:\.(?!\d)|\s+on\s|\s+New M-PESA)"
    m = (re.search(r"(?:sent to|received\b.*?\bfrom|paid to)\s+(.+?)" + end, sms, re.I)
         or re.search(r"Withdraw\b.*?\bfrom\s+\d+\s*-\s*(.+?)" + end, sms, re.I))
    party = m.group(1).strip().rstrip(".").strip()
    amt = re.search(r"(?:sent to|received|paid to|Withdraw)\D*?Ksh\s*([\d,]+\.\d{2})|Ksh\s*([\d,]+\.\d{2})\s+(?:sent|paid)", sms, re.I)
    if amt is None:
        amt = re.search(r"Ksh\s*([\d,]+\.\d{2})", sms, re.I)
    amount = next(g for g in amt.groups() if g) if amt.lastindex and amt.lastindex > 1 else amt.group(1)
    bal = re.search(r"balance is\s+Ksh\s*([\d,]+\.\d{2})", sms, re.I).group(1)
    date = re.search(r"on (\d{1,2}/\d{1,2}/\d{2,4})", sms).group(1)
    return {"transaction_code": code, "amount": float(amount.replace(",", "")), "party": party,
            "date": date, "balance": float(bal.replace(",", ""))}
