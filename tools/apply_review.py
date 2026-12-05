import csv
import json
import shutil
import sys

from krona.data import ROOT

TEST = ROOT / 'test_set'
COLUMNS = ('fee_question', 'asks', 'second_line', 'other_question')


def main():
    review = [r for r in csv.DictReader(open(TEST / 'label_review.csv', encoding='utf-8')) if r['agree_y_n'].strip()]
    if not review:
        sys.exit('No reviewed rows in test_set/label_review.csv yet (fill agree_y_n).')
    first = TEST / 'labels_v1.csv'
    if not first.exists():
        shutil.copy(TEST / 'labels.csv', first)
    labels = list(csv.DictReader(open(first, encoding='utf-8')))
    by_id = {r['ticket_id']: r for r in review}
    corrected = []
    for l in labels:
        r = by_id.get(l['ticket_id'])
        if not r or not r['agree_y_n'].strip().lower().startswith('n'):
            continue
        changes = {c: r['corrected_' + c].strip() for c in COLUMNS if r['corrected_' + c].strip()}
        for c, v in changes.items():
            l[c] = '' if v == '-' else v
        if changes:
            corrected.append(l['ticket_id'])
    with open(TEST / 'labels.csv', 'w', newline='', encoding='utf-8') as f:
        w = csv.DictWriter(f, fieldnames=list(labels[0]))
        w.writeheader()
        w.writerows(labels)
    summary = {
        'reviewed': len(review),
        'reviewed_part_a': sum(1 for r in review if r['part'] == 'A'),
        'kept': len(review) - len(corrected),
        'corrected': len(corrected),
        'corrected_ids': corrected,
        'reviewers': len({r['reviewer'].strip() for r in review if r['reviewer'].strip()}),
    }
    (TEST / 'review_summary.json').write_text(json.dumps(summary, indent=1), encoding='utf-8')
    print(f'{summary["reviewed"]} rows reviewed by {summary["reviewers"]} people: {summary["kept"]} kept, {summary["corrected"]} corrected. '
          'Run python3 run.py --no-demo to re-score.')


if __name__ == '__main__':
    main()
