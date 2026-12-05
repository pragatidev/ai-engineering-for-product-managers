"""Section 9: check that your setup works. Every line should end in OK.

Run it:  python check_setup.py
It never prints your API key: only whether one is there.
"""
import importlib.metadata
import os
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent
failed = False


def line(text: str, ok: bool, fix: str = "") -> None:
    global failed
    failed = failed or not ok
    print(f"{text:<62} {'OK' if ok else 'FAIL'}")
    if not ok and fix:
        print(f"    How to fix: {fix}")


v = sys.version_info
line(f"Python version {v.major}.{v.minor}.{v.micro} (3.11 or newer)", v >= (3, 11),
     "install Python 3.11 or newer from python.org")

for package in ["anthropic", "python-dotenv"]:
    try:
        line(f"Package {package} {importlib.metadata.version(package)} installed", True)
    except importlib.metadata.PackageNotFoundError:
        line(f"Package {package} installed", False, "run: pip install -r requirements.txt")

needed = ["llm.py", "prices.md", "prompts/triage_v1.md", "larkfield/tickets.csv", "tests/test_set.csv"]
missing = [n for n in needed if not (ROOT / n).exists()]
line(f"Course files found ({len(needed) - len(missing)} of {len(needed)})", not missing,
     "open the course folder itself in VS Code, not a folder above it")

line("Settings file .env found", (ROOT / ".env").exists(), "copy .env.sample to a new file named .env")
if failed:
    sys.exit("\nFix the lines marked FAIL, then run this check again.")

import llm  # noqa: E402  (imported here, after the packages are known to be installed)

route = llm.backend()
line(f"Model route read from .env: {route}", route in ("claude", "local"), "set MODEL_BACKEND to claude or local")
line(f"Small model read from .env: {llm.model_name('small')}", True)
line(f"Large model read from .env: {llm.model_name('large')}", True)
if route == "claude":
    line("API key found in .env (not shown)", bool(os.getenv("ANTHROPIC_API_KEY", "").strip()),
         "paste your key after ANTHROPIC_API_KEY= in .env")

for size in ["small", "large"]:
    try:
        info = llm.model_info(size)
        line(f"{size.capitalize()} model known to the provider: {info['id']}", True)
    except Exception as error:  # a wrong model name or a wrong key ends up here
        line(f"{size.capitalize()} model known to the provider", False, f"{type(error).__name__}: check the name in .env")

try:
    r = llm.call("Reply with the single word: ready", "Are you there?", max_tokens=500)
    line(f"One tiny model call answered: {r.text.strip()[:20]!r} ({r.model})", bool(r.text.strip()))
except Exception as error:
    line("One tiny model call answered", False, f"{type(error).__name__}: check your key and your connection")

print("\nAll checks passed. You're ready." if not failed else "\nFix the lines marked FAIL, then run this check again.")
