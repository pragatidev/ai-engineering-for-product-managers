"""An AI judge: a larger model scores one real desk reply, first with no rule, then with a written rule.

Run it:  python eval/judge.py              (three takes without the rule, three with it)
         python eval/judge.py --takes 5

The reply under test is in eval/judge_case.json, copied word for word from a real eval run.
The judge's instructions are prompts/judge.md; the rule is prompts/judge_rule.md. Change the rule, save it,
and run this again: no code changes needed. Then check the judge's scores against your own label.
"""
import argparse
import json
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))  # lets this file find llm.py in the main folder

import llm  # noqa: E402

CASE_FILE = ROOT / "eval" / "judge_case.json"
HELP_DIR = ROOT / "larkfield" / "help_center"


def load_case(path: Path = CASE_FILE) -> dict:
    return json.loads(path.read_text(encoding="utf-8"))


def read_rule() -> str:
    return (ROOT / "prompts" / "judge_rule.md").read_text(encoding="utf-8").strip()


def judge_prompt(rule: str | None) -> str:
    """The judge's instructions, with the rule put in where it says {rule}, or nothing there when there is no rule."""
    template = (ROOT / "prompts" / "judge.md").read_text(encoding="utf-8")
    return template.replace("{rule}", f"\nJudge the reply by this rule:\n{rule}\n" if rule else "")


def case_text(case: dict) -> str:
    """What the judge reads: the ticket, the order record, the cited help page and the reply."""
    page = (HELP_DIR / case["cited_page"]).read_text(encoding="utf-8").strip()
    return (f"<ticket>\n{case['ticket']}\n</ticket>\n\n"
            f"<order_record>\n{case['order_record']}\n</order_record>\n\n"
            f"<help_page name=\"{case['cited_page']}\">\n{page}\n</help_page>\n\n"
            f"<reply>\n{case['reply']}\n</reply>")


def parse_verdict(text: str) -> tuple[str, str]:
    """The score (PASS or FAIL) and the reason. If the judge broke the format, the score is NO SCORE."""
    score = re.search(r"^\W*SCORE\W*:?\W*(PASS|FAIL)\b", text, re.IGNORECASE | re.MULTILINE)
    reason = re.search(r"^\W*REASON\W*:?\s*(.+)", text, re.IGNORECASE | re.MULTILINE | re.DOTALL)
    if not score:
        return "NO SCORE", text.strip()
    return score.group(1).upper(), (reason.group(1).strip() if reason else "")


def judge(case: dict, rule: str | None, takes: int = 3) -> list[dict]:
    prompt, text = judge_prompt(rule), case_text(case)
    results = []
    for n in range(1, takes + 1):
        result = llm.call(prompt, text, size="large", effort="low")
        score, reason = parse_verdict(result.text)
        results.append({"take": n, "score": score, "reason": reason, "model": result.model,
                        "input_tokens": result.input_tokens, "output_tokens": result.output_tokens,
                        "seconds": round(result.seconds, 2)})
        print(f"  Take {n}: {score}   (model {result.model}, tokens in {result.input_tokens}, "
              f"out {result.output_tokens}, {result.seconds:.2f} s)")
        print(f"    Reason: {reason}")
    return results


def main() -> None:
    parser = argparse.ArgumentParser(description="Score one real desk reply with an AI judge.")
    parser.add_argument("--takes", type=int, default=3, help="how many times to ask the judge each way")
    args = parser.parse_args()

    case, rule = load_case(), read_rule()
    print(f"The reply under test: {case['source']}")
    print(f"Ticket: {case['ticket']}")
    print(f"Order record: {case['order_record']}")
    print(f"Cited page: {case['cited_page']}")
    print(f"Reply: {case['reply']}")
    print()
    print("Without a rule:")
    without = judge(case, None, args.takes)
    print()
    print(f"With the rule: {rule}")
    with_rule = judge(case, rule, args.takes)
    print()
    for name, takes in (("Without the rule", without), ("With the rule", with_rule)):
        counts = {s: sum(t["score"] == s for t in takes) for s in ("PASS", "FAIL", "NO SCORE")}
        print(f"{name}: PASS {counts['PASS']} of {len(takes)}, FAIL {counts['FAIL']} of {len(takes)}"
              + (f", NO SCORE {counts['NO SCORE']}" if counts["NO SCORE"] else ""))

    (ROOT / "runs").mkdir(exist_ok=True)
    (ROOT / "runs" / "judge_takes.json").write_text(json.dumps(
        {"case": case["source"], "rule": rule, "without_rule": without, "with_rule": with_rule}, indent=2),
        encoding="utf-8")


if __name__ == "__main__":
    main()
