"""Adds up an eval run: pass rate per kind of row, seconds, tokens and cost, and each acceptance criterion."""
import json
import math
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from prices import cost_usd, money  # noqa: E402

CRITERIA_FILE = ROOT / "eval" / "criteria.json"


def percentile(values: list[float], p: float) -> float:
    """The value that p percent of the runs are at or under (nearest rank)."""
    ordered = sorted(values)
    rank = max(1, math.ceil(p / 100 * len(ordered)))
    return ordered[rank - 1]


def pass_rates(rows: list[dict]) -> dict:
    """rows: one dict per test row with "kind" and "passed". Returns {kind: (passed, total)}."""
    rates = {}
    for r in rows:
        passed, total = rates.get(r["kind"], (0, 0))
        rates[r["kind"]] = (passed + (1 if r["passed"] else 0), total + 1)
    return rates


def check_rates(rows: list[dict]) -> dict:
    """The extra checks, each over the rows that ask for it. Returns {check: (passed, total)}."""
    rates = {}
    for r in rows:
        for name, ok in r.get("checks", {}).items():
            passed, total = rates.get(name, (0, 0))
            rates[name] = (passed + (1 if ok else 0), total + 1)
    return rates


def summarize(rows: list[dict], model: str) -> dict:
    seconds = [r["seconds"] for r in rows]
    tokens_in = sum(r["input_tokens"] for r in rows)
    tokens_out = sum(r["output_tokens"] for r in rows)
    costs = [cost_usd(model, r["input_tokens"], r["output_tokens"]) for r in rows]
    total_cost = None if None in costs else sum(costs)
    return {"rows": len(rows), "passed": sum(1 for r in rows if r["passed"]),
            "valid_format": sum(1 for r in rows if r["valid_format"]),
            "p50_seconds": percentile(seconds, 50), "p95_seconds": percentile(seconds, 95),
            "input_tokens": tokens_in, "output_tokens": tokens_out, "total_cost_usd": total_cost,
            "cost_per_request_usd": None if total_cost is None else total_cost / len(rows),
            "by_kind": pass_rates(rows), "by_check": check_rates(rows)}


def print_report(summary: dict) -> None:
    print("\nPass rate by kind of row")
    for kind, (passed, total) in summary["by_kind"].items():
        print(f"  {kind:<17} {passed} of {total}   {passed / total:.0%}")
    print(f"  {'all rows':<17} {summary['passed']} of {summary['rows']}   {summary['passed'] / summary['rows']:.0%}")
    if summary.get("by_check"):
        print("\nPass rate by check (each over the rows that ask for it)")
        for name, (passed, total) in summary["by_check"].items():
            print(f"  {name:<17} {passed} of {total}   {passed / total:.0%}")
    print(f"\nValid JSON format: {summary['valid_format']} of {summary['rows']}")
    print(f"Seconds per ticket: p50 {summary['p50_seconds']:.2f}   p95 {summary['p95_seconds']:.2f}")
    print(f"Tokens: {summary['input_tokens']} in, {summary['output_tokens']} out")
    print(f"Cost of this run: {money(summary['total_cost_usd'])}   "
          f"per request: {money(summary['cost_per_request_usd'])}   (prices from prices.md)")


def check_criteria(summary: dict) -> list[tuple[str, bool]]:
    """Each acceptance criterion from eval/criteria.json, met or not."""
    c = json.loads(CRITERIA_FILE.read_text(encoding="utf-8"))
    results = []
    for kind, need in c["min_pass_rate_by_kind"].items():
        if kind in summary["by_kind"]:
            passed, total = summary["by_kind"][kind]
            results.append((f"{kind} pass rate at least {need:.0%} (got {passed / total:.0%})", passed / total >= need))
    for name, need in c.get("min_pass_rate_by_check", {}).items():
        if name in summary.get("by_check", {}):
            passed, total = summary["by_check"][name]
            results.append((f"{name} check pass rate at least {need:.0%} (got {passed / total:.0%})",
                            passed / total >= need))
    overall = summary["passed"] / summary["rows"]
    results.append((f"overall pass rate at least {c['min_pass_rate_overall']:.0%} (got {overall:.0%})",
                    overall >= c["min_pass_rate_overall"]))
    valid = summary["valid_format"] / summary["rows"]
    results.append((f"valid format at least {c['min_valid_format_rate']:.0%} (got {valid:.0%})",
                    valid >= c["min_valid_format_rate"]))
    results.append((f"p95 at most {c['max_p95_seconds']:.1f} seconds (got {summary['p95_seconds']:.2f})",
                    summary["p95_seconds"] <= c["max_p95_seconds"]))
    per = summary["cost_per_request_usd"]
    if per is not None:
        results.append((f"cost per request at most {money(c['max_cost_per_request_usd'])} (got {money(per)})",
                        per <= c["max_cost_per_request_usd"]))
    return results


def print_criteria(results: list[tuple[str, bool]]) -> None:
    print("\nAcceptance criteria (eval/criteria.json)")
    for text, met in results:
        print(f"  {'MET    ' if met else 'NOT MET'}  {text}")
    met_all = all(m for _, m in results)
    print(f"\nShip decision from the numbers: {'every criterion met' if met_all else 'not every criterion met'}")
