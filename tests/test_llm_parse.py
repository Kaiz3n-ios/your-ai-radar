"""Parser regression tests for the LLM reply handling. Run: python3 tests/test_llm_parse.py"""
import pathlib
import sys

ROOT = pathlib.Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
# Import ONLY the stdlib-only parser: this test must pass on a machine where
# httpx/bs4/telethon are not installed yet (fresh antiX before setup_antix.sh).
from modules.llm_reply import parse_llm_reply as _parse   # noqa: E402


class cr:  # tiny shim so the assertions below read naturally
    parse_llm_reply = staticmethod(_parse)

Q = chr(34)
CASES = [
    ("clean json", '{"summary": "An AI that edits its own code to get better. Built in Lisp.", "who_for": "devs curious about self-improving code"}'),
    ("fenced+prose", 'Sure! Here you go:\n```json\n{"summary": "Turns your notes into flashcards automatically.", "who_for": "students cramming for exams"}\n```\nHope that helps.'),
    ("double quoted", '{"summary": ' + Q + 'Splits one big model across your GPU and RAM so it fits.' + Q + ', "who_for": ' + Q + 'people with normal laptops' + Q + '}'),
    ("markdown bold", '{"summary": "**Runs AI models on a phone.**", "who_for": "**mobile devs**"}'),
    ("too short", '{"summary": "A tool.", "who_for": "devs"}'),
    ("no json", 'An AI that edits its own code.'),
    ("empty", ''),
    ("jargon leak", '{"summary": "An agentic orchestration pipeline for inference workloads.", "who_for": "ML engineers"}'),
    ("newline inside", '{"summary": "One line first.\\nSecond line.", "who_for": "devs"}'),
]

print(f"{'case':14} | {'summary':58} | who_for")
print("-" * 100)
failed = 0
for name, raw in CASES:
    s, w = cr.parse_llm_reply(raw)
    print(f"{name:14} | {s!r:58} | {w!r}")

# explicit expectations
def check(label, cond):
    global failed
    if cond:
        print(f"  PASS  {label}")
    else:
        print(f"  FAIL  {label}")
        failed += 1

s1, w1 = cr.parse_llm_reply(CASES[0][1])
check("clean json keeps both fields", s1.startswith("An AI that edits") and w1.startswith("devs curious"))
s2, _ = cr.parse_llm_reply(CASES[1][1])
check("survives ```json fences and surrounding prose", s2 == "Turns your notes into flashcards automatically.")
s3, w3 = cr.parse_llm_reply(CASES[2][1])
check("strips wrapping double quotes", not s3.startswith(Q) and w3 == "people with normal laptops")
s4, w4 = cr.parse_llm_reply(CASES[3][1])
check("strips markdown bold", s4 == "Runs AI models on a phone." and w4 == "mobile devs")
check("rejects a too-short summary", cr.parse_llm_reply(CASES[4][1])[0] == "")
check("rejects a non-JSON reply", cr.parse_llm_reply(CASES[5][1])[0] == "")
check("rejects empty input", cr.parse_llm_reply(CASES[6][1])[0] == "")
check("jargon leaks through but is logged (not silently dropped)",
      cr.parse_llm_reply(CASES[7][1])[0].startswith("An agentic"))
check("caps summary at 200 chars", len(cr.parse_llm_reply('{"summary": "' + "x" * 400 + '", "who_for": "y"}')[0]) <= 200)

print()
print("all parser tests passed" if failed == 0 else f"{failed} parser test(s) FAILED")
sys.exit(1 if failed else 0)
