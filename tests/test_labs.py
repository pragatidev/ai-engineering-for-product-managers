"""One test per lab. Each runs the lab with a fake model, so it costs nothing and needs no key."""
import json
import runpy
import sys

import pytest
from conftest import ROOT, fake_result

import llm
from app import approvals
from app.desk import run_desk
from eval.report import percentile
from prices import cost_usd


def run_lab(path: str, monkeypatch, *args: str) -> None:
    monkeypatch.setattr(sys, "argv", [path, *args])
    runpy.run_path(str(ROOT / path), run_name="__main__")


def test_s2_count_tokens(fake_llm, monkeypatch, capsys):
    run_lab("labs/s2_count_tokens.py", monkeypatch)
    out = capsys.readouterr().out
    assert "Context window: 1000000 tokens" in out
    assert "All six help pages" in out and "2.00" in out


def test_s2_same_request_20(fake_llm, monkeypatch, capsys):
    run_lab("labs/s2_same_request_20.py", monkeypatch, "T-27", "4")
    out = capsys.readouterr().out
    assert "Distinct labels: 1 of 4" in out
    assert "Distinct replies: 1 of 4" in out


def test_s7_stuffed_prompt(fake_llm, monkeypatch, capsys):
    run_lab("labs/s7_stuffed_prompt.py", monkeypatch)
    out = capsys.readouterr().out
    # 1000 tokens in and 100 out, priced from prices.md
    assert out.count("cost: $0.000150") == 2


def test_s7_one_request_stream(fake_llm, monkeypatch, capsys):
    run_lab("labs/s7_one_request_stream.py", monkeypatch)
    out = capsys.readouterr().out
    assert "Time to first token: 0.50 seconds" in out
    assert "Total time:          1.50 seconds" in out


def test_s9_first_call_then_format_check(fake_llm, monkeypatch, capsys):
    run_lab("labs/s9_first_call.py", monkeypatch, "--show-json")
    assert "Tokens in: 1000" in capsys.readouterr().out
    run_lab("labs/s9_format_check.py", monkeypatch)
    out = capsys.readouterr().out
    assert "real reply:            PASS" in out
    assert "on purpose: FAIL" in out


def test_s9_run_ten_times(fake_llm, monkeypatch, capsys):
    run_lab("labs/s9_run_ten_times.py", monkeypatch, "T-27")
    assert "10 of 10 runs agree on 'refund'" in capsys.readouterr().out


def test_s10_run_eval(fake_llm, monkeypatch, capsys):
    run_lab("labs/s10_run_eval.py", monkeypatch, "--prompt", "v1", "--size", "testfake")
    out = capsys.readouterr().out
    assert "Acceptance criteria" in out
    saved = json.loads((ROOT / "runs" / "eval_v1_testfake.json").read_text(encoding="utf-8"))
    assert len(saved["rows"]) == 41
    assert all("tool_calls" in r and "checks" in r for r in saved["rows"])
    assert "Pass rate by check" in out


def test_s10_compare_runs():
    sys.path.insert(0, str(ROOT / "labs"))
    from s10_compare_runs import compare
    old = {"rows": [{"row_id": "R01", "passed": True}, {"row_id": "R02", "passed": False}]}
    new = {"rows": [{"row_id": "R01", "passed": False}, {"row_id": "R02", "passed": True}]}
    fixed, broken = compare(old, new)
    assert [r["row_id"] for r in fixed] == ["R02"]
    assert [r["row_id"] for r in broken] == ["R01"]


def test_desk_runs_tools_and_never_queues_in_a_test(monkeypatch):
    def fake_call(prompt, text, run_tool=None, **kwargs):
        looked_up = json.loads(run_tool("lookup_order", {"order_id": "LS-10421"}))
        assert looked_up["items"][0]["price"] == 54.00
        run_tool("propose_refund", {"order_id": "LS-10421", "amount": 47.05, "reason": "unused, within 30 days"})
        return fake_result(json.dumps({"category": "refund", "urgency": "normal", "reply": "We will review it.",
                                       "cited_page": "refunds.md", "refused": False, "needs_human": True}))
    monkeypatch.setattr(llm, "call", fake_call)
    answer, result, proposals = run_desk("Return my skillet, order LS-10421", queue=False)
    assert answer["category"] == "refund"
    assert proposals[0]["proposal_id"] == "(test run: not queued)"


def test_approvals_gate(tmp_path):
    first = approvals.propose("LS-10427", 389.00, "test", "T-31", folder=tmp_path)
    second = approvals.propose("LS-10421", 47.05, "test", "T-01", folder=tmp_path)
    approvals.decide(first["proposal_id"], False, "tester", "rules", folder=tmp_path)
    approvals.decide(second["proposal_id"], True, "tester", folder=tmp_path)
    assert approvals.pending(tmp_path) == []
    assert len(approvals.ledger(tmp_path)) == 1                      # only the approved one
    assert len((tmp_path / "audit.log").read_text(encoding="utf-8").splitlines()) == 2


def test_capstone_eval(fake_llm, monkeypatch, capsys):
    run_lab("capstone/run_capstone_eval.py", monkeypatch)
    out = capsys.readouterr().out
    assert "Side by side" in out and "cost per 1,000 requests" in out


def test_prices_and_percentile():
    assert cost_usd("claude-haiku-5-5", 100_000, 0) == pytest.approx(0.01)   # 0.10 per million tokens
    assert cost_usd("claude-haiku-5-5", 200_000, 0) == pytest.approx(0.10)   # over 100,000: 0.50 per million
    assert cost_usd("claude-sonnet-5-5", 0, 1_000_000) == pytest.approx(10.00)
    assert cost_usd("a-model-not-in-prices-md", 1000, 1000) is None
    assert percentile([1, 2, 3, 4, 5, 6, 7, 8, 9, 10], 95) == 10
    assert percentile([1, 2, 3, 4, 5, 6, 7, 8, 9, 10], 50) == 5
