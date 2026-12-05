"""Section 10: run the whole test set through the desk and read it against the acceptance criteria.

Run it:  python labs/s10_run_eval.py --prompt v1
         python labs/s10_run_eval.py --prompt v2
Four steps: loop over the rows, run the desk, check each answer with code, report.
"""
import argparse
import csv
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))  # lets this file find llm.py and the other folders

from app.desk import run_desk  # noqa: E402
from eval.checks import format_ok, row_passes  # noqa: E402
from eval.report import check_criteria, print_criteria, print_report, summarize  # noqa: E402

parser = argparse.ArgumentParser()
parser.add_argument("--prompt", default="v1", help="the prompt version: v1 or v2")
parser.add_argument("--size", default="small", help="small or large model")
args = parser.parse_args()

with open(ROOT / "tests" / "test_set.csv", encoding="utf-8", newline="") as f:
    test_rows = list(csv.DictReader(f))

results, model = [], ""
for row in test_rows:                                                      # 1. loop
    answer, r, proposals = run_desk(row["ticket"], args.prompt, args.size, queue=False)   # 2. run
    passed, reasons = row_passes(row, r.text)                              # 3. check
    model = r.model
    results.append({"row_id": row["row_id"], "kind": row["kind"], "passed": passed, "reasons": reasons,
                    "valid_format": format_ok(r.text)[0], "answer": answer, "reply_text": r.text,
                    "input_tokens": r.input_tokens, "output_tokens": r.output_tokens,
                    "seconds": r.seconds, "calls": r.calls})
    print(f"{row['row_id']}  {'PASS' if passed else 'FAIL'}  {row['kind']:<17} {'; '.join(reasons)}")

summary = summarize(results, model)                                        # 4. report
print(f"\nPrompt {args.prompt}   model {model}   rows {len(results)}")
print_report(summary)
print_criteria(check_criteria(summary))

out = ROOT / "runs" / f"eval_{args.prompt}_{args.size}.json"
out.write_text(json.dumps({"prompt": args.prompt, "model": model, "summary": summary, "rows": results},
                          indent=2), encoding="utf-8")
print(f"\nSaved every row to {out.relative_to(ROOT)}")
