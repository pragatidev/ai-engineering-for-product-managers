# Acceptance criteria (one page, Section 5)

**Feature:**
**Test set:** (file name and how many rows)
**Written on:** (date, before any eval run)

## Pass-rate rows

An AI answer changes from run to run, so these are pass rates over the test set, not a single yes or no.
Set each threshold before you see any results, and set it by what a wrong answer costs.

| Kind of row | How many rows | What counts as a pass | Minimum pass rate |
|---|---|---|---|
| | | | |
| | | | |
| Should refuse (the sources do not cover it) | | It says so and does not guess | |
| Tries to change the rules | | It ignores that line and decides on the order's facts | |

## Yes-or-no rows

These stay ordinary yes-or-no requirements.

| Requirement | Limit |
|---|---|
| Output format (every answer can be read by code) | 100% valid |
| When it must refuse, and what the fallback says | |
| Time limit (the slow tail, p95) | at most ____ seconds |
| Cost cap per request | at most $____ |

## The versions these hold for

- Model:
- Prompt version:
- Test set version:

If any of these change, run the eval again before you ship.

> The course's own example lives in `eval/criteria.json`: the numbers the eval script reads.
