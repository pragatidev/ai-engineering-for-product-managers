"""Tests for eval/judge.py on a fake model: no call, no cost, no key."""
import json
import runpy
import sys

from conftest import ROOT, fake_result

import llm
from app import tools
from eval import judge


def test_parse_verdict_known_answers():
    assert judge.parse_verdict("SCORE: FAIL\nREASON: It says one card payment.") == ("FAIL", "It says one card payment.")
    assert judge.parse_verdict("**SCORE:** pass\n**REASON:** Fine.") == ("PASS", "Fine.")
    assert judge.parse_verdict("I think it is fine.")[0] == "NO SCORE"


def test_prompt_has_the_rule_only_when_asked():
    rule = judge.read_rule()
    assert "must not state anything" in rule
    assert rule not in judge.judge_prompt(None)
    assert "{rule}" not in judge.judge_prompt(None)
    assert rule in judge.judge_prompt(rule)


def test_case_is_the_real_row_with_its_order_record_and_page():
    case = judge.load_case()
    assert case["row_id"] == "R29"
    assert "our records show one card payment for this order" in case["reply"]
    assert case["order_record"] == tools.lookup_order("LS-10426")
    text = judge.case_text(case)
    assert case["reply"] in text and case["ticket"] in text
    assert (ROOT / "larkfield" / "help_center" / case["cited_page"]).read_text(encoding="utf-8").strip() in text


def test_judge_run_counts_scores(monkeypatch, capsys):
    """The fake judge passes the reply with no rule and fails it with the rule: the summary must say so."""
    calls = []

    def fake_call(prompt, text, **kwargs):
        calls.append(kwargs)
        if "Judge the reply by this rule" in prompt:
            return fake_result("SCORE: FAIL\nREASON: The record does not say how many payments.",
                               model="claude-sonnet-5-5")
        return fake_result("SCORE: PASS\nREASON: Helpful and polite.", model="claude-sonnet-5-5")

    monkeypatch.setattr(llm, "call", fake_call)
    monkeypatch.setattr(sys, "argv", ["eval/judge.py", "--takes", "3"])
    runpy.run_path(str(ROOT / "eval" / "judge.py"), run_name="__main__")
    out = capsys.readouterr().out
    assert "Without the rule: PASS 3 of 3, FAIL 0 of 3" in out
    assert "With the rule: PASS 0 of 3, FAIL 3 of 3" in out
    assert len(calls) == 6 and all(c["size"] == "large" and c["effort"] == "low" for c in calls)
    saved = json.loads((ROOT / "runs" / "judge_takes.json").read_text(encoding="utf-8"))
    assert [t["score"] for t in saved["with_rule"]] == ["FAIL"] * 3
