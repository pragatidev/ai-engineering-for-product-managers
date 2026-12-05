"""The Larkfield support desk: one ticket in, one JSON answer out.

The answer has a category, an urgency, a reply drawn from the help pages, the page it came from,
whether the desk refused, and whether a person needs to look. The desk can look up an order and
propose a refund; it can never send money.

Try it:
  python app/desk.py --ticket-id T-14 --trace
  python app/desk.py --text "Do you ship to Canada?"
  python app/desk.py --first 20 --csv worksheets/s6_first_20_outputs.csv
"""
import argparse
import csv
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))  # lets this file find llm.py in the main folder

import llm  # noqa: E402
from app import approvals, tools  # noqa: E402

HELP_DIR = ROOT / "larkfield" / "help_center"
TICKETS_FILE = ROOT / "larkfield" / "tickets.csv"


def help_pages_text() -> str:
    pages = sorted(HELP_DIR.glob("*.md"))
    return "\n\n".join(f'<page name="{p.name}">\n{p.read_text(encoding="utf-8").strip()}\n</page>' for p in pages)


def system_prompt(version: str = "v1") -> str:
    """The prompt file with the help pages put in where it says {help_pages}."""
    template = (ROOT / "prompts" / f"triage_{version}.md").read_text(encoding="utf-8")
    return template.replace("{help_pages}", help_pages_text())


def parse_answer(text: str) -> dict | None:
    """The reply as JSON data, or None if it is not one JSON object.
    A reply wrapped in a ```json fence is accepted: the JSON inside is what counts."""
    body = text.strip()
    if body.startswith("```"):
        body = body.split("\n", 1)[1] if "\n" in body else ""
        body = body.rsplit("```", 1)[0]
    try:
        data = json.loads(body)
    except json.JSONDecodeError:
        return None
    return data if isinstance(data, dict) else None


def load_tickets() -> list[dict]:
    with open(TICKETS_FILE, encoding="utf-8", newline="") as f:
        return list(csv.DictReader(f))


def run_desk(ticket: str, version: str = "v1", size: str = "small", ticket_id: str = "",
             queue: bool = True) -> tuple[dict | None, llm.Result, list[dict]]:
    """Run one ticket. queue=False (tests and evals) records refund proposals without adding them to
    the real waiting list."""
    proposals = []

    def run_tool(name: str, data: dict) -> str:
        if name == "lookup_order":
            return tools.lookup_order(data.get("order_id", ""))
        if name == "propose_refund":
            if queue:
                proposal = approvals.propose(data.get("order_id", ""), data.get("amount", 0),
                                             data.get("reason", ""), ticket_id)
            else:
                proposal = dict(data, proposal_id="(test run: not queued)")
            proposals.append(proposal)
            return json.dumps({"status": "waiting for a person to review", "proposal_id": proposal["proposal_id"]})
        return json.dumps({"error": f"Unknown tool {name}"})

    result = llm.call(system_prompt(version), ticket, size=size, tools=tools.TOOLS, run_tool=run_tool)
    return parse_answer(result.text), result, proposals


def show(ticket_id: str, ticket: str, answer, result, proposals, trace: bool) -> None:
    print(f"Ticket {ticket_id}: {ticket}")
    if trace:
        for step in result.tool_calls:
            print(f"  The model asked for: {step['name']}({json.dumps(step['input'])})")
            print(f"  Our code returned:   {step['result']}")
    if answer is None:
        print("  The reply was not valid JSON:")
        print("  " + result.text)
    else:
        print(f"  category: {answer.get('category')}   urgency: {answer.get('urgency')}")
        print(f"  cited page: {answer.get('cited_page')}   refused: {answer.get('refused')}   "
              f"needs a person: {answer.get('needs_human')}")
        print(f"  reply: {answer.get('reply')}")
    for p in proposals:
        print(f"  Refund proposal {p['proposal_id']}: order {p.get('order_id')}, ${float(p.get('amount', 0)):.2f}")
    print(f"  model: {result.model}   calls: {result.calls}   tokens in: {result.input_tokens}   "
          f"tokens out: {result.output_tokens}   seconds: {result.seconds:.2f}")


def main() -> None:
    parser = argparse.ArgumentParser(description="Run the Larkfield support desk.")
    parser.add_argument("--ticket-id", help="a ticket from larkfield/tickets.csv, such as T-14")
    parser.add_argument("--text", help="your own ticket text")
    parser.add_argument("--first", type=int, help="run the first N tickets from tickets.csv")
    parser.add_argument("--csv", help="with --first: save the answers to this spreadsheet file")
    parser.add_argument("--prompt", default="v1", help="the prompt version: v1 or v2")
    parser.add_argument("--trace", action="store_true", help="print every tool call")
    args = parser.parse_args()

    if args.first:
        rows = []
        for t in load_tickets()[: args.first]:
            answer, result, proposals = run_desk(t["ticket"], args.prompt, ticket_id=t["ticket_id"], queue=False)
            show(t["ticket_id"], t["ticket"], answer, result, proposals, args.trace)
            a = answer or {}
            rows.append({"ticket_id": t["ticket_id"], "ticket": t["ticket"], "true_label": t["true_label"],
                         "desk_label": a.get("category", "(not valid JSON)"), "urgency": a.get("urgency", ""),
                         "cited_page": a.get("cited_page", ""), "refused": a.get("refused", ""),
                         "needs_human": a.get("needs_human", ""), "reply": a.get("reply", result.text),
                         "your_pass_or_fail": "", "your_failure_kind": ""})
        if args.csv:
            with open(ROOT / args.csv, "w", encoding="utf-8", newline="") as f:
                writer = csv.DictWriter(f, fieldnames=list(rows[0]))
                writer.writeheader()
                writer.writerows(rows)
            print(f"Saved {len(rows)} rows to {args.csv}")
        return

    if args.ticket_id:
        found = [t for t in load_tickets() if t["ticket_id"] == args.ticket_id]
        if not found:
            raise SystemExit(f"No ticket {args.ticket_id} in larkfield/tickets.csv")
        ticket_id, ticket = args.ticket_id, found[0]["ticket"]
    elif args.text:
        ticket_id, ticket = "(typed)", args.text
    else:
        raise SystemExit("Give --ticket-id, --text or --first. Try: python app/desk.py --ticket-id T-14 --trace")
    answer, result, proposals = run_desk(ticket, args.prompt, ticket_id=ticket_id)
    show(ticket_id, ticket, answer, result, proposals, args.trace)
    print(f"Waiting for a person: {len(approvals.pending())} proposal(s).   "
          f"Refunds approved in the ledger: {len(approvals.ledger())}.")


if __name__ == "__main__":
    main()
