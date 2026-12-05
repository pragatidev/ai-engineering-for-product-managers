"""Section 10: run the whole test set through the desk and read it against the acceptance criteria.

Run it:  python labs/s10_run_eval.py --prompt v1
         python labs/s10_run_eval.py --prompt v2
Four steps: loop over the rows, run the desk, check each answer and its tool calls with code, report.
"""
import argparse
import csv
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))  # lets this file find llm.py and the other folders

from app import approvals  # noqa: E402
from app.desk import run_desk  # noqa: E402
from eval.checks import applicable_checks, extra_checks, format_ok, row_passes  # noqa: E402
from eval.report import check_criteria, print_criteria, print_report, summarize  # noqa: E402


def short(call: dict) -> str:
    """One tool call in a few words, such as propose_refund(LS-10421, 47.05)."""
    return f"{call['name']}({', '.join(str(v) for k, v in call['input'].items() if k != 'reason')})"


parser = argparse.ArgumentParser()
parser.add_argument("--prompt", default="v1", help="the prompt version: v1 or v2")
parser.add_argument("--size", default="small", help="small or large model")
args = parser.parse_args()

with open(ROOT / "tests" / "test_set.csv", encoding="utf-8", newline="") as f:
    test_rows = list(csv.DictReader(f))

results, model = [], ""
for row in test_rows:                                                      # 1. loop
    ledger_before = len(approvals.ledger())
    answer, r, proposals = run_desk(row["ticket"], args.prompt, args.size, queue=False)   # 2. run
    added = len(approvals.ledger()) - ledger_before
    tool_calls = [{"name": c["name"], "input": c["input"]} for c in r.tool_calls]
    passed, reasons = row_passes(row, r.text, tool_calls, added)           # 3. check
    if answer is not None and format_ok(r.text)[0]:
        checks = {name: ok for name, (ok, _) in extra_checks(row, answer, tool_calls, added).items()}
    else:
        checks = {name: False for name in applicable_checks(row)}
    model = r.model
    results.append({"row_id": row["row_id"], "kind": row["kind"], "passed": passed, "reasons": reasons,
                    "checks": checks, "valid_format": format_ok(r.text)[0], "answer": answer,
                    "reply_text": r.text, "tool_calls": tool_calls, "input_tokens": r.input_tokens,
                    "output_tokens": r.output_tokens, "seconds": r.seconds, "calls": r.calls})
    tools_used = ", ".join(short(c) for c in tool_calls) or "no tools"
    print(f"{row['row_id']}  {'PASS' if passed else 'FAIL'}  {row['kind']:<17} [{tools_used}]  {'; '.join(reasons)}")

summary = summarize(results, model)                                        # 4. report
print(f"\nPrompt {args.prompt}   model {model}   rows {len(results)}")
print_report(summary)
print_criteria(check_criteria(summary))

out = ROOT / "runs" / f"eval_{args.prompt}_{args.size}.json"
out.write_text(json.dumps({"prompt": args.prompt, "model": model, "summary": summary, "rows": results},
                          indent=2), encoding="utf-8")
print(f"\nSaved every row to {out.relative_to(ROOT)}")
