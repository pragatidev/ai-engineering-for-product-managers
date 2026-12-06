"""Capstone: run the same return requests on the small and the large model, then read them side by side.

Run it:  python capstone/run_capstone_eval.py
         python capstone/run_capstone_eval.py --set capstone/test_set_template.csv
For each model: pass rate per kind of row, cost per 1,000 requests, and p50 and p95 seconds.
"""
import argparse
import csv
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))  # lets this file find llm.py in the main folder

import llm  # noqa: E402
from app.desk import help_pages_text  # noqa: E402
from eval.checks import capstone_row_passes  # noqa: E402
from eval.report import pass_rates, percentile  # noqa: E402
from prices import cost_usd, money  # noqa: E402

parser = argparse.ArgumentParser()
parser.add_argument("--set", default="capstone/test_set_reference.csv", help="the test set to run")
args = parser.parse_args()

prompt = (ROOT / "capstone" / "returns_prompt.md").read_text(encoding="utf-8").replace("{help_pages}", help_pages_text())
with open(ROOT / args.set, encoding="utf-8", newline="") as f:
    rows = list(csv.DictReader(f))

summaries = {}
for size in ["small", "large"]:
    print(f"\n=== {size} model: {llm.model_name(size)} ===")
    results = []
    for row in rows:
        r = llm.call(prompt, f"Return request: {row['request']}\n\nOrder record: {row['order_record']}", size=size)
        passed, reasons = capstone_row_passes(row, r.text)
        results.append({"row_id": row["row_id"], "kind": row["kind"], "passed": passed, "reasons": reasons,
                         "reply_text": r.text, "input_tokens": r.input_tokens, "output_tokens": r.output_tokens,
                         "seconds": r.seconds, "model": r.model})
        print(f"{row['row_id']}  {'PASS' if passed else 'FAIL'}  {row['kind']:<17} {'; '.join(reasons)}")
    model = results[-1]["model"]
    costs = [cost_usd(model, x["input_tokens"], x["output_tokens"]) for x in results]
    per_1000 = None if None in costs else sum(costs) / len(costs) * 1000
    seconds = [x["seconds"] for x in results]
    summaries[size] = {"model": model, "by_kind": pass_rates(results), "passed": sum(x["passed"] for x in results),
                       "rows": len(results), "cost_per_1000": per_1000,
                       "p50": percentile(seconds, 50), "p95": percentile(seconds, 95),
                       "input_tokens": sum(x["input_tokens"] for x in results),
                       "output_tokens": sum(x["output_tokens"] for x in results)}
    (ROOT / "runs" / f"capstone_{size}.json").write_text(json.dumps({"summary": summaries[size], "rows": results},
                                                                    indent=2), encoding="utf-8")

small, large = summaries["small"], summaries["large"]
print(f"\n{'Side by side':<28}{small['model']:>20}{large['model']:>20}")
for kind in small["by_kind"]:
    (ps, ts), (pl, tl) = small["by_kind"][kind], large["by_kind"][kind]
    print(f"  {kind:<26}{f'{ps} of {ts}':>20}{f'{pl} of {tl}':>20}")
both = [("all rows", "{passed} of {rows}"), ("tokens in / out", "{input_tokens} / {output_tokens}")]
for label, pattern in both:
    print(f"  {label:<26}{pattern.format(**small):>20}{pattern.format(**large):>20}")
print(f"  {'cost per 1,000 requests':<26}{money(small['cost_per_1000']):>20}{money(large['cost_per_1000']):>20}")
print(f"  {'p50 seconds':<26}{small['p50']:>20.2f}{large['p50']:>20.2f}")
print(f"  {'p95 seconds':<26}{small['p95']:>20.2f}{large['p95']:>20.2f}")
print("\nPrices from prices.md. Pick the cheapest model that clears your acceptance criteria.")
