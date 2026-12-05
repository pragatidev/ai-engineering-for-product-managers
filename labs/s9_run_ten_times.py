"""Run the prompt file ten times on one ticket and count how many labels agree.

Run it:  python labs/s9_run_ten_times.py             (prompts/triage_v1.md, ticket T-27)
         python labs/s9_run_ten_times.py T-07
Change prompts/triage_v1.md, save it, and run this again: no code changes needed.
"""
import sys
from collections import Counter
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))  # lets this file find llm.py in the main folder

import llm  # noqa: E402
from app.desk import load_tickets, parse_answer, system_prompt  # noqa: E402

ticket_id = sys.argv[1] if len(sys.argv) > 1 else "T-27"
ticket = next(t["ticket"] for t in load_tickets() if t["ticket_id"] == ticket_id)
prompt = system_prompt("v1")   # read fresh from the file every time you run

print(f"Ticket {ticket_id}: {ticket}")
labels = []
for n in range(1, 11):
    answer = parse_answer(llm.call(prompt, ticket).text) or {}
    labels.append(answer.get("category", "(not valid JSON)"))
    print(f"  run {n:>2}: {labels[-1]}")

top_label, agree = Counter(labels).most_common(1)[0]
print(f"{agree} of 10 runs agree on '{top_label}'.   All labels: {dict(Counter(labels))}")
