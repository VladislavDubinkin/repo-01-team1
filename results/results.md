# Results on the frozen test set

Drafts generated once on 2026-12-02 02:42 with krona-drafts 1.0 (rules + tariff table, no language model); this table is re-scored from `results/test_drafts.jsonl` on every run.
Test set: `test_set/draw.csv` sha256 `8a9b93f0b58b224caff516a68b576e5dc7224c89b475c1bcfb89ada7c2d6a956` · `test_set/labels.csv` sha256 `d970727e01f9715fa11ad8649b24a6dc9b1a34ed40e590e302b5f71cda54bbad`
Tickets: 300 drawn from client_sample, Jul–Aug 2026 (part A: 240 of 573 fee-queue tickets; part B: 60 of 464 tickets outside the queue with a fee code or an amount). Metrics on drafts use the 240 part-A fee questions.

| Metric | Target (set before the run) | Drafts | Today's first replies, same tickets |
|---|---|---|---|
| Wrong money statements | 0 | **0** in 240 drafts (by construction, see note 1) | 14 in 13 of 240 replies (5.8 per 100), hand-checked |
| Complete drafts (every question answered with the right figure, routing and flags; pattern-scored) | ≥ 70% | **92%** (221 of 240) | not measured |
| States the figure the client asked about | — | 100% (173 of 173) | 35% (61 of 173) |
| Refund and rate requests routed to the second line | 100% | 100% (9 of 9); 1 routed without need | — |
| Non-fee questions flagged to the operator | ≥ 90% | 22% (2 of 9) | — |
| Draft time, 95th percentile | < 60 s | 2 ms | — |
| Fee filter precision / recall (weighted to the pools) | ≥ 80% / ≥ 85% | 100% / 85% (95% range 79–90%; an upper bound, see note 2) | — |

1. Every amount in a draft is read from the tariff table that the check uses, so 0 is expected unless the code has a bug. Independent trace: 479 of 480 amounts in the 240 drafts equal the tariff row the same sentence cites, valid on the ticket date; 1 is the client's own figure repeated back; 0 untraced. Not covered by this metric: a wrong bundle on the CRM card, a right number attached to the wrong question, and money claims without an amount ("there is no fee for setting the limit").
2. Part B: 13 of 60 tickets outside the queue were fee questions the keyword filter missed; 0 were routed. Pool B only holds tickets with a fee code or an amount. A keyword search of the rest of Jul–Aug finds 27 more price questions the system is built to answer (certificates, overdraft rate); counting them gives recall of about 82%.
3. Labels: first pass from question patterns, reviewed by 1 person against the client message only. 294 of 300 first-pass labels kept, 6 corrected (`test_set/labels_v1.csv` holds the first pass).
4. Hand-read: 50 drafts read by 1 person, 0 wrong money statements, 46 of 50 judged complete (92%).
5. Flags raised on the 240 drafts: check 21, complaint 16, second line 10, not verified 9, retention 7, not covered 2.

A wrong money statement is an amount that does not match the tariff-table row for the client's bundle on the ticket date (check in `krona/check.py`). For today's replies every amount the check flagged was read by hand (column `baseline_wrong` in `test_set/labels.csv`).
