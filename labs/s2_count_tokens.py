"""Section 2: words and tokens for three texts, and how many tokens fit in the model's window.

Run it:  python labs/s2_count_tokens.py
Counting tokens on the hosted route is free: it calls the token counter, not the model.
"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))  # lets this file find llm.py in the main folder

import llm  # noqa: E402
from app.desk import HELP_DIR, help_pages_text, load_tickets  # noqa: E402

ticket = load_tickets()[2]["ticket"]                       # a one-line ticket
one_page = (HELP_DIR / "shipping.md").read_text(encoding="utf-8")
all_pages = help_pages_text()                              # all six help pages together

info = llm.model_info("small")
print(f"Model: {info['id']} ({info['display_name']})")
print(f"Context window: {info['max_input_tokens']} tokens\n")
print(f"{'Text':<28}{'Words':>8}{'Tokens':>9}{'Tokens per word':>17}")
for name, text in [("One ticket", ticket), ("One help page (shipping)", one_page), ("All six help pages", all_pages)]:
    words = len(text.split())
    tokens = llm.count_tokens(text)
    print(f"{name:<28}{words:>8}{tokens:>9}{tokens / words:>17.2f}")
print("\nThe token counts include a few tokens the API adds around every message.")
