import csv
import re
from datetime import date

from .check import audit, named_bundles, sentences
from .data import BUNDLES, ROOT, knowledge_base, macros

CHECK_DAY = date(2026, 9, 1)
CREDIT_WORDS = re.compile(r'overdraft|loan|guarantee|merchant advance', re.I)
OUT = ROOT / 'results' / 'source_catalogue.csv'


def classify(article):
    body = article['body']
    if not body or body.lower() == 'nan':
        return 'none', 'empty', []
    bundles = named_bundles(body)
    default = bundles[0] if len(bundles) == 1 else None
    stated = audit(body, CHECK_DAY, default, default_family='overdraft' if 'overdraft' in article['title'].lower() else None)
    if bundles or 'bundle' in body.lower():
        scheme = 'bundle'
    elif CREDIT_WORDS.search(article['title'] + ' ' + body):
        scheme = 'credit'
    elif stated:
        scheme = 'individual fees'
    else:
        scheme = 'no amounts'
    if scheme == 'individual fees':
        return scheme, 'old scheme', []
    bad = [s for s in stated if s['status'] != 'ok']
    if not bad:
        return scheme, 'current', []
    if any(s['status'] == 'wrong' for s in bad):
        return scheme, 'contradicts tariff table', bad
    return scheme, 'not in tariff table', bad


def build():
    rows = []
    for a in knowledge_base().values():
        scheme, status, bad = classify(a)
        rows.append({
            'article_id': a['article_id'],
            'title': a['title'],
            'article_type': a['article_type'],
            'last_updated': a['updated'],
            'scheme': scheme,
            'status': status,
            'citable': status == 'current',
            'problem': '; '.join(f'{b["amount"]} ({b["bundle"] or "no bundle"}) in: {b["sentence"][:90]}' for b in bad),
            'sentences': len(sentences(a['body'])),
        })
    rows.sort(key=lambda r: (not r['citable'], r['status'], r['article_id']))
    return rows


def macro_report(catalogue):
    status = {r['article_id']: r['status'] for r in catalogue}
    out = []
    for m in macros().values():
        body = m['body'].replace('[bundle fee]', '')
        wrong_for = []
        for b in BUNDLES:
            bad = sorted({s['amount'] for s in audit(body, CHECK_DAY, b) if s['status'] != 'ok'})
            if bad:
                wrong_for.append(f'{b}: {", ".join(bad)}')
        out.append({
            'macro_id': m['macro_id'],
            'title': m['title'],
            'active': m['retired'] is None,
            'linked_article': m['kb_article_id'],
            'article_status': status.get(m['kb_article_id'], ''),
            'wrong_amounts_by_bundle': '; '.join(wrong_for),
        })
    return out


def citable():
    return {r['article_id'] for r in load() if r['citable'] in (True, 'True')}


def load():
    if not OUT.exists():
        save()
    with open(OUT, encoding='utf-8') as f:
        return list(csv.DictReader(f))


def save():
    rows = build()
    OUT.parent.mkdir(exist_ok=True)
    with open(OUT, 'w', encoding='utf-8', newline='') as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0]))
        w.writeheader()
        w.writerows(rows)
    macro_rows = macro_report(rows)
    with open(OUT.with_name('macro_check.csv'), 'w', encoding='utf-8', newline='') as f:
        w = csv.DictWriter(f, fieldnames=list(macro_rows[0]))
        w.writeheader()
        w.writerows(macro_rows)
    return rows
