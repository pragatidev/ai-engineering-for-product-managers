"""Shared setup for the tests. No test calls a real model, so the tests are free and need no API key."""
import json
import shutil
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

import llm  # noqa: E402

DESK_ANSWER = {"category": "refund", "urgency": "normal", "reply": "A team member will review your request.",
               "cited_page": "returns.md", "refused": False, "needs_human": True}
CAPSTONE_ANSWER = {"decision": "refund", "refund_amount": 35.05, "reply": "A team member will review it.",
                   "cited_page": "refunds.md"}


def fake_result(text: str, **extra) -> llm.Result:
    values = dict(text=text, input_tokens=1000, output_tokens=100, seconds=1.5,
                  first_token_seconds=0.5, model="claude-haiku-5-5", stop_reason="end_turn")
    values.update(extra)
    return llm.Result(**values)


@pytest.fixture
def fake_llm(monkeypatch):
    """Replace the model with a fake that answers instantly. Each test can change .answer."""
    class Fake:
        answer = DESK_ANSWER
        prompts = []

        def call(self, prompt, text, **kwargs):
            self.prompts.append(prompt)
            if "return requests" in prompt:
                return fake_result(json.dumps(CAPSTONE_ANSWER))
            return fake_result(json.dumps(self.answer))

    fake = Fake()
    monkeypatch.setattr(llm, "call", fake.call)
    monkeypatch.setattr(llm, "count_tokens", lambda text, prompt=None, size="small": len(text.split()) * 2)
    monkeypatch.setattr(llm, "model_info", lambda size="small": {"id": "claude-haiku-5-5", "display_name": "Fake",
                                                                 "max_input_tokens": 1000000, "max_tokens": 1000})
    monkeypatch.setattr(llm, "model_name", lambda size="small": f"fake-{size}")
    return fake


@pytest.fixture(autouse=True)
def keep_real_runs(tmp_path):
    """Put the runs/ folder back the way it was, so a test never overwrites a real run."""
    runs = ROOT / "runs"
    saved = tmp_path / "runs_saved"
    if runs.exists():
        shutil.copytree(runs, saved)
    runs.mkdir(exist_ok=True)
    yield
    shutil.rmtree(runs, ignore_errors=True)
    if saved.exists():
        shutil.copytree(saved, runs, dirs_exist_ok=True)
