import re

def parse_mpesa_sms(sms: str) -> dict:
    transaction_code = sms.strip().split()[0]

    amount_match = re.search(r'(?:Ksh|ksh)([\d,]+\.?\d*)', sms)
    amount = float(amount_match.group(1).replace(',', ''))

    date_match = re.search(r'on (\d{1,2}/\d{2}/\d{2})', sms)
    date = date_match.group(1)

    balance_match = re.search(r'balance is Ksh([\d,]+\.?\d*)', sms)
    balance = float(balance_match.group(1).replace(',', ''))

    party_match = re.search(r'(?:sent to|from|paid to|Withdraw)\s*(?:\d+\s*-\s*)?(\S+(?: \S+)*?)(?:\s+\d{10}|\s+\d{3,4}|\.\s*on|New)', sms)
    party = party_match.group(1).rstrip('.')

    return {
        "transaction_code": transaction_code,
        "amount": amount,
        "party": party,
        "date": date,
        "balance": balance
    }
