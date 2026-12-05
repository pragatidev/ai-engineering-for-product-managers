"""The format check on a real reply, then on a copy we break on purpose.

Run it after labs/s9_first_call.py:  python labs/s9_format_check.py
No model call: the check is plain code, so it is free and gives the same answer every time.
"""
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))  # lets this file find eval/ in the main folder

from app.desk import parse_answer  # noqa: E402
from eval.checks import format_ok  # noqa: E402

reply = (ROOT / "runs" / "last_reply.txt").read_text(encoding="utf-8")
answer = parse_answer(reply) or {}
print(f"Parsed from the real reply:  category = {answer.get('category')}   urgency = {answer.get('urgency')}")

ok, why = format_ok(reply)
print(f"Format check on the real reply:            {'PASS' if ok else 'FAIL'} ({why})")

broken = reply.strip()[:-25]  # the same reply with its last 25 characters cut off, broken on purpose
ok, why = format_ok(broken)
print(f"Format check on a copy cut short on purpose: {'PASS' if ok else 'FAIL'} ({why})")
