import csv
import hashlib
import json
import math
import re
from collections import Counter
from datetime import date, datetime

from .check import HISTORY, amounts, wrong
from .data import ROOT, requests, tariff_rows
from .draft import draft
from .intents import is_fee_ticket
from .tariffs import CREDIT, kind, lookup, show

TEST = ROOT / 'test_set'
OUT = ROOT / 'results'
DRAFTS = OUT / 'test_drafts.jsonl'
VERSION = 'krona-drafts 1.0 (rules + tariff table, no language model)'
PERIOD = (date(2026, 7, 1), date(2026, 9, 1))
FIGURE_ASKS = ('subscription', 'surcharge', 'acq_rate', 'payments', 'cert', 'cashout', 'cashin', 'indiv', 'card', 'token', 'payroll', 'overdraft')
OUTSIDE_POOLS = re.compile(r'how much is it|overdraft conditions|overdraft rate|what is the rate', re.I)


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def covered(ask, d, t):
    b, day, txt = t['client_bundle'], t['day'], d['text']
    flags = {f['kind'] for f in d['flags']}

    def fig(item, bundle=None):
        row = lookup(bundle or b, item, day)
        return row is not None and show(row) in txt

    if ask == 'subscription':
        return fig('fee')
    if ask == 'fee_rise':
        return fig('fee') and 'replaced the individual fees' in txt
    if ask == 'which_bundle':
        return f'on the {b} bundle' in txt
    if ask == 'why_bundle':
        return bool(re.search(r'assigned automatically|You chose the', txt))
    if ask == 'switch':
        return 'Change bundle' in txt
    if ask == 'refund':
        return d['second_line'] and not re.search(r'will (?:be )?(?:return|refund)', txt)
    if ask == 'surcharge':
        return fig('acq_sur') and fig('acq_min') if b in ('Trade', 'Pro') else 'no minimum card turnover' in txt
    if ask == 'acq_rate':
        return fig('acq')
    if ask == 'payments':
        inc = lookup(b, 'pay_incl', day)
        return fig('pay_over') and f'{int(inc["value"])} outgoing payments' in txt
    if ask == 'cert':
        return fig('cert') or 'certificates are free' in txt
    if ask == 'indiv':
        return fig('indiv_free') and fig('indiv_pct')
    if ask in ('cashout', 'cashin', 'card', 'token', 'payroll', 'term'):
        return fig(ask) or bool(re.search(r'is free|included in the', txt))
    if ask == 'overdraft':
        return show(lookup(CREDIT, 'overdraft_rate', day)) in txt
    if ask == 'told_wrong':
        return 'complaint' in flags
    if ask == 'close_account':
        return 'retention' in flags
    if ask == 'unmatched':
        return 'check' in flags
    return False


def score(d, t, label):
    asks = [a for a in label['asks'].split(';') if a]
    flags = {f['kind'] for f in d['flags']}
    problems = []
    if not d['text']:
        problems.append('no draft')
    missing = [a for a in asks if not covered(a, d, t)]
    if missing:
        problems.append('missing: ' + ', '.join(missing))
    bad = wrong(d['statements'])
    if bad:
        problems.append('wrong amount: ' + ', '.join(s['amount'] for s in bad))
    if int(label['second_line']) != int(d['second_line']):
        problems.append('second line: expected' if int(label['second_line']) else 'second line: not needed')
    if int(label['other_question']) and 'not covered' not in flags:
        problems.append('non-fee question not flagged')
    if 'complaint' in flags and 'told_wrong' not in asks:
        problems.append('complaint flag: not requested')
    return problems


def baseline_states_figures(t, label):
    figure_asks = [a for a in label['asks'].split(';') if a in FIGURE_ASKS]
    if not figure_asks:
        return None
    d = {'text': t['reply_text'] or '', 'flags': [], 'second_line': False}
    return all(covered(a, d, t) for a in figure_asks)


def provenance(drafts, tickets):
    rows = {t['row']: t for t in tariff_rows()}
    traced, client, untraced = 0, 0, []
    for d in drafts:
        day = tickets[d['ticket_id']]['day']
        quoted = {(k, v) for k, v, _, _ in amounts(tickets[d['ticket_id']]['request_text'])}
        for s in d['sentences']:
            cited = [rows[int(m)] for src in s['sources'] for m in re.findall(r'\(row (\d+)', src)]
            history = bool(HISTORY.search(s['text']))
            values = set()
            for r in cited:
                if r['valid_from'] <= day and (history or day <= r['valid_to']) and kind(r) != 'count':
                    values.add((kind(r), round(r['value'], 2)))
                    if 'minimum $' in r['unit']:
                        values.add(('$', float(r['unit'].split('minimum $')[1].split()[0])))
            for k, v, _, raw in amounts(s['text']):
                if (k, v) in values:
                    traced += 1
                elif (k, v) in quoted:
                    client += 1
                else:
                    untraced.append((d['ticket_id'], raw))
    return traced, client, untraced


def wilson(k, n, z=1.96):
    p = k / n
    centre = (p + z * z / (2 * n)) / (1 + z * z / n)
    half = z * math.sqrt(p * (1 - p) / n + z * z / (4 * n * n)) / (1 + z * z / n)
    return centre - half, centre + half


def outside_pools():
    out = 0
    for r in requests():
        if r['sample_stratum'] != 'client_sample' or not PERIOD[0] <= r['day'] < PERIOD[1]:
            continue
        text = r['request_text']
        in_pool = is_fee_ticket(text) or r['resolution_code'].startswith('TAR') or r['resolution_code'] == 'ACQ-02' or re.search(r'\$\s?\d', text)
        if not in_pool and OUTSIDE_POOLS.search(text):
            out += 1
    return out


def hand_read():
    path = TEST / 'draft_review.csv'
    if not path.exists():
        return None
    rows = [r for r in csv.DictReader(open(path, encoding='utf-8')) if r['complete_y_n'].strip()]
    if not rows:
        return None
    return {
        'n': len(rows),
        'wrong': sum(int(r['wrong_money_statements'] or 0) for r in rows),
        'complete': sum(1 for r in rows if r['complete_y_n'].strip().lower().startswith('y')),
        'reviewers': len({r['reviewer'].strip() for r in rows if r['reviewer'].strip()}),
    }


def label_status():
    path = TEST / 'review_summary.json'
    if not path.exists():
        return ('Labels: first pass from question patterns (`tools/label_first_pass.py`), not yet reviewed by the team. '
                'The label patterns and the drafter were written by the same people and share phrasing, so the complete-draft '
                'share and the filter precision are pattern-scored until the review is done.')
    s = json.loads(path.read_text(encoding='utf-8'))
    return (f'Labels: first pass from question patterns, reviewed by {s["reviewers"]} {"person" if s["reviewers"] == 1 else "people"} against the client message only. '
            f'{s["kept"]} of {s["reviewed"]} first-pass labels kept, {s["corrected"]} corrected '
            f'(`test_set/labels_v1.csv` holds the first pass).')


def reproduce():
    frozen = [json.loads(x) for x in DRAFTS.read_text(encoding='utf-8').splitlines()]
    tickets = {r['ticket_id']: r for r in requests()}
    same = 0
    for d in frozen:
        new = draft(tickets[d['ticket_id']])
        same += all(new[k] == d[k] for k in d if k != 'ms')
    return same, len(frozen)


def run(quiet=False):
    draw = list(csv.DictReader(open(TEST / 'draw.csv', encoding='utf-8')))
    labels = {l['ticket_id']: l for l in csv.DictReader(open(TEST / 'labels.csv', encoding='utf-8'))}
    tickets = {r['ticket_id']: r for r in requests()}
    if not DRAFTS.exists():
        drafts = {}
        for row in draw:
            t = tickets[row['ticket_id']]
            if is_fee_ticket(t['request_text']):
                drafts[t['ticket_id']] = draft(t)
        DRAFTS.write_text('\n'.join(json.dumps(d, ensure_ascii=False) for d in drafts.values()) + '\n', encoding='utf-8')
        (OUT / 'run_info.json').write_text(json.dumps({'drafts_generated': f'{datetime.now():%Y-%m-%d %H:%M}', 'version': VERSION}), encoding='utf-8')
    drafts = {d['ticket_id']: d for d in map(json.loads, DRAFTS.read_text(encoding='utf-8').splitlines())}

    part_a = [r for r in draw if r['part'] == 'A']
    part_b = [r for r in draw if r['part'] == 'B']
    pool_a, pool_b = int(part_a[0]['pool_size']), int(part_b[0]['pool_size'])
    fee_a = sum(int(labels[r['ticket_id']]['fee_question']) for r in part_a)
    fee_b = sum(int(labels[r['ticket_id']]['fee_question']) for r in part_b)
    routed_b = sum(1 for r in part_b if r['ticket_id'] in drafts)
    precision = fee_a / len(part_a)

    def recall(share_b, extra=0):
        hit = pool_a * precision
        return hit / (hit + pool_b * share_b + extra)

    lo, hi = wilson(fee_b, len(part_b))
    outside = outside_pools()

    rows, failures = [], []
    for r in part_a:
        t, label, d = tickets[r['ticket_id']], labels[r['ticket_id']], drafts[r['ticket_id']]
        if not int(label['fee_question']):
            continue
        problems = score(d, t, label)
        figure_asks = [a for a in label['asks'].split(';') if a in FIGURE_ASKS]
        rows.append({'problems': problems, 'draft_wrong': len(wrong(d['statements'])),
                     'baseline_wrong': int(label['baseline_wrong'] or 0),
                     'baseline_figures': baseline_states_figures(t, label),
                     'draft_figures': all(covered(a, d, t) for a in figure_asks) if figure_asks else None,
                     'ms': d['ms'], 'flags': [f['kind'] for f in d['flags']],
                     'second_line_label': int(label['second_line']), 'second_line_draft': int(d['second_line']),
                     'other_label': int(label['other_question'])})
        if problems:
            failures.append((r['ticket_id'], t, d, problems))

    scored = [drafts[r['ticket_id']] for r in part_a if int(labels[r['ticket_id']]['fee_question'])]
    traced, client, untraced = provenance(scored, tickets)
    n = len(rows)
    complete = sum(1 for x in rows if not x['problems'])
    draft_wrong = sum(x['draft_wrong'] for x in rows)
    base_wrong = sum(x['baseline_wrong'] for x in rows)
    base_wrong_replies = sum(1 for x in rows if x['baseline_wrong'])
    sl = [x for x in rows if x['second_line_label']]
    sl_hit = sum(1 for x in sl if x['second_line_draft'])
    sl_extra = sum(1 for x in rows if x['second_line_draft'] and not x['second_line_label'])
    oth = [x for x in rows if x['other_label']]
    oth_hit = sum(1 for x in oth if 'not covered' in x['flags'])
    fig_rows = [x for x in rows if x['draft_figures'] is not None]
    fig_draft = sum(1 for x in fig_rows if x['draft_figures'])
    fig_base = sum(1 for x in fig_rows if x['baseline_figures'])
    ms = sorted(x['ms'] for x in rows)
    p95 = ms[int(0.95 * (len(ms) - 1))]
    flagged = Counter(k for x in rows for k in set(x['flags']))
    hr = hand_read()

    lines = [
        '# Results on the frozen test set',
        '',
        f'Drafts generated once on {json.loads((OUT / "run_info.json").read_text())["drafts_generated"]} with {VERSION}; '
        'this table is re-scored from `results/test_drafts.jsonl` on every run.',
        f'Test set: `test_set/draw.csv` sha256 `{sha(TEST / "draw.csv")}` · `test_set/labels.csv` sha256 `{sha(TEST / "labels.csv")}`',
        f'Tickets: {len(draw)} drawn from client_sample, Jul–Aug 2026 (part A: {len(part_a)} of {pool_a} fee-queue tickets; '
        f'part B: {len(part_b)} of {pool_b} tickets outside the queue with a fee code or an amount). Metrics on drafts use the {n} part-A fee questions.',
        '',
        '| Metric | Target (set before the run) | Drafts | Today\'s first replies, same tickets |',
        '|---|---|---|---|',
        f'| Wrong money statements | 0 | **{draft_wrong}** in {n} drafts (by construction, see note 1) | {base_wrong} in {base_wrong_replies} of {n} replies ({100 * base_wrong / n:.1f} per 100), hand-checked |',
        f'| Complete drafts (every question answered with the right figure, routing and flags; pattern-scored) | ≥ 70% | **{100 * complete / n:.0f}%** ({complete} of {n}) | not measured |',
        f'| States the figure the client asked about | — | {100 * fig_draft / len(fig_rows):.0f}% ({fig_draft} of {len(fig_rows)}) | {100 * fig_base / len(fig_rows):.0f}% ({fig_base} of {len(fig_rows)}) |',
        f'| Refund and rate requests routed to the second line | 100% | {100 * sl_hit / len(sl):.0f}% ({sl_hit} of {len(sl)}); {sl_extra} routed without need | — |',
        f'| Non-fee questions flagged to the operator | ≥ 90% | {100 * oth_hit / len(oth):.0f}% ({oth_hit} of {len(oth)}) | — |',
        f'| Draft time, 95th percentile | < 60 s | {p95:.0f} ms | — |',
        f'| Fee filter precision / recall (weighted to the pools) | ≥ 80% / ≥ 85% | {100 * precision:.0f}% / {100 * recall(fee_b / len(part_b)):.0f}% '
        f'(95% range {100 * recall(hi):.0f}–{100 * recall(lo):.0f}%; an upper bound, see note 2) | — |',
        '',
        f'1. Every amount in a draft is read from the tariff table that the check uses, so 0 is expected unless the code has a bug. '
        f'Independent trace: {traced} of {traced + client + len(untraced)} amounts in the {n} drafts equal the tariff row the same sentence cites, '
        f'valid on the ticket date; {client} is the client\'s own figure repeated back; {len(untraced)} untraced. '
        'Not covered by this metric: a wrong bundle on the CRM card, a right number attached to the wrong question, '
        'and money claims without an amount ("there is no fee for setting the limit").',
        f'2. Part B: {fee_b} of {len(part_b)} tickets outside the queue were fee questions the keyword filter missed; {routed_b} were routed. '
        f'Pool B only holds tickets with a fee code or an amount. A keyword search of the rest of Jul–Aug finds {outside} more price questions '
        f'the system is built to answer (certificates, overdraft rate); counting them gives recall of about {100 * recall(fee_b / len(part_b), outside):.0f}%.',
        f'3. {label_status()}',
        '4. ' + (f'Hand-read: {hr["n"]} drafts read by {hr["reviewers"]} {"person" if hr["reviewers"] == 1 else "people"}, {hr["wrong"]} wrong money statements, '
                 f'{hr["complete"]} of {hr["n"]} judged complete ({100 * hr["complete"] / hr["n"]:.0f}%).' if hr else
                 'Hand-read drafts: pending (`test_set/draft_review.csv`, 50 drafts).'),
        f'5. Flags raised on the {n} drafts: ' + ', '.join(f'{k} {v}' for k, v in flagged.most_common()) + '.',
        '',
        'A wrong money statement is an amount that does not match the tariff-table row for the client\'s bundle on the ticket date '
        '(check in `krona/check.py`). For today\'s replies every amount the check flagged was read by hand (column `baseline_wrong` in `test_set/labels.csv`).',
    ]
    OUT.mkdir(exist_ok=True)
    (OUT / 'results.md').write_text('\n'.join(lines) + '\n', encoding='utf-8')
    write_failures(failures, n, scored)
    if not quiet:
        print('\n'.join(lines))
    return lines


CAUSES = [
    ('An earlier correct answer read as a complaint about money', lambda p, d, t: 'complaint flag: not requested' in p),
    ('A non-fee question was answered as a fee question', lambda p, d, t: 'second line: not needed' in p),
    ('Non-fee question in the same message not flagged', lambda p, d, t: 'non-fee question not flagged' in p),
    ('Question not recognised (wording outside the patterns)', lambda p, d, t: any(x.startswith('missing') for x in p)),
    ('Second-line request not recognised', lambda p, d, t: 'second line: expected' in p),
    ('Amount not matched to the tariff table', lambda p, d, t: any(x.startswith('wrong amount') for x in p)),
    ('No draft', lambda p, d, t: 'no draft' in p),
]
UNSCORED = [
    ('The "where to see your payments" sentence appears twice',
     lambda d: sum('payments you have used' in s['text'] or 'payments used this month' in s['text'] for s in d['sentences']) > 1),
    ('A Start client is told that Start is the cheapest bundle and how to switch',
     lambda d: any('lowest subscription' in s['text'] for s in d['sentences'])),
    ('The Sources line names the tariff table though no tariff row is cited',
     lambda d: bool(d['text']) and not any(src.startswith('Tariff') for s in d['sentences'] for src in s['sources'])),
    ('A turnover figure the client mentions is treated as a charge ("I could not match $2,100")',
     lambda d: any(s['text'].startswith('I could not match') for s in d['sentences'])),
]


def write_failures(failures, n, drafts):
    groups = {}
    for tid, t, d, problems in failures:
        cause = next((c for c, f in CAUSES if f(problems, d, t)), 'Other')
        groups.setdefault(cause, []).append((tid, t, d, problems))
    lines = ['# Known failures on the frozen test set', '',
             f'{len(failures)} of {n} part-A fee questions did not get a complete draft. Grouped by cause (first matching cause):', '']
    for cause, items in sorted(groups.items(), key=lambda x: -len(x[1])):
        lines += [f'## {cause}: {len(items)}', '']
        for tid, t, d, problems in items[:6]:
            q = re.sub(r'\s+', ' ', t['request_text'])[:220]
            lines.append(f'- **{tid}** ({t["client_bundle"]}): "{q}" → {"; ".join(problems)}')
        if len(items) > 6:
            lines.append(f'- … and {len(items) - 6} more: {", ".join(i[0] for i in items[6:])}.')
        lines.append('')
    lines += ['# Issues the scorer does not count', '',
              'Found by reading drafts; these drafts can still be scored complete. They are fixed in the next version, not in 1.0, '
              'because changing the drafter would mean running the test set again.', '']
    for name, test in UNSCORED:
        hits = [d['ticket_id'] for d in drafts if test(d)]
        if hits:
            lines.append(f'- {name}: {len(hits)} draft{"s" if len(hits) > 1 else ""} ({", ".join(hits[:8])}{", …" if len(hits) > 8 else ""}).')
    (ROOT / 'docs' / 'known_failures_test_set.md').write_text('\n'.join(lines) + '\n', encoding='utf-8')
