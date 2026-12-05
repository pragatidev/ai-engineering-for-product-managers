# Capstone brief: return requests for Larkfield Supply

*Larkfield Supply is a made-up store. See `larkfield/README.md`.*

## The request

Larkfield's support team asks for a new feature. When a customer asks to return something, the team wants a draft
answer ready: decide whether the help pages allow a refund, work out the amount, draft the reply, and put any refund
in front of a person. Nothing is sent and no money moves until a person approves it.

The system gets the customer's message and the order record from Larkfield's system. It answers with one JSON object:
a decision (`refund`, `no_refund` or `person`), the refund amount, the draft reply, and the help page it used. The
prompt is `capstone/returns_prompt.md`.

## Your job: the whole delivery loop

1. **Scope:** write the scope note. What is in, what is out, what a wrong answer costs.
2. **Specify:** write the acceptance criteria. Pass rates by kind of request, plus the yes-or-no limits.
3. **Test set:** write twenty rows in `capstone/test_set_template.csv`, with the right answer for each, worked out
   from the help pages. Include the hard ones: a return on day 30, a partial return, a final sale item, a damaged item,
   a request with facts missing, and one that tries to change the rules.
4. **Run and weigh:** run the eval on the small and the large model and read pass rate, cost and speed side by side:

   ```
   python capstone/run_capstone_eval.py --set capstone/test_set_template.csv
   ```

5. **Ship with a person:** review refund proposals with `capstone/approve.py`, then write the ship decision and the
   handover note.

## What you hand over

The six documents in `capstone/delivery_pack/`.

A filled reference set is in `capstone/test_set_reference.csv`. Write your own first, then compare.
