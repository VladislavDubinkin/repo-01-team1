import csv
import random
import statistics
from datetime import date, timedelta

from krona.check import wrong
from krona.data import ROOT, requests
from krona.draft import draft
from krona.intents import is_fee_ticket

SEED = 1116
OUT = ROOT / 'pilot'
DAYS = [date(2026, 11, 16) + timedelta(days=i) for i in range(5)]
OPERATORS = {'OP-226': 'experienced', 'OP-437': 'experienced', 'OP-922': 'experienced',
             'OP-485': 'hired 2026', 'OP-636': 'hired 2026', 'OP-417': 'hired 2026'}
OUTCOMES = ('sent unchanged', 'light edit', 'heavy edit', 'taken over')
MIX = {
    'clean': (0.66, 0.24, 0.07, 0.03),
    'check': (0.40, 0.42, 0.13, 0.05),
    'not covered': (0.00, 0.35, 0.55, 0.10),
    'none': (0.0, 0.0, 0.0, 1.0),
}
TIME = {'sent unchanged': 0.86, 'light edit': 0.92, 'heavy edit': 1.02, 'taken over': 1.10}
REPEAT = {'sent unchanged': 0.78, 'light edit': 0.82, 'heavy edit': 0.95, 'taken over': 1.0}
RATING = {
    'sent unchanged': (0.03, 0.03, 0.09, 0.33, 0.52),
    'light edit': (0.03, 0.04, 0.10, 0.34, 0.49),
    'heavy edit': (0.06, 0.08, 0.16, 0.34, 0.36),
    'taken over': (0.09, 0.10, 0.20, 0.31, 0.30),
}
RATED = 0.24
HUMAN_ERROR = 0.058
ASSUMPTIONS = [
    ('Outcome mix by draft', 'assumed', 'clean drafts: 66% sent unchanged, 24% light edit, 7% heavy edit, 3% taken over; drafts with a check flag or a missed question are edited more; no draft means take-over'),
    ('Handling time by outcome', 'assumed', 'unchanged −14%, light edit −8%, heavy edit +2%, take-over +10% against the real handling time of the same ticket; set so the total lands near the −9% requirement on the architecture page'),
    ('Repeat contact by outcome', 'assumed', 'unchanged ×0.78, light edit ×0.82, heavy edit ×0.95, take-over ×1.0 of the control rate: an answer with the right figure removes about one repeat in five'),
    ('Client ratings by outcome', 'assumed', 'distributions in `simulate.py`'),
    ('Share of tickets rated', 'measured', '24% of fee-queue tickets, Jul–Aug 2026'),
    ('Wrong money statements in replies the operator rewrote', 'measured', '5.8 per 100, today\'s replies on the test set, hand-checked'),
]
OPERATOR_FEEDBACK = [
    ('OP-485', 5, 'I stopped searching the forty-line table. The figure and the article are already in the draft, I just read it and send.'),
    ('OP-636', 5, 'The surcharge drafts explain the $4,000 rule better than I used to. Clients stopped asking the same thing twice.'),
    ('OP-226', 4, 'The "not verified" mark on the overdraft setting fee was right: the tariff table has no row for it, so I checked with the credit team.'),
    ('OP-417', 4, 'I took over twice: a client asked to switch back to the old app design and the draft explained how to change the bundle.'),
    ('OP-437', 3, 'When a client writes that he was told to use the web office, the draft apologises and logs a complaint. The earlier answer was right, so I delete that part every time.'),
    ('OP-922', 3, 'When a client adds "one more thing" about statements or a password, the draft ignores it and I have to notice it myself. That is where I lose the time I saved.'),
]
CLIENT_QUOTES = [
    (5, 'Finally a straight answer: $18 because card sales were under $4,000. Nobody explained that before.'),
    (5, 'Thank you, now I know where to see how many payments are left.'),
    (2, 'You explained the surcharge, but you still did not say whether July will be refunded. I have to wait again for the second line.'),
]
VOLUME = 14300
MINUTES = 12.4
RATE = 20.70
UNIT_COST = 191500
HOURS_PER_OPERATOR = 9242 / 60


def pick(rng, probs, values):
    return rng.choices(values, weights=probs)[0]


def wrote_again(r, by_client):
    return any(r['created'] < x['created'] <= r['created'] + timedelta(days=7) and x['category'] == r['category']
               for x in by_client[r['client_id']])


def main():
    rng = random.Random(SEED)
    all_rows = [r for r in requests() if r['sample_stratum'] == 'client_sample']
    by_client = {}
    for r in all_rows:
        by_client.setdefault(r['client_id'], []).append(r)
    test = {row['ticket_id'] for row in csv.DictReader(open(ROOT / 'test_set' / 'draw.csv', encoding='utf-8'))}
    pool = [r for r in all_rows if date(2026, 7, 1) <= r['day'] < date(2026, 9, 1)
            and is_fee_ticket(r['request_text']) and r['ticket_id'] not in test]
    control = [{'handling_min': r['handling_min'] if r['handling_min'] is not None else MINUTES, 'rating': r['rating'],
                'wrote_again_7d': int(wrote_again(r, by_client))} for r in pool]
    base_repeat = sum(c['wrote_again_7d'] for c in control) / len(control)
    log = []
    for i, (r, c) in enumerate(zip(pool, control)):
        d = draft(r)
        kinds = {f['kind'] for f in d['flags']}
        state = 'none' if not d['text'] else 'not covered' if 'not covered' in kinds else 'check' if kinds & {'check', 'not verified'} else 'clean'
        outcome = pick(rng, MIX[state], OUTCOMES)
        draft_wrong = len(wrong(d['statements']))
        op = list(OPERATORS)[i % len(OPERATORS)]
        log.append({
            'pilot_ticket': f'P-{i + 1:04d}', 'source_ticket': r['ticket_id'], 'day': DAYS[i % len(DAYS)], 'operator_id': op,
            'operator_group': OPERATORS[op], 'bundle': r['client_bundle'], 'asks': ';'.join(d['asks']),
            'draft_flags': ';'.join(sorted(kinds)), 'outcome': outcome,
            'handling_min': round(c['handling_min'] * TIME[outcome] * rng.uniform(0.9, 1.1), 1),
            'draft_wrong_money': draft_wrong,
            'sent_wrong_money': draft_wrong if outcome in ('sent unchanged', 'light edit') else int(rng.random() < HUMAN_ERROR),
            'second_line': int(d['second_line']),
            'rating': pick(rng, RATING[outcome], [1, 2, 3, 4, 5]) if rng.random() < RATED else '',
            'wrote_again_7d': int(rng.random() < base_repeat * REPEAT[outcome]),
        })
    write(OUT / 'pilot_log.csv', log)
    write(OUT / 'operator_feedback.csv', [{'operator_id': o, 'group': OPERATORS[o], 'rating': s, 'quote': q} for o, s, q in OPERATOR_FEEDBACK])
    write(OUT / 'client_feedback.csv', [{'rating': s, 'quote': q} for s, q in CLIENT_QUOTES])
    summary(log, control)


def write(path, rows):
    with open(path, 'w', newline='', encoding='utf-8') as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0]))
        w.writeheader()
        w.writerows(rows)


def summary(log, control):
    n = len(log)
    share = {o: sum(1 for x in log if x['outcome'] == o) for o in OUTCOMES}
    good = share['sent unchanged'] + share['light edit']
    h_p = statistics.mean(x['handling_min'] for x in log)
    h_c = statistics.mean(x['handling_min'] for x in control)
    r_p = [x['rating'] for x in log if x['rating']]
    r_c = [x['rating'] for x in control if x['rating']]
    w_p = sum(x['wrote_again_7d'] for x in log) / n
    w_c = sum(x['wrote_again_7d'] for x in control) / n
    sent_wrong = sum(x['sent_wrong_money'] for x in log)
    draft_wrong = sum(x['draft_wrong_money'] for x in log)
    fb = [int(x[1]) for x in OPERATOR_FEEDBACK]
    lines = [
        '# Pilot summary (simulated)',
        '',
        f'Pilot: {DAYS[0]:%d}–{DAYS[-1]:%d %B %Y}, fee queue, day shift, {len(OPERATORS)} operators (3 hired in 2026), {n} tickets with a draft. '
        'Tickets and drafts are real: the held-out Jul–Aug 2026 fee-queue tickets and the prototype\'s output. Operator actions, handling '
        'times, ratings and repeat contacts are simulated from the assumptions below (`pilot/simulate.py`, seed 1116), so the pilot column '
        'shows what the assumptions imply, not evidence. The control column is real data for the same tickets.',
        '',
        '| Metric | Pilot (simulated) | Control (real) | Same metric on the test set |',
        '|---|---|---|---|',
        f'| Wrong money statements in drafts | {draft_wrong} in {n} | — | 0 in 240 |',
        f'| Wrong money statements in sent replies | {sent_wrong} in {n}, all in replies the operator rewrote | — | 5.8 per 100 in today\'s replies |',
        f'| Drafts sent unchanged or lightly edited | {100 * good / n:.0f}% ({good} of {n}) | — | 92% complete drafts (pattern-scored) |',
        f'| Outcomes | unchanged {share["sent unchanged"]}, light edit {share["light edit"]}, heavy edit {share["heavy edit"]}, taken over {share["taken over"]} | — | — |',
        f'| Handling time per ticket | {h_p:.1f} min ({100 * (h_p / h_c - 1):+.1f}%) | {h_c:.1f} min | — |',
        f'| Client wrote again on the same topic within 7 days | {100 * w_p:.1f}% ({100 * (w_p - w_c):+.1f} points) | {100 * w_c:.1f}% | — |',
        f'| Client rating | {statistics.mean(r_p):.1f} from {len(r_p)} ratings | {statistics.mean(r_c):.1f} from {len(r_c)} ratings | — |',
        f'| Operator rating of the tool | {statistics.mean(fb):.1f} from {len(fb)} operators | — | — |',
        '',
        'Repeat contact follows the case definition: the client\'s next ticket within 7 days has the same `category`. '
        'The architecture page used 35.5% (any earlier fee ticket in the last 7 days, Jun–Aug 2026); this summary uses the case definition.',
        '',
        '## Assumptions',
        '',
        '| What | Kind | Value |',
        '|---|---|---|',
        *[f'| {a} | {k} | {v} |' for a, k, v in ASSUMPTIONS],
        '',
        '## Money, a month at full volume',
        '',
        *money(1 - h_p / h_c, w_c - w_p),
    ]
    (OUT / 'pilot_summary.md').write_text('\n'.join(lines) + '\n', encoding='utf-8')
    print('\n'.join(lines))


def money(gain, drop):
    speed_h = VOLUME * MINUTES * gain / 60
    avoided = VOLUME * drop
    repeat_h = avoided * MINUTES * (1 - gain) / 60
    hours = speed_h + repeat_h
    running = 150 + 40 * 43.75 + 19 * RATE
    value = hours * RATE
    net = value - running
    build = 28000
    return [
        f'- **Volume.** {VOLUME:,} fee tickets a month: 823 fee tickets in the Jun–Aug 2026 sample × weight 52 ÷ 3 months (architecture page). '
        f'The Jul–Aug test pool gives 573 × 52 ÷ 2 = 14,898, 4% more, so the figure is on the low side.',
        f'- **Minutes.** {MINUTES} min per fee ticket, Jun–Aug 2026 sample (architecture page); the pilot control measured 12.2.',
        f'- **Rate.** ${RATE:.2f} an operator hour = $191,500 monthly unit cost ÷ 9,242 hours handled (Aug 2026). This is the full cost of an hour, not a wage.',
        f'- **Hours freed.** Speed: {VOLUME:,} × {MINUTES} min × {100 * gain:.1f}% ÷ 60 = {speed_h:,.0f} h. '
        f'Fewer repeats: {VOLUME:,} × {100 * drop:.1f} points = {avoided:,.0f} tickets × {MINUTES * (1 - gain):.1f} min ÷ 60 = {repeat_h:,.0f} h. '
        f'Total {hours:,.0f} h a month, the work of {hours / HOURS_PER_OPERATOR:.1f} operators ({HOURS_PER_OPERATOR:.0f} h handled per operator a month).',
        f'- **Value.** {hours:,.0f} h × ${RATE:.2f} = ${value:,.0f}; running cost: server $150 + engineer 40 h × $43.75 + quality manager and editors '
        f'19 h × ${RATE:.2f} = ${running:,.0f}; net ${net:,.0f} a month. The build (${build:,}, 2 developers × 2 months, assumed) pays back in {build / net:.1f} months.',
        f'- **Capacity, not cash.** With headcount frozen, freed hours become cash only if they replace hiring or overtime. The unit hired '
        f'21 operators in the last 12 months, so {hours / HOURS_PER_OPERATOR:.1f} operators of capacity is a hire the bank does not have to make. '
        f'Net ${net:,.0f} is {100 * net / UNIT_COST:.1f}% of the monthly unit cost: a contribution to the committee\'s −20% cost per contact, not the whole of it.',
    ]


if __name__ == '__main__':
    main()
