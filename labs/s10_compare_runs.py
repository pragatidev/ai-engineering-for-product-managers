"""Section 10: compare two eval runs row by row. Which rows did the change fix, and which did it break?

Run it after both evals:  python labs/s10_compare_runs.py v1 v2
"""
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from eval.report import check_rates, pass_rates  # noqa: E402


def load(version: str, size: str = "small") -> dict:
    return json.loads((ROOT / "runs" / f"eval_{version}_{size}.json").read_text(encoding="utf-8"))


def compare(old: dict, new: dict) -> tuple[list, list]:
    before = {r["row_id"]: r for r in old["rows"]}
    fixed = [r for r in new["rows"] if r["passed"] and not before[r["row_id"]]["passed"]]
    broken = [r for r in new["rows"] if not r["passed"] and before[r["row_id"]]["passed"]]
    return fixed, broken


if __name__ == "__main__":
    a, b = (sys.argv[1], sys.argv[2]) if len(sys.argv) > 2 else ("v1", "v2")
    old, new = load(a), load(b)
    fixed, broken = compare(old, new)
    print(f"Comparing prompt {a} with prompt {b}, row by row\n")
    print(f"Rows fixed by {b} ({len(fixed)}):")
    for r in fixed:
        print(f"  {r['row_id']}  {r['kind']}")
    print(f"Rows broken by {b} ({len(broken)}):")
    for r in broken:
        print(f"  {r['row_id']}  {r['kind']}  {'; '.join(r['reasons'])}")
    print(f"\n{'Kind':<17}{a:>10}{b:>10}")
    rates_a, rates_b = pass_rates(old["rows"]), pass_rates(new["rows"])
    for kind in rates_a:
        (pa, ta), (pb, tb) = rates_a[kind], rates_b[kind]
        print(f"{kind:<17}{f'{pa} of {ta}':>10}{f'{pb} of {tb}':>10}")
    print(f"{'all rows':<17}{old['summary']['passed']:>5} of {old['summary']['rows']}"
          f"{new['summary']['passed']:>5} of {new['summary']['rows']}")
    checks_a, checks_b = check_rates(old["rows"]), check_rates(new["rows"])
    if checks_a or checks_b:
        print(f"\n{'Check':<17}{a:>10}{b:>10}")
        for name in dict.fromkeys(list(checks_a) + list(checks_b)):
            cells = [f"{p} of {t}" if (p, t) != (None, None) else "-"
                     for p, t in (checks_a.get(name, (None, None)), checks_b.get(name, (None, None)))]
            print(f"{name:<17}{cells[0]:>10}{cells[1]:>10}")
