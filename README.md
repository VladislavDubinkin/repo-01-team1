# repo-01-team1 · Krona Bank fee queue: sourced reply drafts

Case 01, team 1. A prototype that drafts the first reply to a client's question about fees. Every amount in a draft comes from the bank's tariff table for the client's bundle on the ticket date, and every sentence names its source. The operator reads the draft and sends it, edits it or takes over. Nothing reaches a client without a person.

## Run it

One command, from this folder:

```
python3 run.py
```

On Windows use `py run.py`. You need Python 3.9 or newer and nothing else: the code uses only the standard library, so there is no `pip install` and no API key. Tested on Python 3.9, 3.11, 3.12, 3.13 and 3.14.

The command does four things:

1. Builds the source catalogue: all 411 knowledge-base articles, each marked citable or not. Output: `results/source_catalogue.csv` and `results/macro_check.csv`.
2. Regenerates the drafts for the frozen test set and checks that they are identical to `results/test_drafts.jsonl`.
3. Prints the results table and writes it to `results/results.md`. Known failures go to `docs/known_failures_test_set.md`.
4. Opens the demo page at http://127.0.0.1:8000. Stop it with Ctrl+C.

To print the results without the demo, run `python3 run.py --no-demo`. If port 8000 is busy, add `--port 8001`. Always run from this folder.

Other commands, also from this folder (the `-m` form is needed so Python finds the `krona` package):

| Command | What it does |
|---|---|
| `python3 -m tools.draw_test_set` | Shows how the test set was drawn (seed 20261202). It rewrites `test_set/draw.csv` with the same list |
| `python3 -m tools.label_first_pass` | Writes the pattern first pass of the labels to `test_set/labels_first_pass.csv` |
| `python3 -m tools.make_review_sheets` | Writes `test_set/label_review.csv` and `test_set/draft_review.csv` for the team review |
| `python3 -m tools.apply_review` | Applies the reviewed labels to `test_set/labels.csv`; then `python3 run.py --no-demo` re-scores |
| `python3 -m pilot.simulate` | Rebuilds the simulated pilot files |

## Results on the frozen test set

| Metric | Target (set before the run) | Drafts | Today's first replies, same tickets |
|---|---|---|---|
| Wrong money statements | 0 | **0** in 240 drafts, by construction (see below) | 14 in 13 of 240 replies (5.8 per 100), hand-checked |
| Complete drafts (every question answered with the right figure, routing and flags; pattern-scored) | ≥ 70% | **92%** (221 of 240); hand-checked: 92% (46 of 50) | not measured |
| States the figure the client asked about | — | 100% (173 of 173) | 35% (61 of 173) |
| Refund and rate requests routed to the second line | 100% | 100% (9 of 9); 1 routed without need | — |
| Non-fee questions flagged to the operator | ≥ 90% | **22%** (2 of 9) | — |
| Draft time, 95th percentile | < 60 s | 2 ms | — |
| Fee filter precision / recall (weighted to the pools) | ≥ 80% / ≥ 85% | 100% / 85% (95% range 79–90%; an upper bound) | — |

How to read the table:

- **Wrong money statements: 0 by construction.** Every amount in a draft is read from the same tariff table the check uses, so 0 is expected unless the code has a bug. An independent trace confirms it: 479 of the 480 amounts in the drafts equal the tariff row that the same sentence cites, valid on the ticket date. The last one is the client's own figure repeated back. What this metric does not cover: a wrong bundle on the CRM card, a right number attached to the wrong question, and money claims without an amount ("there is no fee for setting the limit"). A hand read of 50 drafts (`test_set/draft_review.csv`, one reviewer) found **0 wrong money statements in 50**. The reviewer also accepted the overdraft sentence "there is no fee for setting the limit", which the draft already marks "not verified".
- **Complete drafts are scored by patterns.** The scorer looks for the expected figure and phrase for each labelled question and counts missed routing and flags. It does not penalise extra or repeated content; the issues it misses are listed under known failures. The hand read of the same 50 drafts gives 46 of 50 complete (92%). The 4 incomplete drafts are 2 false complaints (CMP-01 after a correct earlier answer), 1 Start client told to switch to a cheaper bundle, and 1 second question that was neither answered nor flagged.
- **Labels were reviewed by hand.** One team member reviewed all 300 first-pass labels: 294 kept, 6 corrected (see the test set section). A second team member re-checked a random 30 blind: 30 of 30 agree. Re-scoring with the reviewed labels left the complete-draft share at 221 of 240. The reviewers are on the team that wrote the drafter, so the labels are not fully independent of it.
- **Recall is an upper bound.** Pool B holds only tickets with a fee code or an amount. A keyword search of the rest of July–August finds 27 more price questions the system is built to answer (certificates, overdraft rate). Counting them gives recall of about 82%, below the target.

One target was missed outright: non-fee questions added to the same message ("One more thing: how do I export the statement?") were flagged in only 2 of 9 cases. All failures are listed below.

## The test set

The test set was drawn once and frozen, and the system ran on it once.

- **Source.** `client_sample` tickets from July–August 2026, after cleaning (duplicates, the test client C000001 and auto-replies removed).
- **Part A.** 240 tickets drawn at random from the 573 tickets the fee filter sends to the fee queue. The draft metrics use this part.
- **Part B.** 60 tickets drawn at random from the 464 tickets outside the queue that have a fee resolution code or an amount in the text. This part measures what the filter misses.
- **How the draw was done.** `python3 -m tools.draw_test_set`, seed 20261202. The list is in `test_set/draw.csv`.
- **Labels.** `test_set/labels.csv`, with these columns:
  - whether the ticket is a fee question;
  - the questions in it;
  - whether it needs the second line;
  - whether it has a non-fee question;
  - the count of wrong money statements in the reply the bank actually sent. This column is hand-checked: every amount the check flagged was read, and 4 flags were rejected as comparisons or the client's own figures.

  The other four columns started as a pattern first pass (`tools/label_first_pass.py`) and were then reviewed by hand, row by row. The label patterns and the drafter share phrasing because the same people wrote both, which is why the review was done.
  - **Review.** One reviewer read all 300 tickets (`test_set/label_review.csv`): 294 first-pass labels kept, 6 corrected, all in part A and all in the list of questions. Four tickets lose "fee went up" because the client's own figures show that the fee went down ("I used to pay $9, now $5"). Two gain "why am I on this bundle" because "nobody asked me" was misspelled and the pattern missed it. All 60 part-B labels were kept, so the fee-filter precision and recall do not change.
  - **Second reviewer.** A second team member re-checked 30 rows drawn at random (seed 20261205; 24 part A, 6 part B) without seeing the first reviewer's answers (`test_set/label_review_second_reviewer.csv`): 30 of 30 agree on all four label columns, including the one corrected row in the sample.
  - **Audit trail.** The answers were entered into the sheets with an assistant, and every value is a reviewer's own decision. `test_set/decision_log.csv` records how each row was decided (one by one or as part of a batch) and the reviewer's exact words.
  - `python3 -m tools.apply_review` writes the corrections into `labels.csv`, and `results/results.md` is re-scored from it. `test_set/README.md` explains the steps and the label codes.
- **Freezing.**
  - The drafts were generated once, on 2 December 2026, with version 1.0 of the code, and stored in `results/test_drafts.jsonl`. `run.py` regenerates them and checks that they are identical.
  - The table is re-scored from that file, so label corrections change the score without running the system again.
  - The drafter has not been changed since. The fixes listed below go into version 1.1, which will not be scored on this test set.
  - Full hashes of `draw.csv` and `labels.csv` are in `results/results.md`.
- **Tuning data.** The patterns were tuned on 1,460 fee-queue tickets from January–June 2026, which come after the tariff revision of 1 January 2026. No test ticket was used for tuning.
- **Strata not used.** The complaint and bot strata are not part of the probability sample (data README), so they are not in any metric. One bot ticket appears in the demo as an example.

## Known failures, by cause

19 of the 240 part-A fee questions did not get a complete draft. The full list is in `docs/known_failures_test_set.md`.

| Cause | Test-set cases | Example | Fix planned for 1.1 |
|---|---|---|---|
| An earlier correct answer read as a complaint about money | 9 | "I asked to change the bundle, was told 'in the web office'" fired the complaint pattern. The draft apologises for a wrong answer and asks the operator to log a CMP-01 complaint, though the earlier answer was right and not about money | Treat "was told" as a complaint only next to an amount or a fee word |
| A non-fee request written as a statement, not a question, is not flagged | 6 (7 of 9 such requests in total) | "One more thing: how to export the statement…" | Treat "one more thing", "also", "while I am here" and "and a separate question" as the start of a second question |
| Wording outside the patterns | 3 | "Refund the $39, I never chose this tariff" was not read as "why am I on this bundle". In 2 cases the label came from a subject line ("my bundle"); the label review kept these labels, so they stay failures | Add the phrasing |
| A non-fee question read as a fee question | 1 | "Can I switch back to the old design?" matched "switch" (bundle change) and "back" (refund), so the draft explained bundle changes and escalated a refund | Phrase-level patterns and a list of app-design phrases |

Issues the scorer does not count, found by reading drafts (these drafts can still score as complete):

- The "where to see your payments" sentence appears twice: 5 drafts.
- A Start client is told that Start is the cheapest bundle and how to switch: 2 drafts.
- The Sources line names the tariff table though no tariff row is cited: 15 drafts.
- A turnover figure the client mentions is treated as a charge: "my card sales last month were about $2,100" gives "I could not match $2,100 to a fee". No wrong amount is stated, but the sentence is useless: 1 draft. The fix is to read only the amounts that follow a charge verb.

Other known limits, by design:

- **Card turnover.** There is no transaction data, so a draft cannot confirm that turnover was below the minimum. The draft flags this for the operator.
- **Loan rates.** These are not in the tariff table, so loan articles are not citable. The overdraft setting fee has no row either, so that sentence is marked "not verified".
- **Pro assignment rule.** It rests on a turnover threshold ($80,000) that is in the migration letter (KB-8678) but not in the tariff table, so the sentence is marked "not verified". The catalogue lists KB-8678 as current, because the money check skips that threshold as a turnover limit rather than a fee. The flag text in 1.0 wrongly calls the letter "not a citable source".
- **Amounts the client wrote.** The money check skips them. A reply that repeats a client's wrong figure would pass, so the operator still reads the draft.
- **Tickets before 1 August 2025.** Individual fees applied then, so these tickets are out of scope.

## What the data changed in our design

The architecture page let drafts cite any article updated after 1 August 2025. The data shows that this rule fails:

- 27 of the 61 articles that describe the old individual fees were edited after that date.
- Two Trade articles (KB-7528, KB-8772) still say the low-turnover surcharge is $15, though it has been $18 since 1 January 2026.

The catalogue now classifies each article by what it describes and checks every amount it states against the tariff table. The result:

| Status | Articles | Citable |
|---|---|---|
| Current | 339 | yes |
| Old individual fees | 61 | no |
| Contradicts the tariff table | 3 | no |
| States amounts that are not in the tariff table (loans) | 5 | no |
| Empty body | 3 | no |

Three macros in today's active list state amounts that are wrong for some bundles: M-109, M-110 and M-111. Details are in `results/macro_check.csv`.

## Pilot (simulated)

`python3 -m pilot.simulate` writes `pilot/pilot_summary.md`, `pilot/pilot_log.csv`, `pilot/operator_feedback.csv` and `pilot/client_feedback.csv`.

- **Setup.** One week, 16–20 November 2026, six operators, three of them hired in 2026.
- **Tickets.** 333 fee-queue tickets from July–August 2026 that are not in the test set.
- **What is real and what is simulated.** The tickets and the drafts are real: the prototype's actual output. Operator actions, handling times, ratings and repeat contacts are simulated from stated assumptions. The pilot column therefore shows what those assumptions imply, not evidence; every assumption is listed in `pilot/pilot_summary.md`. The control column is real data for the same tickets.

| Metric | Pilot (simulated) | Control (real) | Same metric on the test set |
|---|---|---|---|
| Wrong money statements in drafts | 0 in 333 | — | 0 in 240 |
| Wrong money statements in sent replies | 2 in 333, both in replies the operator rewrote | — | 5.8 per 100 in today's replies |
| Drafts sent unchanged or lightly edited | 88% | — | 92% complete drafts (pattern-scored); 92% hand-checked on 50 |
| Handling time per ticket | 10.9 min (−10.5%) | 12.2 min | — |
| Client wrote again on the same topic within 7 days (case definition: same `category`) | 21.0% (−7.2 points) | 28.2% | — |
| Client rating | 4.4 | 3.8 | — |

Money, at the architecture page's 14,300 fee tickets a month:

- The pilot effects free 502 operator hours a month, the work of 3.3 operators.
- At $20.70 an hour, the full unit cost of an operator hour, that is worth $10,396. After a running cost of $2,293, the net is $8,102 a month. The derivation is in `pilot/pilot_summary.md`.
- With headcount frozen, this is capacity, not cash, unless it replaces hiring. The unit hired 21 operators in the last 12 months.
- The net is 4.2% of the monthly unit cost: a contribution to the committee's −20% cost per contact, not the whole of it.

## Versions and stand-ins

| Part | Here | In production |
|---|---|---|
| Draft writer | `krona-drafts 1.0`: rules over the tariff table and approved sentences. The course gives no model API, so this stands in for the language model of design B. The checks around it are the ones the model would get | A language model behind the same catalogue, money check and flags |
| Ticketing system | `data/requests.csv.gz` and the local demo page | The bank's ticketing system |
| CRM card | `data/clients.csv`; the bundle comes from `client_bundle` on the ticket date | CRM lookup |
| Knowledge base | `data/knowledge_base.csv` (411-article slice) | Full knowledge base, catalogued nightly |
| Tariff document | `data/tariffs.csv` | The product team's tariff table |
| Second line, quality manager | A flag and a log line; nothing is sent | Ticket routing |
| Pilot data and feedback | Simulated, as described above | A live pilot |
| Python | 3.9–3.14, standard library only; output forced to UTF-8 so Windows consoles do not fail | — |
| Data pack | Synthetic Krona Bank pack, 2024-09-01 to 2026-08-31; `requests.csv.gz` sha256 cefd63e37aa1c117… | — |

## Keys and secrets

The prototype calls no outside service, so it needs no API key. `.gitignore` still excludes `.env` and key files, and the archive was checked before submission.

## Layout

```
run.py                     one command: catalogue, reproduce drafts, results, demo
krona/data.py              loading and cleaning of the data pack
krona/tariffs.py           tariff lookup by bundle, item and date
krona/catalogue.py         source catalogue of the knowledge base and the macro check
krona/check.py             money check: every amount against the tariff row
krona/intents.py           fee filter, question detection, non-fee questions
krona/typos.py             typo correction learned from client_sample tickets before July 2026
krona/draft.py             the draft writer
krona/evaluate.py          scoring on the frozen test set
krona/server.py, web/      demo page: queue, client card, draft, send / edit / take over, log
test_set/                  draw.csv, labels.csv, filled review sheets, decision log, second-reviewer check
results/                   results.md, test_drafts.jsonl, source_catalogue.csv, macro_check.csv
pilot/                     simulated pilot and feedback
docs/                      known failures
tools/                     test-set draw, first-pass labels, review sheets and applying the review
data/                      the case data pack, unchanged
```
