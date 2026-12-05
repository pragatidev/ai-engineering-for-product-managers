"""Section 7: the same question, sent once with one help page and once with all six.

Run it:  python labs/s7_stuffed_prompt.py
The question is the same. Only what goes into the window changes, and you pay for every token of it.
"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))  # lets this file find llm.py in the main folder

import llm  # noqa: E402
from app.desk import HELP_DIR, help_pages_text  # noqa: E402
from prices import cost_usd, money  # noqa: E402

QUESTION = "How long does a refund take after my return arrives?"
INSTRUCTIONS = "Answer the customer's question in two sentences, using only the help pages below.\n\n"

one_page = '<page name="refunds.md">\n' + (HELP_DIR / "refunds.md").read_text(encoding="utf-8") + "\n</page>"
setups = [("One help page", INSTRUCTIONS + one_page), ("All six help pages", INSTRUCTIONS + help_pages_text())]

print(f"Question: {QUESTION}\n")
for name, prompt in setups:
    r = llm.call(prompt, QUESTION)
    cost = cost_usd(r.model, r.input_tokens, r.output_tokens)
    print(f"{name}")
    print(f"  reply: {r.text.strip()}")
    print(f"  tokens in: {r.input_tokens}   tokens out: {r.output_tokens}   seconds: {r.seconds:.2f}   cost: {money(cost)}")
    print(f"  cost of 10,000 questions like this: {money(None if cost is None else cost * 10_000)}\n")
print(f"Model: {r.model}   (prices from prices.md)")
