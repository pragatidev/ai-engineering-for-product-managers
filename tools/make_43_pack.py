"""How the course made the two lecture 4.3 resources. Optional: you never need this to do the course.

  python tools/make_43_pack.py           writes both files
  python tools/make_43_pack.py --check   says whether both files still match the course files

resources/4.3_feasibility_pack.md is prompt version 1 with the six help pages put in exactly as the desk
puts them in, then tickets T-01 to T-10 from larkfield/tickets.csv in file order, without their answers.
resources/4.3_answer_key.md holds the answers (true_label and urgency) for the same ten tickets.
Both are built from the real files, so they can't drift from what the desk uses.
"""
import argparse
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from app import desk  # noqa: E402

PACK = ROOT / "resources" / "4.3_feasibility_pack.md"
KEY = ROOT / "resources" / "4.3_answer_key.md"
COUNT = 10
LINE = "=" * 60


def first_tickets() -> list[dict]:
    tickets = desk.load_tickets()[:COUNT]
    wanted = [f"T-{n:02d}" for n in range(1, COUNT + 1)]
    found = [t["ticket_id"] for t in tickets]
    if found != wanted:
        raise SystemExit(f"Expected {wanted[0]} to {wanted[-1]} first in larkfield/tickets.csv, found {found}")
    return tickets


def build_pack() -> str:
    parts = [
        "Lecture 4.3: the feasibility pack",
        "",
        "Part 1 is the prompt the course's support desk uses (version 1), with the shop's six help pages",
        "already filled in. Part 2 is the first ten customer tickets from the course, in order. The shop,",
        "Larkfield Supply, and its tickets are made up for the course. The answers are in a separate file,",
        "4.3_answer_key.md, so you can try first and check after.",
        "",
        "For each ticket: open a new chat, paste all of Part 1, then paste one ticket under it.",
        "",
        LINE,
        "PART 1: THE PROMPT (copy everything down to the next line of = signs)",
        LINE,
        desk.system_prompt("v1").strip(),
        LINE,
        f"PART 2: THE TEN TICKETS (T-01 to T-{COUNT:02d}, one per chat)",
        LINE,
    ]
    for t in first_tickets():
        parts += ["", t["ticket_id"], t["ticket"]]
    return "\n".join(parts) + "\n"


def build_key() -> str:
    parts = [
        "Lecture 4.3: the answer key",
        "",
        "The answers for the ten tickets in 4.3_feasibility_pack.md, copied from the course's ticket file",
        "(larkfield/tickets.csv). true_label is the category the desk should give; urgency is the urgency.",
        "",
        "ticket_id  true_label        urgency",
    ]
    for t in first_tickets():
        parts.append(f"{t['ticket_id']:<10} {t['true_label']:<17} {t['urgency']}")
    return "\n".join(parts) + "\n"


def stale_files() -> list[str]:
    """The resource files that don't match what the course files build now."""
    out = []
    for path, text in ((PACK, build_pack()), (KEY, build_key())):
        if not path.exists() or path.read_text(encoding="utf-8") != text:
            out.append(path.relative_to(ROOT).as_posix())
    return out


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--check", action="store_true", help="only check; write nothing")
    args = parser.parse_args()
    if args.check:
        stale = stale_files()
        print("Out of date: " + ", ".join(stale) if stale else "Both 4.3 files match the course files.")
        raise SystemExit(1 if stale else 0)
    PACK.parent.mkdir(exist_ok=True)
    for path, text in ((PACK, build_pack()), (KEY, build_key())):
        path.write_text(text, encoding="utf-8", newline="\n")
        print(f"Saved {path.relative_to(ROOT).as_posix()}")


if __name__ == "__main__":
    main()
