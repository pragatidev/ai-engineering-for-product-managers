"""Section 7: one ticket, streamed. How long until the first words, and how long in total?

Run it:  python labs/s7_one_request_stream.py            (ticket T-12)
         python labs/s7_one_request_stream.py T-05
"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))  # lets this file find llm.py in the main folder

import llm  # noqa: E402
from app.desk import load_tickets, system_prompt  # noqa: E402
from prices import cost_usd, money  # noqa: E402

ticket_id = sys.argv[1] if len(sys.argv) > 1 else "T-12"
ticket = next(t["ticket"] for t in load_tickets() if t["ticket_id"] == ticket_id)

print(f"Ticket {ticket_id}: {ticket}\n")
r = llm.call(system_prompt("v1"), ticket, stream=True)
print(r.text.strip())
print(f"\nModel: {r.model}")
print(f"Time to first token: {r.first_token_seconds:.2f} seconds")
print(f"Total time:          {r.seconds:.2f} seconds")
print(f"Tokens in: {r.input_tokens}   tokens out: {r.output_tokens}")
print(f"Cost: {money(cost_usd(r.model, r.input_tokens, r.output_tokens))}   (prices from prices.md)")
