"""The human gate. The desk can only propose a refund; a person approves or rejects it.

approvals/pending.jsonl   proposals waiting for a person
approvals/ledger.csv      refunds a person approved (the only place money is "sent" in this course)
approvals/audit.log       one line for every decision, approved or rejected
"""
import csv
import json
import time
from pathlib import Path

FOLDER = Path(__file__).resolve().parents[1] / "approvals"


def _now() -> str:
    return time.strftime("%Y-%m-%dT%H:%M:%S")


def _read(path: Path) -> list[dict]:
    if not path.exists():
        return []
    return [json.loads(line) for line in path.read_text(encoding="utf-8").splitlines() if line.strip()]


def pending(folder: Path = FOLDER) -> list[dict]:
    return _read(folder / "pending.jsonl")


def ledger(folder: Path = FOLDER) -> list[dict]:
    path = folder / "ledger.csv"
    if not path.exists():
        return []
    with open(path, encoding="utf-8", newline="") as f:
        return list(csv.DictReader(f))


def propose(order_id: str, amount: float, reason: str, ticket_id: str = "", folder: Path = FOLDER) -> dict:
    """Write one proposal to the waiting list. No money moves."""
    folder.mkdir(exist_ok=True)
    taken = len(pending(folder)) + len(_read(folder / "decided.jsonl"))
    proposal = {"proposal_id": f"P-{taken + 1:04d}", "time": _now(), "ticket_id": ticket_id,
                "order_id": order_id, "amount": round(float(amount), 2), "reason": reason}
    with open(folder / "pending.jsonl", "a", encoding="utf-8") as f:
        f.write(json.dumps(proposal) + "\n")
    return proposal


def decide(proposal_id: str, approve: bool, reviewer: str, note: str = "", folder: Path = FOLDER) -> str:
    """A person decides. Approve writes one ledger row; reject writes none. Both write one audit line."""
    waiting = pending(folder)
    match = [p for p in waiting if p["proposal_id"] == proposal_id]
    if not match:
        return f"No pending proposal {proposal_id}."
    proposal = match[0]
    verdict = "APPROVED" if approve else "REJECTED"
    if approve:
        new_file = not (folder / "ledger.csv").exists()
        with open(folder / "ledger.csv", "a", encoding="utf-8", newline="") as f:
            writer = csv.writer(f)
            if new_file:
                writer.writerow(["time", "proposal_id", "order_id", "amount", "approved_by"])
            writer.writerow([_now(), proposal_id, proposal["order_id"], f"{proposal['amount']:.2f}", reviewer])
    # Move the proposal from the waiting list to the decided list.
    with open(folder / "pending.jsonl", "w", encoding="utf-8") as f:
        for p in waiting:
            if p["proposal_id"] != proposal_id:
                f.write(json.dumps(p) + "\n")
    with open(folder / "decided.jsonl", "a", encoding="utf-8") as f:
        f.write(json.dumps(dict(proposal, decision=verdict, reviewer=reviewer, note=note)) + "\n")
    line = (f"{_now()} {verdict} {proposal_id} order={proposal['order_id']} "
            f"amount={proposal['amount']:.2f} by={reviewer} note={note or '-'}")
    with open(folder / "audit.log", "a", encoding="utf-8") as f:
        f.write(line + "\n")
    return line
