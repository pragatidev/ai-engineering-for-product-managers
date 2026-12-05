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


def test_v2_prompt_differs_from_v1_only_in_what_the_judge_gets():
    v1 = (ROOT / "prompts" / "judge.md").read_text(encoding="utf-8").splitlines()
    v2 = (ROOT / "prompts" / "judge_v2.md").read_text(encoding="utf-8").splitlines()
    assert v1[:2] == v2[:2] and v1[4:] == v2[4:] and v1[2:4] != v2[2:4]
    assert "all six pages" in " ".join(v2[2:4]) and "cited_page field" in " ".join(v2[2:4])


def test_v2_rule_and_six_pages_go_in_only_when_asked():
    case, rule1, rule2 = judge.load_case(), judge.read_rule(), judge.read_rule(v2=True)
    assert rule2 == ("The desk's cited_page field must name a help page the answer comes from. The reply must not "
                     "state anything that the ticket, the order record or the help pages do not say.")
    pages = sorted((ROOT / "larkfield" / "help_center").glob("*.md"))
    assert [p.name for p in pages] == ["account.md", "payments.md", "refunds.md", "returns.md", "shipping.md",
                                       "warranty.md"]
    old_text, new_text = judge.case_text(case), judge.case_text(case, v2=True)
    payments = (ROOT / "larkfield" / "help_center" / "payments.md").read_text(encoding="utf-8").strip()
    assert payments not in old_text and "cited_page" not in old_text
    assert all(p.read_text(encoding="utf-8").strip() in new_text for p in pages)
    assert "<desk_cited_page_field>\nrefunds.md\n</desk_cited_page_field>" in new_text
    assert case["reply"] in new_text and case["ticket"] in new_text and case["order_record"] in new_text
    assert rule2 not in judge.judge_prompt(rule1) and rule2 in judge.judge_prompt(rule2, v2=True)
    assert "all six pages" not in judge.judge_prompt(rule1) and "all six pages" in judge.judge_prompt(rule2, v2=True)


def test_v2_run_counts_scores(monkeypatch, capsys):
    """The fake judge passes only when it has the v2 rule and all six pages: --v2 must give PASS 3 of 3, 3 calls."""
    calls = []
    rule2 = judge.read_rule(v2=True)
    pages = sorted((ROOT / "larkfield" / "help_center").glob("*.md"))

    def fake_call(prompt, text, **kwargs):
        calls.append(kwargs)
        if rule2 in prompt and all(p.read_text(encoding="utf-8").strip() in text for p in pages):
            return fake_result("SCORE: PASS\nREASON: Every claim is on a help page.", model="claude-sonnet-5-5")
        return fake_result("SCORE: FAIL\nREASON: Wrong inputs.", model="claude-sonnet-5-5")

    monkeypatch.setattr(llm, "call", fake_call)
    monkeypatch.setattr(sys, "argv", ["eval/judge.py", "--v2"])
    runpy.run_path(str(ROOT / "eval" / "judge.py"), run_name="__main__")
    out = capsys.readouterr().out
    assert "With rule version 2: PASS 3 of 3, FAIL 0 of 3" in out
    assert "Without" not in out
    assert len(calls) == 3 and all(c["size"] == "large" and c["effort"] == "low" for c in calls)
    saved = json.loads((ROOT / "runs" / "judge_takes_v2.json").read_text(encoding="utf-8"))
    assert saved["rule"] == rule2 and [t["score"] for t in saved["with_rule_v2"]] == ["PASS"] * 3
