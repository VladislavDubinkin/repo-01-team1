import argparse
import sys

if sys.version_info < (3, 9):
    sys.exit('Python 3.9 or newer is needed (python3 --version).')
sys.stdout.reconfigure(encoding='utf-8', errors='replace')

from krona import catalogue, evaluate, server


def main():
    p = argparse.ArgumentParser(description='Krona Bank fee-queue draft assistant: results and demo.')
    p.add_argument('--no-demo', action='store_true', help='print the results and stop, without starting the demo page')
    p.add_argument('--port', type=int, default=8000)
    a = p.parse_args()

    rows = catalogue.save()
    status = {}
    for r in rows:
        status[r['status']] = status.get(r['status'], 0) + 1
    print(f'1. Source catalogue: {len(rows)} articles -> ' + ', '.join(f'{k} {v}' for k, v in sorted(status.items(), key=lambda x: -x[1]))
          + '  (results/source_catalogue.csv, results/macro_check.csv)')

    same, total = evaluate.reproduce()
    print(f'2. Drafts on the frozen test set regenerated: {same} of {total} identical to results/test_drafts.jsonl')

    print('3. Results table (results/results.md):\n')
    lines = evaluate.run(quiet=True)
    print('\n'.join(lines[6:15]))
    print('\n   Known failures by cause: docs/known_failures_test_set.md')

    if not a.no_demo:
        print()
        server.serve(a.port)


if __name__ == '__main__':
    main()
