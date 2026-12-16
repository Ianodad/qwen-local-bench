import re

def parse_mpesa_sms(sms: str) -> dict:
    pattern = r'^([A-Z0-9]+)\s+(\d{1,2}/\d{2}/\d{2})\s+\d{2}:\d{2}\s+KES\s+([\d,]+(?:\.\d+)?)\s+(sent to|received from|paid to|Withdrawn from)\s+(.+?)\.\s+Your new M-Pesa balance is KES\s+([\d,]+(?:\.\d+)?)(?:\.\s+Thank you\.)?$'
    match = re.match(pattern, sms.strip(), re.IGNORECASE)
    if not match:
        raise ValueError("Invalid M-Pesa SMS format")

    code = match.group(1)
    date = match.group(2)
    amount_str = match.group(3)
    raw_party = match.group(5)
    balance_str = match.group(6)

    amount = float(amount_str.replace(',', ''))
    balance = float(balance_str.replace(',', ''))

    party = raw_party.strip().rstrip('.')
    party = re.sub(r'\b07\d{8}\b|\b\+2547\d{8}\b|\b2547\d{8}\b', '', party)
    party = re.sub(r'\b\d{3,6}\b', '', party)
    party = re.sub(r'\(\d{3,6}\)', '', party)
    party = re.sub(r'\(([^)]+)\)', r'\1', party)
    party = re.sub(r'\s+', ' ', party).strip()

    return {
        "transaction_code": code,
        "amount": amount,
        "party": party,
        "date": date,
        "balance": balance
    }
