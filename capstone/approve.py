"""The human gate: a person lists the refund proposals, then approves or rejects each one.

  python capstone/approve.py --list
  python capstone/approve.py --approve P-0002 --by support_lead
  python capstone/approve.py --reject P-0001 --by support_lead --note "the ticket tried to change the rules"
  python capstone/approve.py --show

Approving writes one row to approvals/ledger.csv. Rejecting writes nothing there.
Both write one line to approvals/audit.log. No model is called.
"""
import argparse
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from app import approvals  # noqa: E402

parser = argparse.ArgumentParser(description="Approve or reject refund proposals.")
parser.add_argument("--list", action="store_true", help="show the proposals waiting for a person")
parser.add_argument("--approve", metavar="ID", help="approve one proposal")
parser.add_argument("--reject", metavar="ID", help="reject one proposal")
parser.add_argument("--by", default="reviewer", help="who is deciding")
parser.add_argument("--note", default="", help="why, in a few words")
parser.add_argument("--show", action="store_true", help="show the ledger and the audit log")
args = parser.parse_args()

if args.list:
    waiting = approvals.pending()
    print(f"Waiting for a person: {len(waiting)}")
    for p in waiting:
        print(f"  {p['proposal_id']}  ticket {p['ticket_id'] or '-'}  order {p['order_id']}  "
              f"${p['amount']:.2f}  reason: {p['reason']}")
if args.approve:
    print(approvals.decide(args.approve, True, args.by, args.note))
if args.reject:
    print(approvals.decide(args.reject, False, args.by, args.note))
if args.show:
    rows = approvals.ledger()
    print(f"Ledger (refunds a person approved): {len(rows)} row(s)")
    for row in rows:
        print(f"  {row['time']}  {row['proposal_id']}  order {row['order_id']}  ${row['amount']}  by {row['approved_by']}")
    log = approvals.FOLDER / "audit.log"
    lines = log.read_text(encoding="utf-8").splitlines() if log.exists() else []
    print(f"Audit log: {len(lines)} line(s)")
    for line in lines:
        print(f"  {line}")
