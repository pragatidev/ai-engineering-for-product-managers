"""An AI judge: a larger model scores one real desk reply, first with no rule, then with a written rule.

Run it:  python eval/judge.py              (three takes without the rule, three with it)
         python eval/judge.py --takes 5
         python eval/judge.py --v2         (three takes with rule version 2: the judge reads all six help
                                            pages and the desk's cited_page field)

The reply under test is in eval/judge_case.json, copied word for word from a real eval run.
The judge's instructions are prompts/judge.md; the rule is prompts/judge_rule.md. Version 2 uses
prompts/judge_v2.md (one sentence differs: what the judge gets) and prompts/judge_rule_v2.md. Change the rule, save it,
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


def read_rule(v2: bool = False) -> str:
    name = "judge_rule_v2.md" if v2 else "judge_rule.md"
    return (ROOT / "prompts" / name).read_text(encoding="utf-8").strip()


def judge_prompt(rule: str | None, v2: bool = False) -> str:
    """The judge's instructions, with the rule put in where it says {rule}, or nothing there when there is no rule."""
    template = (ROOT / "prompts" / ("judge_v2.md" if v2 else "judge.md")).read_text(encoding="utf-8")
    return template.replace("{rule}", f"\nJudge the reply by this rule:\n{rule}\n" if rule else "")


def case_text(case: dict, v2: bool = False) -> str:
    """What the judge reads: the ticket, the order record, the cited help page and the reply.

    Version 2: the ticket, the order record, all six help pages, the reply and the desk's cited_page field.
    """
    if v2:
        pages = "\n\n".join(f"<help_page name=\"{p.name}\">\n{p.read_text(encoding='utf-8').strip()}\n</help_page>"
                            for p in sorted(HELP_DIR.glob("*.md")))
        return (f"<ticket>\n{case['ticket']}\n</ticket>\n\n"
                f"<order_record>\n{case['order_record']}\n</order_record>\n\n"
                f"<help_pages>\n{pages}\n</help_pages>\n\n"
                f"<reply>\n{case['reply']}\n</reply>\n\n"
                f"<desk_cited_page_field>\n{case['cited_page']}\n</desk_cited_page_field>")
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


def judge(case: dict, rule: str | None, takes: int = 3, v2: bool = False) -> list[dict]:
    prompt, text = judge_prompt(rule, v2), case_text(case, v2)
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
    parser.add_argument("--v2", action="store_true",
                        help="only the takes with rule version 2, the judge reading all six help pages")
    args = parser.parse_args()
    if args.v2:
        main_v2(args.takes)
        return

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


def main_v2(takes: int) -> None:
    case, rule = load_case(), read_rule(v2=True)
    pages = sorted(p.name for p in HELP_DIR.glob("*.md"))
    print(f"The reply under test: {case['source']}")
    print(f"Ticket: {case['ticket']}")
    print(f"Order record: {case['order_record']}")
    print(f"Help pages the judge reads: {', '.join(pages)}")
    print(f"The desk's cited_page field: {case['cited_page']}")
    print(f"Reply: {case['reply']}")
    print()
    print(f"With rule version 2: {rule}")
    with_rule = judge(case, rule, takes, v2=True)
    print()
    counts = {s: sum(t["score"] == s for t in with_rule) for s in ("PASS", "FAIL", "NO SCORE")}
    print(f"With rule version 2: PASS {counts['PASS']} of {len(with_rule)}, FAIL {counts['FAIL']} of {len(with_rule)}"
          + (f", NO SCORE {counts['NO SCORE']}" if counts["NO SCORE"] else ""))

    (ROOT / "runs").mkdir(exist_ok=True)
    (ROOT / "runs" / "judge_takes_v2.json").write_text(json.dumps(
        {"case": case["source"], "rule": rule, "help_pages": pages, "with_rule_v2": with_rule}, indent=2),
        encoding="utf-8")


if __name__ == "__main__":
    main()
