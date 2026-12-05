import csv
import json
import webbrowser
from datetime import date, datetime
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from urllib.parse import parse_qs, urlparse

from .check import audit
from .data import ROOT, clients, requests
from .draft import draft

DEMO = [
    ('T8033363', 'Typical', 'The question the vendor chatbot answered with the old $6 fee'),
    ('T4567210', 'Hard', 'Seasonal seller: $18 surcharge, turnover we cannot see'),
    ('T6110789', 'Hard', 'Refund demand, "I did not agree", threat to leave'),
    ('T7051444', 'Hard', 'Overdraft setting fee: no row in the tariff table'),
    ('T9011528', 'Failure', '"Switch back to the old design" read as a bundle switch'),
    ('T5094731', 'Failure', 'Second question about statements not flagged'),
]
LIVE_CLIENTS = {'C786086': 'Retail shop, Trade, acquiring', 'C583265': 'Service agency, Start', 'C697301': 'Logistics firm, Pro'}
LIVE_DAY = date(2026, 8, 31)
LOG = ROOT / 'results' / 'demo_log.csv'
FIELDS = ['time', 'ticket_id', 'action', 'draft_flags', 'money_check', 'reply']


def tickets():
    if not hasattr(tickets, 'cache'):
        tickets.cache = {r['ticket_id']: r for r in requests()}
    return tickets.cache


def card(t):
    c = clients().get(t['client_id'], {})
    return {
        'client_id': t['client_id'], 'segment': c.get('segment', ''), 'legal_form': c.get('legal_form', ''),
        'bundle_on_date': t.get('client_bundle', ''), 'assigned': f'{c.get("bundle_assigned", "")} ({c.get("assigned_how", "")})',
        'acquiring': c.get('acquiring', False), 'payroll': c.get('payroll_project', False), 'day': str(t['day']),
    }


def payload(t, live=False):
    d = draft(t)
    return {'ticket': {'ticket_id': t['ticket_id'], 'text': t['request_text'], 'channel': t.get('channel', 'chat'),
                       'reply_today': '' if live else t.get('reply_text', '')},
            'client': card(t), 'draft': d}


def live_ticket(text, client_id):
    c = clients()[client_id]
    n = sum(1 for _ in open(LOG, encoding='utf-8')) if LOG.exists() else 0
    return {'ticket_id': f'LIVE-{n + 1}', 'request_text': text, 'day': LIVE_DAY, 'client_id': client_id,
            'client_bundle': c['bundle_now'], 'channel': 'chat'}


def read_log():
    if not LOG.exists():
        return []
    with open(LOG, encoding='utf-8') as f:
        return list(csv.DictReader(f))[-20:][::-1]


def write_log(entry):
    new = not LOG.exists()
    LOG.parent.mkdir(exist_ok=True)
    with open(LOG, 'a', newline='', encoding='utf-8') as f:
        w = csv.DictWriter(f, fieldnames=FIELDS)
        if new:
            w.writeheader()
        w.writerow({k: entry.get(k, '') for k in FIELDS})


class Handler(BaseHTTPRequestHandler):
    live = {}

    def log_message(self, *args):
        pass

    def send(self, body, kind='application/json', status=200):
        data = body if isinstance(body, bytes) else json.dumps(body, ensure_ascii=False, default=str).encode()
        self.send_response(status)
        self.send_header('Content-Type', kind)
        self.send_header('Content-Length', str(len(data)))
        self.end_headers()
        self.wfile.write(data)

    def body(self):
        return json.loads(self.rfile.read(int(self.headers.get('Content-Length', 0))) or b'{}')

    def do_GET(self):
        url = urlparse(self.path)
        q = parse_qs(url.query)
        if url.path == '/':
            self.send((ROOT / 'web' / 'index.html').read_bytes(), 'text/html; charset=utf-8')
        elif url.path == '/api/queue':
            T = tickets()
            self.send({'queue': [{'ticket_id': i, 'kind': k, 'label': lbl, 'bundle': T[i]['client_bundle'],
                                  'preview': T[i]['request_text'][:110]} for i, k, lbl in DEMO],
                       'clients': LIVE_CLIENTS})
        elif url.path == '/api/ticket':
            tid = q['id'][0]
            t = self.live.get(tid) or tickets()[tid]
            self.send(payload(t, live=tid in self.live))
        elif url.path == '/api/log':
            self.send(read_log())
        else:
            self.send({'error': 'not found'}, status=404)

    def do_POST(self):
        url = urlparse(self.path)
        b = self.body()
        if url.path == '/api/live':
            t = live_ticket(b['text'], b['client_id'])
            self.live[t['ticket_id']] = t
            self.send(payload(t, live=True))
        elif url.path == '/api/check':
            t = self.live.get(b['ticket_id']) or tickets()[b['ticket_id']]
            self.send(audit(b['text'], t['day'], t.get('client_bundle') or None, t['request_text']))
        elif url.path == '/api/send':
            write_log({'time': datetime.now().strftime('%H:%M:%S'), **b})
            self.send(read_log())
        else:
            self.send({'error': 'not found'}, status=404)


def serve(port=8000, open_browser=True):
    server = ThreadingHTTPServer(('127.0.0.1', port), Handler)
    url = f'http://127.0.0.1:{port}/'
    print(f'Demo running at {url}  (Ctrl+C to stop)')
    if open_browser:
        webbrowser.open(url)
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        print('\nStopped.')
