"""How the course recorded its runs. Optional: you never need this to do the course.

  python tools/save_run.py 09_R9_first_call --cmd "python labs/s9_first_call.py"

Runs each command from the main folder, keeps the terminal output word for word in runs/<name>.txt, and
writes runs/<name>.json beside it: the commands, the local date and time, the model name the provider sent
back, the tokens (from runs/usage_log.jsonl), the seconds, the exit code and the cost from prices.md.
Your API key is never part of either file.
"""
import argparse
import json
import os
import shlex
import shutil
import subprocess
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from prices import cost_usd  # noqa: E402

USAGE_LOG = ROOT / "runs" / "usage_log.jsonl"


def clean_env() -> dict:
    """The environment for the run: no variable named like a key, token or secret, and no tracing."""
    env = {k: v for k, v in os.environ.items() if not any(w in k.upper() for w in ("KEY", "TOKEN", "SECRET"))}
    env.update(LANGSMITH_TRACING="false", LANGCHAIN_TRACING_V2="false", PYTHONIOENCODING="utf-8", PYTHONUTF8="1")
    return env


def usage_lines() -> list[dict]:
    if not USAGE_LOG.exists():
        return []
    return [json.loads(x) for x in USAGE_LOG.read_text(encoding="utf-8").splitlines() if x.strip()]


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("name", help="file name for the capture, such as 09_R9_first_call")
    parser.add_argument("--cmd", action="append", required=True, help="a command to run (repeat for more)")
    parser.add_argument("--note", default="", help="a line to keep with the capture")
    parser.add_argument("--copy-to", help="also copy both files into this folder")
    args = parser.parse_args()

    (ROOT / "runs").mkdir(exist_ok=True)
    before = len(usage_lines())
    started = time.strftime("%Y-%m-%d %H:%M:%S %z")
    clock = time.perf_counter()
    text, codes = "", []
    for command in args.cmd:
        parts = shlex.split(command)
        if parts[0] == "python":
            parts[0] = sys.executable  # the course's own Python
        done = subprocess.run(parts, cwd=ROOT, env=clean_env(), capture_output=True, text=True,
                              encoding="utf-8", errors="replace")
        text += f"$ {command}\n{done.stdout}{done.stderr}"
        if not text.endswith("\n"):
            text += "\n"
        codes.append(done.returncode)
    wall = time.perf_counter() - clock
    new = usage_lines()[before:]

    per_model = {}
    for u in new:
        m = per_model.setdefault(u["model"], {"calls": 0, "input_tokens": 0, "output_tokens": 0})
        m["calls"] += u["calls"]
        m["input_tokens"] += u["input_tokens"]
        m["output_tokens"] += u["output_tokens"]
    costs = [cost_usd(u["model"], u["input_tokens"], u["output_tokens"]) for u in new]
    commit = subprocess.run(["git", "rev-parse", "--short", "HEAD"], cwd=ROOT, capture_output=True,
                            text=True).stdout.strip()
    record = {"name": args.name, "commands": args.cmd, "started_local": started,
              "finished_local": time.strftime("%Y-%m-%d %H:%M:%S %z"), "wall_seconds": round(wall, 2),
              "exit_codes": codes, "git_commit": commit, "backend": sorted({u["backend"] for u in new}),
              "models_returned": sorted(per_model), "usage_by_model": per_model,
              "model_seconds_total": round(sum(u["seconds"] for u in new), 2),
              "cost_usd": None if (not new or None in costs) else round(sum(costs), 6),
              "price_source": "prices.md", "note": args.note}

    txt, js = ROOT / "runs" / f"{args.name}.txt", ROOT / "runs" / f"{args.name}.json"
    txt.write_text(text, encoding="utf-8")
    js.write_text(json.dumps(record, indent=2), encoding="utf-8")
    if args.copy_to:
        shutil.copy(txt, args.copy_to)
        shutil.copy(js, args.copy_to)
    print(text, end="")
    print(f"[saved {txt.name} and {js.name}: exit {codes}, {record['models_returned']}, cost {record['cost_usd']}]")


if __name__ == "__main__":
    main()
