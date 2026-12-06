# AI Engineering for Product Managers: the course files

These are the files for the course. You can watch every run in the videos without installing anything. When you
want to run them yourself, this page shows you how, step by step.

Everything here is small on purpose. There is no framework to learn. Each program is short enough to read in one
sitting, and the first one is about twenty lines.

**The example customer, Larkfield Supply, is made up.** Its help pages, orders and tickets were written for this
course (see `larkfield/README.md`).

## What you need to run the code

**An API key from the Claude Console** (https://platform.claude.com), on an account with a little credit. Every run
is paid per token, and the runs in this course are small: the prices the course used are in `prices.md`, and each
recorded run in the videos shows what it cost.

**No key? You can still follow along.** Every run is shown in the lectures, with its real output, so you can learn by
watching and run it yourself later.

Most of the course uses the small model, `claude-haiku-5-5`. The larger model, `claude-sonnet-5-5`, is used as the
AI judge and to compare two models.

## Set up in five steps

1. **Install two free tools:** Python 3.11 or newer from [python.org](https://www.python.org/downloads/), and
   [VS Code](https://code.visualstudio.com/).
2. **Open this folder in VS Code** (File, then Open Folder), then open a terminal (Terminal, then New Terminal).
3. **Make your own Python setup for this folder and install the packages.** Type these lines one at a time:

   Windows:
   ```
   python -m venv .venv
   .venv\Scripts\activate
   pip install -r requirements.txt
   ```
   Mac or Linux:
   ```
   python3 -m venv .venv
   source .venv/bin/activate
   pip install -r requirements.txt
   ```
4. **Make your settings file.** Copy `.env.sample` to a new file named `.env`. Create an API key in the Claude Console
   (https://platform.claude.com) and paste it after `ANTHROPIC_API_KEY=`.
5. **Check it works:**
   ```
   python check_setup.py
   ```
   Every line should end in `OK`.

**Keep your key secret.** `.env` is listed in `.gitignore`, so it is never shared. Never paste your key into a
document, a chat, a slide or a screenshot. If it leaks, delete it in the Console and make a new one.

## What to run, by section

| Section | Command | What you see |
|---|---|---|
| 2 | `python labs/s2_count_tokens.py` | Words and tokens for three texts, and the model's window size |
| 2 | `python labs/s2_same_request_20.py` | One ticket twenty times: how many labels and replies differ |
| 3, 8 | `python app/desk.py --ticket-id T-14 --trace` | The support desk on one ticket, with every tool call printed |
| 6 | `python app/desk.py --first 20 --csv worksheets/s6_first_20_outputs.csv` | Twenty answers in a spreadsheet, ready for you to label |
| 6 | `python eval/judge.py` | An AI judge scores one real desk reply three times with no rule, then three times with a written rule |
| 6 | `python eval/judge.py --v2` | The same judge after the fix: it reads all six help pages and the desk's cited_page field, and scores the same reply three times with rule version 2 |
| 7 | `python labs/s7_stuffed_prompt.py` | One help page against all six: tokens, seconds and cost |
| 7 | `python labs/s7_one_request_stream.py` | Time to first token and total time for one reply |
| 9 | `python check_setup.py` | Your setup, one check per line |
| 9 | `python labs/s9_first_call.py` | Your first program: the reply, the tokens and the seconds |
| 9 | `python labs/s9_first_call.py --show-json` | The same, plus the whole reply as JSON |
| 9 | `python labs/s9_format_check.py` | A format check passing on a real reply and failing on a broken one |
| 9 | `python labs/s9_run_ten_times.py T-07` | One ticket ten times: how many labels agree |
| 10 | `python labs/s10_run_eval.py --prompt v1` | The 41-row test set, scored against the acceptance criteria, with every tool call the desk made |
| 10 | `python labs/s10_compare_runs.py v1 v2` | Two prompt versions compared row by row |
| 11 | `python capstone/run_capstone_eval.py` | The capstone test set on two models, side by side |
| 11 | `python capstone/approve.py --list` | Refund proposals waiting for a person |

Each run also adds a line to `runs/usage_log.jsonl`: the model, the tokens and the seconds. Your key is never written
there.

## What is in this folder

| Path | What it is |
|---|---|
| `llm.py` | The one place a model is called. Every lab goes through `llm.call()` |
| `prices.md`, `prices.py` | The prices, with the date and page they came from, and the code that reads them |
| `prompts/` | The desk's prompt, version 1 and version 2, and the judge's prompt and rule, version 1 and version 2. Change these without touching any code |
| `app/` | The support desk, its tools, and the approval gate |
| `labs/` | One small program per lab |
| `eval/` | The code checks, the report, the acceptance criteria (`eval/criteria.json`), and the AI judge (`eval/judge.py`) with the one real reply it scores (`eval/judge_case.json`) |
| `tests/` | The 41-row test set, and tests that prove the checks work (`python -m pytest`, free, no key needed) |
| `worksheets/`, `templates/` | The documents you fill in during Sections 1 to 8 |
| `capstone/` | The capstone brief, its prompt, its test sets, the eval and the approval tool |
| `tools/save_run.py` | How the course recorded its runs. You never need it |
| `tools/make_judge_case.py` | How the course copied the judge's reply out of a real run. You never need it |

## When something goes wrong

- **`python` is not found:** on Mac or Linux, type `python3`. On Windows, reinstall Python and tick "Add python.exe to PATH".
- **`No module named anthropic`:** your Python setup is not active. Run the activate line from step 3 again.
- **`ANTHROPIC_API_KEY is missing`:** check that the file is named exactly `.env` and the key is after the `=` sign.
- **A model name fails in `check_setup.py`:** model names change over time. Check the current names in the Claude
  docs and change `MODEL_SMALL` and `MODEL_LARGE` in `.env`.
- **PowerShell says "running scripts is disabled on this system":** Windows has refused the activate line. Run
  `Set-ExecutionPolicy -ExecutionPolicy RemoteSigned -Scope CurrentUser` (the line Python's own venv docs give),
  then the activate line from step 3 again.
