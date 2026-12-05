"""How the course made eval/judge_case.json. Optional: you never need this to do the course.

  python tools/make_judge_case.py

Copies one real desk answer, word for word, out of a saved eval run, together with its ticket from
tests/test_set.csv and the order record the desk's own lookup_order tool returns. Nothing is typed by hand.
The course used row R29 from the prompt v2 run (runs/eval_v2_small.json).
"""
import argparse
import csv
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from app import tools  # noqa: E402


def make_case(run_file: Path, row_id: str) -> dict:
    run = json.loads(run_file.read_text(encoding="utf-8"))
    row = next(r for r in run["rows"] if r["row_id"] == row_id)
    with open(ROOT / "tests" / "test_set.csv", encoding="utf-8", newline="") as f:
        ticket = next(t for t in csv.DictReader(f) if t["row_id"] == row_id)["ticket"]
    lookups = [c["input"]["order_id"] for c in row["tool_calls"] if c["name"] == "lookup_order"]
    answer = row["answer"]
    return {
        "source": f"{run_file.relative_to(ROOT).as_posix()}, row {row_id} (prompt {run['prompt']}, model {run['model']})",
        "row_id": row_id,
        "ticket": ticket,
        "order_record": tools.lookup_order(lookups[0]) if lookups else "",
        "cited_page": answer["cited_page"],
        "reply": answer["reply"],
        "tool_calls": row["tool_calls"],
    }


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--run", default="runs/eval_v2_small.json")
    parser.add_argument("--row", default="R29")
    parser.add_argument("--out", default="eval/judge_case.json")
    args = parser.parse_args()
    case = make_case(ROOT / args.run, args.row)
    (ROOT / args.out).write_text(json.dumps(case, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    print(f"Saved {args.out} from {case['source']}")


if __name__ == "__main__":
    main()
