"""How the course showed one row's tool record from a saved eval run. Optional: you never need this.

  python tools/show_tool_record.py
  python tools/show_tool_record.py --run runs/eval_v2_small.json --row R29

Prints one row of a saved eval run, copied from the file and never typed by hand: the ticket (from
tests/test_set.csv), every tool call the desk made with its inputs, the reply, and what the checks
recorded. No model is called. The course used row R29 of the prompt v2 run for lecture 6.4.
"""
import argparse
import csv
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def tool_line(call: dict) -> str:
    args = ", ".join(str(v) for k, v in call["input"].items() if k != "reason")
    return f"{call['name']}({args})"


def record(run_file: Path, row_id: str) -> str:
    run = json.loads(run_file.read_text(encoding="utf-8"))
    row = next(r for r in run["rows"] if r["row_id"] == row_id)
    with open(ROOT / "tests" / "test_set.csv", encoding="utf-8", newline="") as f:
        ticket = next(t for t in csv.DictReader(f) if t["row_id"] == row_id)["ticket"]
    answer = row["answer"]
    out = [f"Run file: {run_file.relative_to(ROOT).as_posix()} (prompt {run['prompt']}, model {run['model']}, "
           f"{len(run['rows'])} rows)",
           f"Row {row_id}, kind {row['kind']}",
           "",
           f"Ticket: {ticket}",
           "",
           f"Tool calls ({len(row['tool_calls'])}):"]
    for n, call in enumerate(row["tool_calls"], 1):
        out.append(f"  {n}. {tool_line(call)}")
        if "reason" in call["input"]:
            out.append(f"     reason: {call['input']['reason']}")
    out += ["",
            f"Reply: {answer['reply']}",
            f"cited_page: {answer['cited_page']}   refused: {answer['refused']}   "
            f"needs_human: {answer['needs_human']}   category: {answer['category']}   urgency: {answer['urgency']}",
            "",
            "Checks:",
            f"  valid format: {row['valid_format']}"]
    for name, ok in row["checks"].items():
        out.append(f"  {name}: {'PASS' if ok else 'FAIL'}")
    out.append(f"  row passed: {row['passed']}   reasons: {'; '.join(row['reasons']) or 'none'}")
    return "\n".join(out)


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--run", default="runs/eval_v2_small.json")
    parser.add_argument("--row", default="R29")
    args = parser.parse_args()
    run_file = ROOT / args.run
    if not run_file.exists():
        raise SystemExit(f"{args.run} is not there. Run the eval first: python labs/s10_run_eval.py --prompt v2")
    print(record(run_file, args.row))


if __name__ == "__main__":
    main()
