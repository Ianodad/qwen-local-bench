"""Self-test for the answer keys and checkers: reference answers must pass, wrong ones must fail."""
from collections import Counter
from items import ITEMS, check_item, FENCE

REF_CODE = {
 "is_palindrome": "def is_palindrome(s):\n    t=[c.lower() for c in s if c.isalnum()]\n    return t==t[::-1]\n",
 "fizzbuzz": "def fizzbuzz(n):\n    return ['FizzBuzz' if i%15==0 else 'Fizz' if i%3==0 else 'Buzz' if i%5==0 else str(i) for i in range(1,n+1)]\n",
 "second_largest": "def second_largest(nums):\n    u=sorted(set(nums))\n    return u[-2] if len(u)>1 else None\n",
 "rle": "def rle(s):\n    out=[];i=0\n    while i<len(s):\n        j=i\n        while j<len(s) and s[j]==s[i]: j+=1\n        out.append(s[i]+str(j-i)); i=j\n    return ''.join(out)\n",
 "merge_intervals": "def merge_intervals(iv):\n    r=[]\n    for a,b in sorted(iv):\n        if r and a<=r[-1][1]: r[-1][1]=max(r[-1][1],b)\n        else: r.append([a,b])\n    return r\n",
 "word_count": "import re\ndef word_count(t):\n    d={}\n    for w in re.findall('[A-Za-z]+',t): d[w.lower()]=d.get(w.lower(),0)+1\n    return d\n",
 "roman_to_int": "def roman_to_int(s):\n    v={'I':1,'V':5,'X':10,'L':50,'C':100,'D':500,'M':1000};t=0\n    for i,c in enumerate(s):\n        t+= -v[c] if i+1<len(s) and v[s[i+1]]>v[c] else v[c]\n    return t\n",
 "valid_brackets": "def valid_brackets(s):\n    st=[];m={')':'(',']':'[','}':'{'}\n    for c in s:\n        if c in m:\n            if not st or st.pop()!=m[c]: return False\n        else: st.append(c)\n    return not st\n",
}
REF = {
 "inst01": "- Keeps you hydrated\n- Helps digestion\n- Supports clear skin",
 "inst02": "nairobi is a busy city with a national park inside it.",
 "inst03": '{"city": "Nairobi", "country": "Kenya"}',
 "inst04": "The ocean is vast, deep, blue, mysterious, powerful, calm, cold and alive.",
 "inst05": "[[THE SUN WILL POWER KENYA'S FUTURE]]",
 "inst06": "Apple, Banana, Mango, Orange",
 "inst07": "Kericho is famous for its tea estates. The cool highland climate suits tea bushes. That is all.",
 "inst08": "Sixty-three",
 "summ01": "A new pipeline will supply Kasarani and Ruaraka with water from March, serving about 400,000 residents, but rationing continues in western suburbs until 2028.",
 "summ02": "Kisumu Day School students won the national science congress with a cheap solar fish dryer that cuts drying time to eight hours. They will compete in Kigali next year.",
 "summ03": "A Machakos clinic's text reminders raised child vaccination completion from 62 to 85 percent in a year; the county will expand it to all 40 centres.",
 "summ04": "Safari Airways' 2025 profit fell 18 percent on fuel costs despite 2.1 million passengers. It will add two aircraft and open a Lagos route.",
 "know01": "Nairobi", "know02": "1963", "know03": "Jomo Kenyatta", "know04": "Mount Kenya", "know05": "47",
 "know06": "Wangari Maathai", "know07": "Mombasa", "know08": "20 October", "know09": "Au", "know10": "8",
 "know11": "Chinua Achebe", "know12": "The Pacific Ocean",
}
BAD = {"inst01": "Here you go:\n- a\n- b\n- c", "inst02": "Nairobi is big.", "inst03": FENCE + "json\n{\"city\":\"Nairobi\",\"country\":\"Kenya\"}\n" + FENCE,
       "inst04": "The ocean is big.", "inst05": "[[Solar Power]]", "inst06": "Mango, Apple, Banana, Orange",
       "inst07": "Kericho grows tea.", "inst08": "63", "know08": "12 December", "know09": "Ag", "know10": "9", "know05": "147",
       "summ01": "Water pipeline to Kasarani in March for 400,000 people.", "summ02": "Students won with a solar dryer for fish, going to Kigali.",
       "summ03": "Vaccination rose from 62 percent thanks to text reminders.", "summ04": "Profit fell 18 percent on fuel with 2.1 million passengers."}

fails = 0
# independently computed math keys (not read from items.py)
INDEP = {"math01": 500 - 12 * 35, "math02": 14 * 9 * 5, "math03": (240 - 240 * 3 // 8) * 2 // 3,
         "math04": 80 * 2.5 + 60 * 1.5, "math05": round(20000 * 1.15 * 0.9), "math06": (74 - 2 * 30) // 2,
         "math07": -(-2000 // 150), "math08": (54 // 6) * (54 // 3), "math09": round(2370 * 1.1 / 3),
         "math10": round(1 / (1 / 6 + 1 / 4), 6)}
for it in ITEMS:
    if it["cat"] == "math" and abs(INDEP[it["id"]] - it["answer"]) > 1e-9:
        fails += 1
        print(it["id"], "PROBLEM key", it["answer"], "independent", INDEP[it["id"]])
# regression cases from the reviewer: (item id, answer, should_pass)
BYID = {i["id"]: i for i in ITEMS}
REG = [("math01", "Answer: 80/2", False), ("math01", "**Answer**: KSh 80 (12 pens)", True), ("math10", "Answer: 2.4e1", False),
       ("math10", "Answer: 2.4 hours", True), ("math05", "Answer: $\\boxed{20,700}$", True),
       ("know03", "Uhuru Kenyatta", False), ("know09", "au", False), ("know09", "**Au**", True), ("know08", "20 Octember", False),
       ("know08", "October 20th", True), ("inst08", "**Sixty-three**", True), ("inst08", "Sixty-three!", True),
       ("inst06", "Apple, Longan, Mango, Pear", True), ("inst05", "[[HARNESSING PHOTOVOLTAIC ENERGY]]", True), ("math01", "answer: 80 (12 pens)", True), ("know08", "20-October", True), ("summ03", "Text reminders lifted child vaccination completion from sixty-two to eighty-five percent.", True), ("code05", FENCE + "python\ndef norm(x):\n    return x\ndef merge_intervals(iv):\n    r=[]\n    for a,b in sorted(iv):\n        if r and a<=r[-1][1]: r[-1][1]=max(r[-1][1],b)\n        else: r.append([a,b])\n    return norm(r)\n" + FENCE, True), ("inst02", "nairobi is big. it is busy.", False),
       ("inst07", "Kericho is nice. That is all.", False),
       ("code01", FENCE + "python\nimport sys\nprint('ALL_PASS')\nsys.exit(0)\ndef is_palindrome(s):\n    return True\n" + FENCE, False),
       ("code05", FENCE + "python\ndef merge_intervals(iv):\n    r=[]\n    for a,b in sorted(iv):\n        if r and a<=r[-1][1]: r[-1][1]=max(r[-1][1],b)\n        else: r.append([a,b])\n    return [tuple(x) for x in r]\n" + FENCE, False)]
for iid, ans, want in REG:
    got, d = check_item(BYID[iid], ans)
    if got != want:
        fails += 1
        print("REGRESSION PROBLEM", iid, repr(ans[:40]), "got", got, d)
for it in ITEMS:
    if it["cat"] == "math":
        good = "Working...\nAnswer: %s" % (("{:,}".format(it["answer"])) if isinstance(it["answer"], int) else it["answer"])
        bad = "Answer: %s" % (it["answer"] + 1)
    elif it["cat"] == "code":
        good = FENCE + "python\n" + REF_CODE[it["func"]] + FENCE
        bad = FENCE + "python\ndef %s(*a):\n    return None\n" % it["func"] + FENCE
    else:
        good = REF[it["id"]]
        bad = BAD.get(it["id"], "I am not sure.")
    g_ok, g_d = check_item(it, good)
    b_ok, b_d = check_item(it, bad)
    status = "ok" if (g_ok and not b_ok) else "PROBLEM"
    if status != "ok":
        fails += 1
    print(it["id"], status, "| good:", g_d, "| bad:", b_d)
print("items:", len(ITEMS), dict(Counter(i["cat"] for i in ITEMS)))
print("SELFTEST", "PASS" if fails == 0 else "FAIL (%d)" % fails)
raise SystemExit(1 if fails else 0)
