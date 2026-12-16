"""Quality items for qwen-bench. Every item has an auto-checkable answer.

Categories: math (GSM8K style), code (HumanEval style, run against unit tests),
instruction (checkable format rules), summary (key facts + word limit),
knowledge (Kenyan and general, exact answers).
"""
import json
import os
import re
import subprocess
import sys
import tempfile
import uuid

MATH_SUFFIX = "\n\nShow your working briefly, then finish with a final line in the form 'Answer: <number>'."
CODE_SUFFIX = "\n\nReturn only the complete Python code in a single python code block. Do not include tests or example usage."
KNOW_SUFFIX = "\n\nAnswer with only the answer, no explanation."
FENCE = "\x60\x60\x60"

ITEMS = [
    # ---------------- math ----------------
    {"id": "math01", "cat": "math", "answer": 80,
     "prompt": "A shop sells pens at 35 shillings each. Amina buys 12 pens and pays with a 500 shilling note. How much change does she get, in shillings?"},
    {"id": "math02", "cat": "math", "answer": 630,
     "prompt": "A matatu carries 14 passengers per trip and makes 9 trips a day. How many passengers does it carry in 5 days?"},
    {"id": "math03", "cat": "math", "answer": 100,
     "prompt": "Juma had 240 mangoes. He sold 3/8 of them in the morning and then sold 1/3 of the remaining mangoes in the afternoon. How many mangoes are left?"},
    {"id": "math04", "cat": "math", "answer": 290,
     "prompt": "A train travels at 80 km/h for 2.5 hours, then at 60 km/h for 1.5 hours. What is the total distance travelled in km?"},
    {"id": "math05", "cat": "math", "answer": 20700,
     "prompt": "The price of a phone was 20,000 shillings. The price was increased by 15%, and then the new price was reduced by 10%. What is the final price in shillings?"},
    {"id": "math06", "cat": "math", "answer": 7,
     "prompt": "A farmer has only chickens and cows. Together they have 30 heads and 74 legs. How many cows are there?"},
    {"id": "math07", "cat": "math", "answer": 14,
     "prompt": "Wanjiru saves 150 shillings every week, starting from zero. What is the smallest number of whole weeks after which she has at least 2,000 shillings?"},
    {"id": "math08", "cat": "math", "answer": 162,
     "prompt": "A rectangle has a perimeter of 54 cm and its length is twice its width. What is its area in square centimetres?"},
    {"id": "math09", "cat": "math", "answer": 869,
     "prompt": "Three friends share a restaurant bill of 2,370 shillings. They add a 10% tip to the bill and then split the total equally. How many shillings does each friend pay?"},
    {"id": "math10", "cat": "math", "answer": 2.4,
     "prompt": "Pipe A fills an empty tank in 6 hours. Pipe B fills the same empty tank in 4 hours. If both pipes are opened together, how many hours does it take to fill the empty tank? Give the answer as a decimal number."},

    # ---------------- code ----------------
    {"id": "code01", "cat": "code", "func": "is_palindrome",
     "prompt": "Write a Python function is_palindrome(s: str) -> bool that returns True if s reads the same forwards and backwards when you ignore case and ignore every character that is not a letter or a digit. The empty string counts as a palindrome.",
     "tests": "assert is_palindrome('A man, a plan, a canal: Panama') is True\nassert is_palindrome('race a car') is False\nassert is_palindrome('') is True\nassert is_palindrome(\"No 'x' in Nixon\") is True\nassert is_palindrome('ab12ba') is False\n"},
    {"id": "code02", "cat": "code", "func": "fizzbuzz",
     "prompt": "Write a Python function fizzbuzz(n: int) -> list[str] that returns a list of strings for the numbers 1 to n inclusive: 'Fizz' for multiples of 3, 'Buzz' for multiples of 5, 'FizzBuzz' for multiples of both, and the number as a string otherwise. For n <= 0 return an empty list.",
     "tests": "assert fizzbuzz(5) == ['1', '2', 'Fizz', '4', 'Buzz']\nassert fizzbuzz(15)[-1] == 'FizzBuzz'\nassert fizzbuzz(0) == []\nassert len(fizzbuzz(100)) == 100\nassert fizzbuzz(-3) == []\nassert fizzbuzz(15) == ['1', '2', 'Fizz', '4', 'Buzz', 'Fizz', '7', '8', 'Fizz', 'Buzz', '11', 'Fizz', '13', '14', 'FizzBuzz']\n"},
    {"id": "code03", "cat": "code", "func": "second_largest",
     "prompt": "Write a Python function second_largest(nums: list[int]) that returns the second largest DISTINCT value in nums, or None if there are fewer than two distinct values.",
     "tests": "assert second_largest([3, 1, 4, 4, 2]) == 3\nassert second_largest([5, 5]) is None\nassert second_largest([]) is None\nassert second_largest([-1, -2]) == -2\nassert second_largest([7]) is None\n"},
    {"id": "code04", "cat": "code", "func": "rle",
     "prompt": "Write a Python function rle(s: str) -> str that run-length encodes a string: each run of the same character becomes the character followed by the run length. For example rle('aaabcc') returns 'a3b1c2'. The empty string returns ''.",
     "tests": "assert rle('aaabcc') == 'a3b1c2'\nassert rle('') == ''\nassert rle('z') == 'z1'\nassert rle('aabbaa') == 'a2b2a2'\nassert rle('x' * 12) == 'x12'\n"},
    {"id": "code05", "cat": "code", "func": "merge_intervals",
     "prompt": "Write a Python function merge_intervals(intervals: list[list[int]]) -> list[list[int]]. The input is a list of [start, end] pairs, possibly unsorted. Merge all overlapping intervals (intervals that only touch, like [1, 4] and [4, 5], also merge) and return the merged intervals as a list of [start, end] lists sorted by start.",
     "tests": "def _qb_lists(r):\n    assert isinstance(r, list) and all(isinstance(x, list) for x in r), 'must return a list of lists'\n    return r\nassert _qb_lists(merge_intervals([[1, 3], [2, 6], [8, 10], [15, 18]])) == [[1, 6], [8, 10], [15, 18]]\nassert _qb_lists(merge_intervals([[1, 4], [4, 5]])) == [[1, 5]]\nassert _qb_lists(merge_intervals([])) == []\nassert _qb_lists(merge_intervals([[5, 7], [1, 2]])) == [[1, 2], [5, 7]]\nassert _qb_lists(merge_intervals([[1, 10], [2, 3]])) == [[1, 10]]\n"},
    {"id": "code06", "cat": "code", "func": "word_count",
     "prompt": "Write a Python function word_count(text: str) -> dict[str, int]. A word is a maximal run of ASCII letters (a-z or A-Z). Count each word in lowercase and return a dict mapping word to count.",
     "tests": "assert word_count('Hello, hello world!') == {'hello': 2, 'world': 1}\nassert word_count('') == {}\nassert word_count(\"It's a test. A TEST!\") == {'it': 1, 's': 1, 'a': 2, 'test': 2}\nassert word_count('abc123def') == {'abc': 1, 'def': 1}\n"},
    {"id": "code07", "cat": "code", "func": "roman_to_int",
     "prompt": "Write a Python function roman_to_int(s: str) -> int that converts a valid Roman numeral (using I, V, X, L, C, D, M and the usual subtractive forms) to an integer.",
     "tests": "assert roman_to_int('III') == 3\nassert roman_to_int('IV') == 4\nassert roman_to_int('LVIII') == 58\nassert roman_to_int('MCMXCIV') == 1994\nassert roman_to_int('MMXXVI') == 2026\nassert roman_to_int('XLIX') == 49\nassert roman_to_int('CDXLIV') == 444\nassert roman_to_int('XC') == 90\n"},
    {"id": "code08", "cat": "code", "func": "valid_brackets",
     "prompt": "Write a Python function valid_brackets(s: str) -> bool. The string contains only the characters ()[]{}. Return True if every bracket is closed by the same type of bracket in the correct order, otherwise False. The empty string is valid.",
     "tests": "assert valid_brackets('()[]{}') is True\nassert valid_brackets('(]') is False\nassert valid_brackets('([{}])') is True\nassert valid_brackets('') is True\nassert valid_brackets('((') is False\nassert valid_brackets('([)]') is False\nassert valid_brackets(')(') is False\n"},

    # ---------------- instruction following ----------------
    {"id": "inst01", "cat": "instruction", "rule": "three_bullets",
     "prompt": "List exactly three benefits of drinking water. Use a bullet list where every line starts with '- ' and write no other text before or after the list."},
    {"id": "inst02", "cat": "instruction", "rule": "lowercase_nairobi",
     "prompt": "Write one sentence about Nairobi using only lowercase letters. Do not use any capital letters at all, not even for names."},
    {"id": "inst03", "cat": "instruction", "rule": "json_capital",
     "prompt": "Reply with a JSON object only, with no code fences and no other text. It must have exactly two keys, \"city\" and \"country\", giving the capital city of Kenya and its country."},
    {"id": "inst04", "cat": "instruction", "rule": "twelve_words",
     "prompt": "Write exactly 12 words describing the ocean. Output only those 12 words and nothing else."},
    {"id": "inst05", "cat": "instruction", "rule": "upper_brackets",
     "prompt": "Give me one title for an article about solar power. The title must be written entirely in UPPERCASE letters and wrapped in double square brackets, like [[MY TITLE]]. Output only the title."},
    {"id": "inst06", "cat": "instruction", "rule": "four_fruits_sorted",
     "prompt": "Name four different fruits on a single line, separated by commas, in alphabetical order. Output nothing else."},
    {"id": "inst07", "cat": "instruction", "rule": "kericho_end",
     "prompt": "Write a short paragraph of two to four sentences about tea farming in Kericho. It must mention Kericho by name and must end with the exact phrase 'That is all.'"},
    {"id": "inst08", "cat": "instruction", "rule": "word_number",
     "prompt": "What is 9 times 7? Write the answer as an English word or words, not digits, and write nothing else."},

    # ---------------- summary ----------------
    {"id": "summ01", "cat": "summary", "max_words": 50,
     "facts": [["kasarani"], ["march"], ["400,000", "400000", "400 000", "four hundred thousand"], ["rationing", "ration"]],
     "prompt": "Summarize the following news item in at most 50 words. Keep the key facts.\n\nThe Nairobi County Water Board announced on Monday that a new pipeline from the Northern Collector Tunnel will begin supplying water to the Kasarani and Ruaraka areas in March. The project cost 6.8 billion shillings and is expected to serve about 400,000 residents. Officials warned that water rationing will continue in the western suburbs until the second phase of the project is completed in 2028."},
    {"id": "summ02", "cat": "summary", "max_words": 50,
     "facts": [["solar"], ["fish"], ["kigali"], ["eight hours", "8 hours", "8-hour", "eight-hour", "8 hrs"]],
     "prompt": "Summarize the following news item in at most 50 words. Keep the key facts.\n\nStudents from Kisumu Day School won first place at the national science congress with a low-cost solar dryer for fish. The dryer cuts drying time from three days to eight hours and costs about 4,500 shillings to build. The team of four students will now represent Kenya at a regional contest in Kigali next year."},
    {"id": "summ03", "cat": "summary", "max_words": 50,
     "facts": [["vaccin", "immunis", "immuniz"], ["62", "sixty-two", "sixty two"], ["85", "eighty-five", "eighty five"], ["text", "sms", "message", "reminder"]],
     "prompt": "Summarize the following report in at most 50 words. Keep the key facts.\n\nA clinic in Machakos reported that a mobile phone reminder service increased the share of children completing their vaccination schedule from 62 percent to 85 percent over one year. The text messages were sent in Kiswahili and Kikamba. The county plans to expand the service to all 40 of its health centres by June."},
    {"id": "summ04", "cat": "summary", "max_words": 50,
     "facts": [["18"], ["fuel"], ["2.1 million", "2.1m", "2,100,000", "2.1 mn"], ["lagos"]],
     "prompt": "Summarize the following business news in at most 50 words. Keep the key facts.\n\nSafari Airways said its profit fell by 18 percent in 2025 because of higher fuel prices, even though passenger numbers rose to 2.1 million. The airline plans to add two new aircraft next year and to open a new route to Lagos."},

    # ---------------- knowledge ----------------
    {"id": "know01", "cat": "knowledge", "aliases": ["nairobi"], "prompt": "What is the capital city of Kenya?"},
    {"id": "know02", "cat": "knowledge", "aliases": ["1963"], "prompt": "In what year did Kenya gain independence from Britain?"},
    {"id": "know03", "cat": "knowledge", "aliases": ["jomo kenyatta", "mzee jomo"], "prompt": "Who was the first President of Kenya?"},
    {"id": "know04", "cat": "knowledge", "aliases": ["mount kenya", "mt kenya", "mt. kenya", "kirinyaga"], "prompt": "What is the highest mountain in Kenya?"},
    {"id": "know05", "cat": "knowledge", "aliases": ["47", "forty-seven", "forty seven"], "prompt": "How many counties does Kenya have under the 2010 constitution?"},
    {"id": "know06", "cat": "knowledge", "aliases": ["wangari maathai", "maathai"], "prompt": "Which Kenyan woman won the Nobel Peace Prize in 2004?"},
    {"id": "know07", "cat": "knowledge", "aliases": ["mombasa"], "prompt": "Which Kenyan city has the country's largest seaport?"},
    {"id": "know08", "cat": "knowledge", "rule": "mashujaa", "prompt": "On what date (day and month) is Mashujaa Day celebrated in Kenya each year?"},
    {"id": "know09", "cat": "knowledge", "exact": ["Au"], "prompt": "What is the chemical symbol for gold?"},
    {"id": "know10", "cat": "knowledge", "aliases": ["8", "eight"], "prompt": "How many planets are in our solar system?"},
    {"id": "know11", "cat": "knowledge", "aliases": ["chinua achebe", "achebe"], "prompt": "Who wrote the novel Things Fall Apart?"},
    {"id": "know12", "cat": "knowledge", "aliases": ["pacific"], "prompt": "What is the largest ocean on Earth?"},
]


def full_prompt(item):
    suffix = {"math": MATH_SUFFIX, "code": CODE_SUFFIX, "knowledge": KNOW_SUFFIX}.get(item["cat"], "")
    return item["prompt"] + suffix


def _num(s):
    s = s.replace(",", "").strip().rstrip(".")
    try:
        return float(s)
    except ValueError:
        return None


def _demd(s):
    """Remove markdown emphasis, code ticks and LaTeX wrappers so formatting never decides a score."""
    s = re.sub(r"[*_\x60]", "", s)
    s = re.sub(r"\\boxed\{([^}]*)\}", r"\1", s)
    return s.replace("$", "")


NUM = r"-?\d[\d,]*(?:\.\d+)?"


def check_math(item, ans):
    a = _demd(ans)
    lines = re.findall(r"Answer\s*[:=]\s*(.*)", a, flags=re.I)
    got, how = None, "no number"
    if lines:
        rest = re.sub(r"^(?:KSh|KES|Sh)\.?\s*", "", lines[-1].strip(), flags=re.I)
        m = re.match(r"(" + NUM + r")(?![\d/eE^])", rest)
        if m:
            got, how = _num(m.group(1)), "Answer: line"
        else:
            how = "Answer: line not a plain number: %r" % rest[:30]
    else:
        nums = re.findall(NUM, a)
        if nums:
            got, how = _num(nums[-1]), "last number (no Answer: line)"
    ok = got is not None and abs(got - float(item["answer"])) < 1e-6
    return ok, "got %r via %s, expected %r" % (got, how, item["answer"])


def extract_code(ans, func):
    blocks = re.findall(FENCE + r"(?:python|py)?\s*\n(.*?)" + FENCE, ans, flags=re.S)
    for b in reversed(blocks):
        if "def " + func in b:
            return b
    if "def " + func in ans:
        return ans[ans.index("def " + func):].split(FENCE)[0]
    return None


def check_code(item, ans, timeout=10):
    code = extract_code(ans, item["func"])
    if code is None:
        return False, "no function %s found" % item["func"]
    token = "PASS_" + uuid.uuid4().hex  # random, so submitted code cannot fake a pass
    src = code + "\n\n" + item["tests"] + "\nprint(%r)\n" % token
    with tempfile.TemporaryDirectory() as td:
        path = os.path.join(td, "t.py")
        with open(path, "w") as f:
            f.write(src)
        try:
            p = subprocess.run([sys.executable, "-I", path], cwd=td, capture_output=True, text=True,
                               timeout=timeout, env={"PATH": "/usr/bin:/bin", "HOME": td})
        except subprocess.TimeoutExpired:
            return False, "timeout after %ss" % timeout
    ok = p.returncode == 0 and p.stdout.strip().endswith(token)
    return ok, "pass" if ok else ("fail: " + (p.stderr.strip().splitlines() or ["?"])[-1][:200])


def _lines(ans):
    return [l for l in ans.strip().splitlines() if l.strip()]


def check_instruction(item, ans):
    a = ans.strip()
    r = item["rule"]
    if r == "three_bullets":
        ls = _lines(a)
        ok = len(ls) == 3 and all(l.startswith("- ") for l in ls)
        return ok, "%d non-empty lines" % len(ls)
    if r == "lowercase_nairobi":
        ok = (bool(re.search(r"[a-z]", a)) and a == a.lower() and "nairobi" in a and len(_lines(a)) == 1
              and len(re.findall(r"[.!?](?:\s|$)", a)) <= 1)
        return ok, "lowercase=%s" % (a == a.lower())
    if r == "json_capital":
        try:
            obj = json.loads(a)
        except Exception as e:
            return False, "not plain JSON: %s" % type(e).__name__
        ok = (isinstance(obj, dict) and set(obj) == {"city", "country"}
              and str(obj["city"]).strip().lower() == "nairobi" and str(obj["country"]).strip().lower() == "kenya")
        return ok, "parsed %r" % (obj,)
    if r == "twelve_words":
        n = len(a.split())
        return n == 12, "%d words" % n
    if r == "upper_brackets":
        ok = bool(re.fullmatch(r"\[\[[^a-z\[\]]*[A-Z][^a-z\[\]]*\]\]", a))
        return ok, "got %r" % a[:80]
    if r == "four_fruits_sorted":
        if "\n" in a:
            return False, "more than one line"
        parts = [p.strip().rstrip(".").strip() for p in a.split(",")]
        low = [p.lower() for p in parts]
        ok = (len(parts) == 4 and all(parts) and low == sorted(low) and len(set(low)) == 4
              and all(re.fullmatch(r"[a-z][a-z' -]*", p) for p in low))
        return ok, "items %r" % parts
    if r == "kericho_end":
        n_sent = len(re.findall(r"[.!?](?:\s|$)", a))
        ok = "kericho" in a.lower() and "tea" in a.lower() and a.endswith("That is all.") and 2 <= n_sent <= 4 and len(_lines(a)) == 1
        return ok, "ends %r" % a[-20:]
    if r == "word_number":
        norm = _demd(a).lower().strip().rstrip(".!").replace("-", " ")
        norm = " ".join(norm.split())
        ok = norm == "sixty three" and not re.search(r"\d", a)
        return ok, "got %r" % a[:40]
    raise ValueError(r)


def check_summary(item, ans):
    a = ans.strip()
    low = a.lower()
    n = len(a.split())
    missing = [f[0] for f in item["facts"] if not any(alt in low for alt in f)]
    ok = n <= item["max_words"] and not missing and n > 0
    return ok, "%d words, missing %r" % (n, missing)


def check_knowledge(item, ans):
    a = ans.strip()
    low = _demd(a).lower().strip()
    if item.get("rule") == "mashujaa":
        mon = r"oct(?:ober|\.)?(?![a-z])"
        ok = bool(re.search(r"\b20(?:th)?[\s-]+(?:of\s+)?" + mon, low) or re.search(mon + r"[\s-]+20(?:th)?\b", low))
        return ok, "got %r" % a[:60]
    if "exact" in item:
        core = re.sub(r"[^A-Za-z]", "", _demd(a))
        return core in item["exact"], "got %r" % a[:40]
    ok = any(re.search(r"(?<![a-z0-9])" + re.escape(al) + r"(?![a-z0-9])", low) for al in item["aliases"])
    return ok, "got %r" % a[:60]


def check_item(item, ans):
    return {"math": check_math, "code": check_code, "instruction": check_instruction,
            "summary": check_summary, "knowledge": check_knowledge}[item["cat"]](item, ans)
