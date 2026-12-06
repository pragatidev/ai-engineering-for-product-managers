# Risk and human review plan (Section 8)

## The risks

For each risk: how could it happen in this feature, and which test row checks for it?

| Risk | How it could happen here | The test row that checks it |
|---|---|---|
| Made-up facts | | |
| Private data leaving the building | | |
| Unfair results for some users | | |
| People trusting it too much | | |
| Prompt injection (text that tries to change the rules) | | |
| A tool doing more than it should | | |

## The human review

1. Which actions can't be taken back? (These wait for a person.)
2. Who approves them, and within how long? What happens if nobody answers in time? (A timeout is never a yes.)
3. What does that person see before deciding? (Enough to judge, not just a button.)
4. How many reviews a day can they really do well?
5. What can they do besides "approve"? (reject, change, ask the customer)

## What is logged

- One line per decision: when, what, who decided, and why.
- What must never be logged: passwords, API keys, card numbers.

## When the system is unsure

What does the user see when the system refuses or hands off to a person?
