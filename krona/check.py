import re

from .data import BUNDLES
from .data import tariff_rows
from .tariffs import CREDIT, kind, money_values

AMOUNT = re.compile(r'\$\s?(\d[\d,]*(?:\.\d+)?)|(\d+(?:[.,]\d+)?)\s?%')
BUNDLE = re.compile(r'\b(Start|Trade|Pro)\b|\bBusiness\b(?! (?:card|Desktop|account))')
NONFEE = re.compile(r'test sale|a day for|limits?:|hangs at|turnover (?:is )?above|of average monthly turnover|version \d', re.I)
HISTORY = re.compile(r'changed from|until \d|applied until|before \d', re.I)
SENTENCE = re.compile(r'(?<=[.!?])\s+(?=[A-Z(\[“"])|\n+')

FAMILIES = {
    'acq_sur': (r'surcharge', ['acq_sur']),
    'acq_min': (r'card turnover|turnover|pays off from', ['acq_min']),
    'token': (r'e-signature(?: certificate| token)?|\btoken', ['token']),
    'cert': (r'certificates?|reference letters?', ['cert']),
    'acq': (r'acquiring|card sales?|merchant', ['acq', 'acq_min', 'acq_sur']),
    'cashout': (r'withdraw\w*', ['cashout']),
    'cashin': (r'deposits?', ['cashin']),
    'ppay': (r'paper', ['ppay']),
    'indiv': (r'private persons|individuals', ['indiv_free', 'indiv_pct']),
    'payroll': (r'payroll|registr\w+|salar\w+', ['payroll']),
    'term': (r'terminals?', ['term']),
    'card': (r'business cards?|per card', ['card']),
    'sms': (r'notifications?|\bsms\b', ['sms']),
    'pay': (r'payments?|payment orders?', ['pay_over']),
    'fee': (r'subscription|\bpays\b|monthly fee|bundle fee|maintenance', ['fee']),
    'overdraft': (r'overdraft|interest', ['overdraft_rate']),
}
FAMILY = re.compile('|'.join(f'(?P<{k}>{p})' for k, (p, _) in FAMILIES.items()), re.I)


def sentences(text):
    return [s.strip() for s in SENTENCE.split(text or '') if s.strip()]


def amounts(text):
    out = []
    for m in AMOUNT.finditer(text or ''):
        if m.group(1):
            out.append(('$', round(float(m.group(1).replace(',', '')), 2), m.start(), m.group(0)))
        else:
            out.append(('%', round(float(m.group(2).replace(',', '.')), 2), m.start(), m.group(0)))
    return out


def bundle_before(sentence, pos):
    names = [m.group(0) for m in BUNDLE.finditer(sentence[:pos])]
    return names[-1] if names else None


def family_before(sentence, pos):
    start = max(sentence.rfind('; ', 0, pos), sentence.rfind(', ', 0, pos), sentence.rfind('(', 0, pos)) + 1
    found = [m.lastgroup for m in FAMILY.finditer(sentence[start:pos])]
    return found[-1] if found else None


def clause(sentence, pos):
    start = max(sentence.rfind('; ', 0, pos), sentence.rfind(', ', 0, pos)) + 1
    ends = [i for i in (sentence.find('; ', pos), sentence.find(', ', pos)) if i != -1]
    return sentence[start:min(ends) if ends else len(sentence)]


def family_values(family, bundle, day, history=False):
    tariff = CREDIT if family == 'overdraft' else bundle
    rows = [t for t in tariff_rows() if t['tariff'] == tariff and t['valid_from'] <= day and (history or day <= t['valid_to'])]
    vals = set()
    for row in rows:
        if row['fee_item'] in FAMILIES[family][1] and kind(row) != 'count':
            vals.add((kind(row), round(row['value'], 2)))
            if 'minimum $' in row['unit']:
                vals.add(('$', float(row['unit'].split('minimum $')[1].split()[0])))
    return vals


def judge(k, v, family, bundle, day, history=False):
    if family == 'overdraft' or (family and bundle):
        return (k, v) in family_values(family, bundle, day, history)
    return (k, v) in money_values({bundle, CREDIT}, day)


def audit(text, day, bundle, client_text='', default_family=None):
    quoted = {(k, v) for k, v, _, _ in amounts(client_text)}
    out = []
    for s in sentences(text):
        for k, v, pos, raw in amounts(s):
            if NONFEE.search(clause(s, pos)):
                continue
            b = bundle_before(s, pos) or bundle
            fam = family_before(s, pos) or default_family
            if judge(k, v, fam, b, day, bool(HISTORY.search(s))):
                status = 'ok'
            elif (k, v) in quoted:
                status = 'client'
            elif b is None and fam != 'overdraft':
                status = 'no bundle'
            else:
                status = 'wrong' if fam else 'not in tariff'
            out.append({'sentence': s, 'amount': raw.strip(), 'bundle': b, 'item': fam, 'status': status})
    return out


def wrong(statements):
    return [s for s in statements if s['status'] in ('wrong', 'not in tariff', 'no bundle')]


def named_bundles(text):
    found = {m.group(0) for m in BUNDLE.finditer(text or '')}
    return [b for b in BUNDLES if b in found]
