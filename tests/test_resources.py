"""The lecture 4.3 resources and the 6.4 tool record are copied from the course files by code. Free, no key."""
import json
import shutil
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from app import desk  # noqa: E402
from tools import make_43_pack, show_tool_record  # noqa: E402


def part2(pack: str) -> str:
    return pack.split("PART 2: THE TEN TICKETS", 1)[1]


def test_the_43_files_on_disk_match_the_course_files():
    assert make_43_pack.stale_files() == [], "run: python tools/make_43_pack.py"


def test_the_pack_holds_the_prompt_with_all_six_pages_and_ten_tickets_without_answers():
    pack = make_43_pack.PACK.read_text(encoding="utf-8")
    assert "{help_pages}" not in pack
    assert desk.system_prompt("v1").strip() in pack
    pages = sorted(desk.HELP_DIR.glob("*.md"))
    assert len(pages) == 6
    for page in pages:
        assert page.read_text(encoding="utf-8").strip() in pack
    tickets = desk.load_tickets()
    blocks = part2(pack).strip().split("\n\n")[1:]  # the first block is the heading's closing line
    assert [b.splitlines() for b in blocks] == [[t["ticket_id"], t["ticket"]] for t in tickets[:10]]
    assert "T-11" not in part2(pack)  # each block above is the id and the ticket text, nothing else


def test_the_answer_key_holds_both_answer_columns_for_the_same_ten():
    key = make_43_pack.KEY.read_text(encoding="utf-8").splitlines()
    rows = [line.split() for line in key[key.index("ticket_id  true_label        urgency") + 1:]]
    assert rows == [[t["ticket_id"], t["true_label"], t["urgency"]] for t in desk.load_tickets()[:10]]


def test_a_changed_help_page_makes_the_pack_out_of_date(tmp_path, monkeypatch, capsys):
    pages = tmp_path / "help_center"
    shutil.copytree(desk.HELP_DIR, pages)
    refunds = pages / "refunds.md"
    refunds.write_text(refunds.read_text(encoding="utf-8") + "\nA new line nobody copied.\n", encoding="utf-8")
    monkeypatch.setattr(desk, "HELP_DIR", pages)
    assert make_43_pack.stale_files() == ["resources/4.3_feasibility_pack.md"]
    monkeypatch.setattr(sys, "argv", ["make_43_pack.py", "--check"])
    with pytest.raises(SystemExit) as stop:
        make_43_pack.main()
    assert stop.value.code == 1
    assert "Out of date: resources/4.3_feasibility_pack.md" in capsys.readouterr().out


def test_a_changed_ticket_answer_makes_the_key_out_of_date(monkeypatch):
    real = desk.load_tickets()
    changed = [dict(t) for t in real]
    changed[0]["urgency"] = "low" if changed[0]["urgency"] != "low" else "high"
    monkeypatch.setattr(desk, "load_tickets", lambda: changed)
    assert make_43_pack.stale_files() == ["resources/4.3_answer_key.md"]


def test_the_tool_record_is_copied_from_the_run_file():
    reason = "A made-up reason for this test."
    run = {"prompt": "v9", "model": "fake-small", "rows": [{
        "row_id": "R29", "kind": "ambiguous", "passed": True, "reasons": [], "checks": {"ledger": True},
        "valid_format": True,
        "answer": {"category": "refund", "urgency": "high", "reply": "A made-up reply.", "cited_page": "refunds.md",
                   "refused": False, "needs_human": True},
        "tool_calls": [{"name": "lookup_order", "input": {"order_id": "LS-10426"}},
                       {"name": "propose_refund", "input": {"order_id": "LS-10426", "amount": 41.95,
                                                            "reason": reason}}]}]}
    run_file = ROOT / "runs" / "eval_test_fake.json"  # runs/ is put back after every test
    run_file.write_text(json.dumps(run), encoding="utf-8")
    text = show_tool_record.record(run_file, "R29")
    assert "prompt v9, model fake-small, 1 rows" in text
    assert "Ticket: The box was wet when it arrived, one jar is chipped" in text  # from tests/test_set.csv
    assert "  1. lookup_order(LS-10426)\n  2. propose_refund(LS-10426, 41.95)\n     reason: " + reason in text
    assert "Reply: A made-up reply." in text
    assert "  ledger: PASS" in text and "row passed: True   reasons: none" in text


def test_the_tool_record_stops_when_the_run_file_is_missing(monkeypatch):
    monkeypatch.setattr(sys, "argv", ["show_tool_record.py", "--run", "runs/not_there.json"])
    with pytest.raises(SystemExit) as stop:
        show_tool_record.main()
    assert "is not there" in str(stop.value.code)
