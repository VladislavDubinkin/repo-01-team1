# Pilot summary (simulated)

Pilot: 16–20 November 2026, fee queue, day shift, 6 operators (3 hired in 2026), 333 tickets with a draft. Tickets and drafts are real: the held-out Jul–Aug 2026 fee-queue tickets and the prototype's output. Operator actions, handling times, ratings and repeat contacts are simulated from the assumptions below (`pilot/simulate.py`, seed 1116), so the pilot column shows what the assumptions imply, not evidence. The control column is real data for the same tickets.

| Metric | Pilot (simulated) | Control (real) | Same metric on the test set |
|---|---|---|---|
| Wrong money statements in drafts | 0 in 333 | — | 0 in 240 |
| Wrong money statements in sent replies | 2 in 333, all in replies the operator rewrote | — | 5.8 per 100 in today's replies |
| Drafts sent unchanged or lightly edited | 88% (294 of 333) | — | 92% complete drafts (pattern-scored) |
| Outcomes | unchanged 201, light edit 93, heavy edit 32, taken over 7 | — | — |
| Handling time per ticket | 10.9 min (-10.5%) | 12.2 min | — |
| Client wrote again on the same topic within 7 days | 21.0% (-7.2 points) | 28.2% | — |
| Client rating | 4.4 from 87 ratings | 3.8 from 87 ratings | — |
| Operator rating of the tool | 4.0 from 6 operators | — | — |

Repeat contact follows the case definition: the client's next ticket within 7 days has the same `category`. The architecture page used 35.5% (any earlier fee ticket in the last 7 days, Jun–Aug 2026); this summary uses the case definition.

## Assumptions

| What | Kind | Value |
|---|---|---|
| Outcome mix by draft | assumed | clean drafts: 66% sent unchanged, 24% light edit, 7% heavy edit, 3% taken over; drafts with a check flag or a missed question are edited more; no draft means take-over |
| Handling time by outcome | assumed | unchanged −14%, light edit −8%, heavy edit +2%, take-over +10% against the real handling time of the same ticket; set so the total lands near the −9% requirement on the architecture page |
| Repeat contact by outcome | assumed | unchanged ×0.78, light edit ×0.82, heavy edit ×0.95, take-over ×1.0 of the control rate: an answer with the right figure removes about one repeat in five |
| Client ratings by outcome | assumed | distributions in `simulate.py` |
| Share of tickets rated | measured | 24% of fee-queue tickets, Jul–Aug 2026 |
| Wrong money statements in replies the operator rewrote | measured | 5.8 per 100, today's replies on the test set, hand-checked |

## Money, a month at full volume

- **Volume.** 14,300 fee tickets a month: 823 fee tickets in the Jun–Aug 2026 sample × weight 52 ÷ 3 months (architecture page). The Jul–Aug test pool gives 573 × 52 ÷ 2 = 14,898, 4% more, so the figure is on the low side.
- **Minutes.** 12.4 min per fee ticket, Jun–Aug 2026 sample (architecture page); the pilot control measured 12.2.
- **Rate.** $20.70 an operator hour = $191,500 monthly unit cost ÷ 9,242 hours handled (Aug 2026). This is the full cost of an hour, not a wage.
- **Hours freed.** Speed: 14,300 × 12.4 min × 10.5% ÷ 60 = 312 h. Fewer repeats: 14,300 × 7.2 points = 1,031 tickets × 11.1 min ÷ 60 = 191 h. Total 502 h a month, the work of 3.3 operators (154 h handled per operator a month).
- **Value.** 502 h × $20.70 = $10,396; running cost: server $150 + engineer 40 h × $43.75 + quality manager and editors 19 h × $20.70 = $2,293; net $8,102 a month. The build ($28,000, 2 developers × 2 months, assumed) pays back in 3.5 months.
- **Capacity, not cash.** With headcount frozen, freed hours become cash only if they replace hiring or overtime. The unit hired 21 operators in the last 12 months, so 3.3 operators of capacity is a hire the bank does not have to make. Net $8,102 is 4.2% of the monthly unit cost: a contribution to the committee's −20% cost per contact, not the whole of it.
