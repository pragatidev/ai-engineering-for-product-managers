"""Your first LLM program: send the desk's prompt and one ticket, then read what comes back."""
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]   # the main course folder
sys.path.insert(0, str(ROOT))                # lets this file find llm.py there
import llm  # noqa: E402
from app.desk import load_tickets, system_prompt  # noqa: E402

ticket = load_tickets()[0]["ticket"]         # the first ticket in larkfield/tickets.csv
prompt = system_prompt("v1")                 # prompts/triage_v1.md, with the help pages put in
result = llm.call(prompt, ticket)            # one call to the model

print("Ticket:", ticket)
print("Reply:", result.text)
print("Tokens in:", result.input_tokens, "  Tokens out:", result.output_tokens)
print("Seconds:", round(result.seconds, 2), "  Model:", result.model)
(ROOT / "runs" / "last_reply.txt").write_text(result.text, encoding="utf-8")  # kept for the format check
if "--show-json" in sys.argv:
    print(json.dumps(result.raw, indent=2))  # the whole reply, exactly as it came back
