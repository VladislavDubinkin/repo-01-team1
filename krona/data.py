import csv
import gzip
import re
from datetime import date, datetime
from functools import lru_cache
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
DATA = ROOT / 'data'
TEST_CLIENT = 'C000001'
BUNDLES = ('Start', 'Business', 'Trade', 'Pro')


def read_csv(path):
    opener = gzip.open if str(path).endswith('.gz') else open
    with opener(path, 'rt', encoding='utf-8', newline='') as f:
        return list(csv.DictReader(f))


def parse_date(s):
    s = (s or '').strip()
    for fmt in ('%Y-%m-%d', '%d.%m.%Y'):
        try:
            return datetime.strptime(s, fmt).date()
        except ValueError:
            pass
    return None


def parse_datetime(s):
    s = (s or '').strip()
    for fmt in ('%Y-%m-%d %H:%M', '%d.%m.%Y %H:%M'):
        try:
            return datetime.strptime(s, fmt)
        except ValueError:
            pass
    return None


def _num(s):
    try:
        return float((s or '').strip().replace(',', '.'))
    except ValueError:
        return None


def _rating(s):
    v = _num(s)
    return int(v) if v is not None and 1 <= v <= 5 else None


def _minutes(s):
    v = _num(s)
    return v if v is not None and 0 <= v < 99999 else None


def _label(s):
    return re.sub(r'\s+', ' ', (s or '').strip()).lower()


@lru_cache(maxsize=None)
def requests():
    seen, out = set(), []
    for r in read_csv(DATA / 'requests.csv.gz'):
        if r['ticket_id'] in seen or r['client_id'] == TEST_CLIENT:
            continue
        if r['request_text'].startswith('Subject: Automatic reply'):
            continue
        seen.add(r['ticket_id'])
        r['created'] = parse_datetime(r['created_at'])
        r['day'] = r['created'].date()
        r['channel'] = _label(r['channel']).replace('-', '')
        r['category'] = _label(r['category']).capitalize()
        r['resolution_code'] = r['resolution_code'].strip().upper()
        r['client_segment'] = _label(r['client_segment'])
        r['client_bundle'] = r['client_bundle'].strip()
        r['rating'] = _rating(r['rating'])
        r['first_response_min'] = _minutes(r['first_response_min'])
        r['handling_min'] = _minutes(r['handling_min'])
        out.append(r)
    out.sort(key=lambda r: (r['created'], r['ticket_id']))
    return out


@lru_cache(maxsize=None)
def clients():
    out = {}
    for c in read_csv(DATA / 'clients.csv'):
        c['segment'] = _label(c['segment'])
        for k in ('acquiring', 'payroll_project', 'credit'):
            c[k] = c[k].strip() == '1'
        out[c['client_id']] = c
    return out


@lru_cache(maxsize=None)
def knowledge_base():
    out = {}
    for a in read_csv(DATA / 'knowledge_base.csv'):
        a['title'] = a['title'].strip()
        a['body'] = a['body'].strip()
        a['updated'] = parse_date(a['last_updated'])
        out.setdefault(a['article_id'], a)
    return out


@lru_cache(maxsize=None)
def macros():
    out = {}
    for m in read_csv(DATA / 'macros.csv'):
        m['created'] = parse_date(m['created'])
        m['retired'] = parse_date(m['retired'])
        out[m['macro_id']] = m
    return out


@lru_cache(maxsize=None)
def tariff_rows():
    out = []
    for i, t in enumerate(read_csv(DATA / 'tariffs.csv'), start=2):
        t['row'] = i
        t['value'] = float(t['value'])
        t['valid_from'] = parse_date(t['valid_from'])
        t['valid_to'] = parse_date(t['valid_to']) or date.max
        out.append(t)
    return out
