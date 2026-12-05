import csv
import re

from krona.data import ROOT, requests
from krona.tariffs import lookup

TEMPLATES = [
    (r'what is "?bundle subscription|description "?\w+ bundle subscription|\$\S+ was taken from the account|so what am i paying|basis for (?:this|the) charge|you still took|monthly fee|^subject: (?:re: )?(?:request: |question about |regarding )?the monthly fee', ['subscription']),
    (r'why did my fee go up|i used to pay \$|my fee went up|quiet month cost nothing|still do not understand why it is \$', ['subscription', 'fee_rise']),
    (r'which bundle am i on|which one do i have|which column is mine|which one is mine|see which bundle the company is on|no tariff section|no such menu|about my bundle|regarding my bundle|^subject: (?:re: )?(?:request: |question about |regarding )?my bundle', ['which_bundle']),
    (r'who decided|how was the bundle chosen|why was our company put|nobody asked me whether|did not sign anything|did not agree to the|never chose this|am i on and why', ['why_bundle']),
    (r'change the bundle|chang\w* the bundle|no such button|from today and not from next month|change bundle" in the new app|change bundle in the new app|want to move from|transfer our company to|switch me to|this month be recalculated|where do i do that', ['switch']),
    (r'please return \$|want the fee of \$\S+ from .* back|refund the \$|refund of \$|refund of the fee', ['refund']),
    (r'there is a minimum|for acquiring on top of the commission|because i sold too little by card|low-?turnover surcharge|now an extra \$|besides the commission there is a debit|acquiring surcharge', ['surcharge']),
    (r'it used to be \d|% in the report|got less than expected|current acquiring commission|acquiring rate changed with the bundles|only part arrived, how much is your commission|acquiring rate be lowered|^subject: (?:re: )?(?:request: |question about |regarding )?the acquiring rate', ['acq_rate']),
    (r'payments are left|limit on the number of payments|fee of \$\S+ for every payment|payments are supposed to be included|then why \$\S+ for the|within the bundle|each carry a commission|went through but with a fee|and was charged \$\S+ on top|fee for payments', ['payments']),
    (r'fee for certificates|certificate.*free on my bundle|free on my bundle.*certificate|certificate of .* how much', ['cert']),
    (r'cash withdrawal fee', ['cashout']),
    (r'cash deposit fee', ['cashin']),
    (r'transfers to individuals', ['indiv']),
    (r'business card fee', ['card']),
    (r'e-?signature token', ['token']),
    (r'commission for a payroll registry', ['payroll']),
    (r'fee for setting an overdraft|overdraft conditions', ['overdraft']),
    (r'was told one number|you wrote that payments are', ['told_wrong']),
    (r'close the account|another bank|closing the account', ['close_account']),
]
SECOND_LINE = re.compile(r'please return \$|want the fee of \$\S+ from .* back|refund the \$|refund of \$|refund of the fee|acquiring rate be lowered')
OTHER = [
    r'export the statement', r"can'?t log in", r'can not create a payment', r'add a second user', r'where are statements',
    r'when will they get it', r'does not accept my password', r'please issue a certificate',
    r'switch back to the old design', r'how do i close the account',
]
CHARGED = re.compile(r'charged \$(\d[\d,.]*)|debits? of \$(\d[\d,.]*)')


def labels(r):
    low = r['request_text'].lower()
    asks = []
    for p, a in TEMPLATES:
        if re.search(p, low, re.M):
            asks += [x for x in a if x not in asks]
    for m in CHARGED.finditer(low):
        v = float((m.group(1) or m.group(2)).rstrip('.').replace(',', ''))
        b = r['client_bundle']
        match = [i for i in ('fee', 'acq_sur', 'pay_over', 'cert', 'cashout', 'token', 'term', 'card', 'ppay') if b and lookup(b, i, r['day']) and lookup(b, i, r['day'])['value'] == v]
        tag = {'fee': 'subscription', 'acq_sur': 'surcharge', 'pay_over': 'payments'}.get(match[0], match[0]) if match else 'unmatched'
        if tag not in asks and not (tag == 'unmatched' and set(asks) & {'cert', 'cashout', 'cashin', 'indiv', 'card', 'told_wrong'}):
            asks.append(tag)
    other = [p for p in OTHER if re.search(p, low)]
    if other == [r'please issue a certificate'] and 'cert' in asks:
        other = []
    return {
        'fee_question': int(bool(set(asks) - {'close_account'}) or ('close_account' in asks and 'tariff' in low)),
        'asks': ';'.join(asks),
        'second_line': int(bool(SECOND_LINE.search(low))),
        'other_question': int(bool(other)),
    }


def main():
    draw = list(csv.DictReader(open(ROOT / 'test_set' / 'draw.csv', encoding='utf-8')))
    tickets = {r['ticket_id']: r for r in requests()}
    out = []
    for d in draw:
        r = tickets[d['ticket_id']]
        out.append({'ticket_id': d['ticket_id'], 'part': d['part'], **labels(r), 'baseline_wrong': '', 'note': ''})
    with open(ROOT / 'test_set' / 'labels_first_pass.csv', 'w', newline='', encoding='utf-8') as f:
        w = csv.DictWriter(f, fieldnames=list(out[0]))
        w.writeheader()
        w.writerows(out)


if __name__ == '__main__':
    main()
