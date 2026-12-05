import csv
import random
import re
from datetime import date

from krona.data import ROOT, requests
from krona.intents import is_fee_ticket

SEED = 20261202
PERIOD = (date(2026, 7, 1), date(2026, 9, 1))
SIZE = {'A': 240, 'B': 60}


def fee_code(r):
    return r['resolution_code'].startswith('TAR') or r['resolution_code'] == 'ACQ-02'


def main():
    period = [r for r in requests() if r['sample_stratum'] == 'client_sample' and PERIOD[0] <= r['day'] < PERIOD[1]]
    part_a = [r for r in period if is_fee_ticket(r['request_text'])]
    part_b = [r for r in period if not is_fee_ticket(r['request_text']) and (fee_code(r) or re.search(r'\$\s?\d', r['request_text']))]
    rng = random.Random(SEED)
    rows = [{'ticket_id': r['ticket_id'], 'part': 'A', 'pool_size': len(part_a)} for r in rng.sample(part_a, SIZE['A'])]
    rows += [{'ticket_id': r['ticket_id'], 'part': 'B', 'pool_size': len(part_b)} for r in rng.sample(part_b, SIZE['B'])]
    with open(ROOT / 'test_set' / 'draw.csv', 'w', newline='', encoding='utf-8') as f:
        w = csv.DictWriter(f, fieldnames=['ticket_id', 'part', 'pool_size'])
        w.writeheader()
        w.writerows(rows)
    print(len(part_a), len(part_b), len(rows))


if __name__ == '__main__':
    main()
