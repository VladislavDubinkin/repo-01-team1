import csv
import json
import random

from krona.data import ROOT, requests

TEST = ROOT / 'test_set'
SEED = 20261203
DRAFT_SAMPLE = 50


def main():
    tickets = {r['ticket_id']: r for r in requests()}
    labels = list(csv.DictReader(open(TEST / 'labels.csv', encoding='utf-8')))
    with open(TEST / 'label_review.csv', 'w', newline='', encoding='utf-8') as f:
        w = csv.writer(f)
        w.writerow(['ticket_id', 'part', 'bundle_on_date', 'client_message', 'fee_question', 'asks', 'second_line', 'other_question',
                    'reviewer', 'agree_y_n', 'corrected_fee_question', 'corrected_asks', 'corrected_second_line', 'corrected_other_question', 'comment'])
        for l in labels:
            r = tickets[l['ticket_id']]
            w.writerow([l['ticket_id'], l['part'], r['client_bundle'], r['request_text'], l['fee_question'], l['asks'],
                        l['second_line'], l['other_question'], '', '', '', '', '', '', ''])

    drafts = [json.loads(x) for x in (ROOT / 'results' / 'test_drafts.jsonl').read_text(encoding='utf-8').splitlines()]
    fee = {l['ticket_id'] for l in labels if l['part'] == 'A' and l['fee_question'] == '1'}
    sample = random.Random(SEED).sample([d for d in drafts if d['ticket_id'] in fee], DRAFT_SAMPLE)
    with open(TEST / 'draft_review.csv', 'w', newline='', encoding='utf-8') as f:
        w = csv.writer(f)
        w.writerow(['ticket_id', 'ticket_date', 'bundle_on_date', 'client_message', 'draft', 'operator_flags',
                    'reviewer', 'wrong_money_statements', 'complete_y_n', 'problem'])
        for d in sample:
            r = tickets[d['ticket_id']]
            flags = ' | '.join(f'{x["kind"]}: {x["text"]}' for x in d['flags'])
            w.writerow([d['ticket_id'], d['day'], d['bundle'], r['request_text'], d['text'], flags, '', '', '', ''])
    print(f'test_set/label_review.csv: {len(labels)} rows · test_set/draft_review.csv: {len(sample)} drafts')


if __name__ == '__main__':
    main()
