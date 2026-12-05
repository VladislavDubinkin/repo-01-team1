# Test set

- `draw.csv`: the 300 tickets, drawn once by `python3 -m tools.draw_test_set` (seed 20261202). Do not redraw.
- `labels.csv`: the labels the results are scored against.
- `label_review.csv`: the same labels with the client message and empty review columns, for the team review.
- `draft_review.csv`: 50 drafts drawn at random (seed 20261203) for a hand read.
- `labels_v1.csv`: the pattern first pass, kept by `tools.apply_review` before it wrote the reviewed `labels.csv`.
- `review_summary.json`: written by `tools.apply_review` (rows reviewed, kept, corrected).
- `label_review_second_reviewer.csv`: a second reviewer's blind check of 30 rows drawn at random (seed 20261205; 24 part A, 6 part B). 30 of 30 agree with the first reviewer.
- `decision_log.csv`: how each review row was decided (one by one or as part of a batch) and the reviewer's exact answer.

## How to review the labels

Do the label review before you look at any draft, and judge from the client message only.

1. Open `label_review.csv` in Excel or Google Sheets. Split the rows between reviewers. Every part-A row (240) needs a review; part B (60) is a bonus.
2. In each row, fill in `reviewer` with your name and `agree_y_n` with `y` or `n`.
3. If you disagree, write the right value in the matching `corrected_…` column and leave the others empty. To remove all asks, write `-`.
4. Run `python3 -m tools.apply_review`. It writes `labels.csv` (the first pass is kept in `labels_v1.csv`) and a summary.
5. Run `python3 run.py --no-demo`. The table is re-scored from the frozen drafts; nothing is generated again.

### Label columns

- `fee_question`: 1 if the client asks about a fee, a charge, a bundle or a rate. A message that only threatens to close the account counts only if it complains about the tariffs.
- `second_line`: 1 if the client asks for money back or for an individual acquiring rate. The first line cannot decide either.
- `other_question`: 1 if the message also asks for something that is not about fees (statements, log-in, access, payment status, the app design). The operator must answer it.
- `asks`: every fee question in the message, separated by `;`.

| Code | The client asks… | A complete answer gives |
|---|---|---|
| subscription | what the monthly charge is | the bundle subscription |
| fee_rise | why the fee went up, or about the old maintenance fee | the subscription, and that bundles replaced individual fees |
| which_bundle | which bundle the company is on, or where to see it | the bundle name and where to see it |
| why_bundle | why or how this bundle was chosen | the assignment rule, or that the client chose it |
| switch | how to change the bundle, or whether this month is recalculated | the path, and that the change applies from next month |
| refund | for money back | a hand-over to the second line, with no promise |
| surcharge | about the low-turnover surcharge | the surcharge and the minimum turnover, or that the bundle has no minimum |
| acq_rate | about the acquiring rate | the rate of the bundle |
| payments | about included payments or the per-payment fee | how many payments are included, and the fee above that |
| cert, cashout, cashin, indiv, card, token, payroll, term, overdraft | the price of that item | that price for the bundle on the ticket date |
| told_wrong | says an earlier answer about money was wrong | a complaint registered for the quality manager |
| close_account | threatens to close the account or leave | a retention flag for the operator |
| unmatched | about a charged amount that matches no fee of the bundle | a flag for the operator to check the charged-fees list |

## How to read the drafts

Do this after the label review.

1. Open `draft_review.csv`. For each draft, fill in `reviewer`.
2. `wrong_money_statements`: count every amount that is wrong for this client's bundle on the ticket date. Check it against `data/tariffs.csv`.
3. `complete_y_n`: `y` if an operator could send the draft unchanged or after light edits, and nothing in it is wrong or misleading.
4. `problem`: one line on what is wrong.

The results table picks up the counts on the next run.
