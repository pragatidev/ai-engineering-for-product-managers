"""Section 2: the same ticket, twenty times. How many different answers come back?

Run it:  python labs/s2_same_request_20.py            (ticket T-27, twenty runs)
         python labs/s2_same_request_20.py T-05 10
Every run uses the model's default settings: this course sets no temperature.
"""
import sys
from collections import Counter
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))  # lets this file find llm.py in the main folder

import llm  # noqa: E402
from app.desk import load_tickets, parse_answer, system_prompt  # noqa: E402


def run(ticket_id: str = "T-27", times: int = 20) -> None:
    ticket = next(t["ticket"] for t in load_tickets() if t["ticket_id"] == ticket_id)
    prompt = system_prompt("v1")
    print(f"Ticket {ticket_id}: {ticket}\n")
    labels, replies = [], []
    for n in range(1, times + 1):
        result = llm.call(prompt, ticket)
        answer = parse_answer(result.text) or {}
        label = answer.get("category", "(not valid JSON)")
        reply = answer.get("reply", result.text).strip()
        labels.append(label)
        replies.append(reply)
        first_line = reply.split(". ")[0][:90]
        print(f"{n:>2}. {label:<17} {first_line}")
    print(f"\nModel: {result.model}")
    print(f"Labels: {dict(Counter(labels))}")
    print(f"Distinct labels: {len(set(labels))} of {times}")
    print(f"Distinct replies: {len(set(replies))} of {times}")


if __name__ == "__main__":
    run(sys.argv[1] if len(sys.argv) > 1 else "T-27", int(sys.argv[2]) if len(sys.argv) > 2 else 20)
