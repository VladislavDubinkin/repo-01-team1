import re
from collections import Counter
from datetime import date
from functools import lru_cache

from .data import requests

WORD = re.compile(r'[A-Za-z]+')
CUTOFF = date(2026, 7, 1)


@lru_cache(maxsize=None)
def vocabulary():
    c = Counter()
    for r in requests():
        if r['day'] < CUTOFF and r['sample_stratum'] == 'client_sample':
            c.update(w.lower() for w in WORD.findall(r['request_text']))
    return c


@lru_cache(maxsize=None)
def frequent():
    return [w for w, n in vocabulary().items() if n >= 20 and len(w) >= 4]


def one_edit(a, b):
    if a == b or abs(len(a) - len(b)) > 1:
        return False
    if len(a) == len(b):
        diff = [i for i in range(len(a)) if a[i] != b[i]]
        return len(diff) == 1 or (len(diff) == 2 and diff[1] == diff[0] + 1 and a[diff[0]] == b[diff[1]] and a[diff[1]] == b[diff[0]])
    short, long_ = (a, b) if len(a) < len(b) else (b, a)
    return any(long_[:i] + long_[i + 1:] == short for i in range(len(long_)))


@lru_cache(maxsize=4096)
def correct(word):
    low = word.lower()
    seen = vocabulary()[low]
    if len(low) < 4:
        return word
    for f in frequent():
        if (f[0] == low[0] or f[-1] == low[-1]) and vocabulary()[f] >= 20 * max(seen, 1) and one_edit(low, f):
            return f
    return word


def fix_typos(text):
    return WORD.sub(lambda m: correct(m.group(0)), text)
