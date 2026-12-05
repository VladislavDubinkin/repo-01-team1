import re
import time

from . import catalogue
from .check import audit, named_bundles, wrong
from .data import BUNDLES, clients, knowledge_base
from .intents import LOW_USAGE, charged_amounts, detect, uncovered
from .tariffs import CREDIT, bundle_rows, cite, kind, lookup, money, pct, show
from .typos import fix_typos

KB = {
    'fee': {'Start': 'KB-6819', 'Business': 'KB-7349', 'Trade': 'KB-9005', 'Pro': 'KB-5403'},
    'pay': {'Start': 'KB-8474', 'Business': 'KB-8332', 'Trade': 'KB-1666', 'Pro': 'KB-7472'},
    'acq': {'Start': 'KB-9983', 'Business': 'KB-1691', 'Trade': 'KB-7528', 'Pro': 'KB-1861'},
    'cashout': {'Start': 'KB-7025', 'Business': 'KB-5098', 'Trade': 'KB-3089', 'Pro': 'KB-7446'},
    'cert': {'Start': 'KB-1810', 'Business': 'KB-9543', 'Trade': 'KB-2372', 'Pro': 'KB-5724'},
    'indiv': {'Start': 'KB-8757', 'Business': 'KB-7103', 'Trade': 'KB-6476', 'Pro': 'KB-9458'},
    'term': {'Start': 'KB-3148', 'Business': 'KB-9672', 'Trade': 'KB-9537', 'Pro': 'KB-7711'},
    'card': {'Start': 'KB-9802', 'Business': 'KB-3967', 'Trade': 'KB-5208', 'Pro': 'KB-2381'},
    'token': {'Start': 'KB-8482', 'Business': 'KB-5636', 'Trade': 'KB-6905', 'Pro': 'KB-3477'},
    'ppay': {'Start': 'KB-7469', 'Business': 'KB-4118', 'Trade': 'KB-1523', 'Pro': 'KB-4713'},
    'cashin': {'Start': 'KB-4908', 'Business': 'KB-2613', 'Trade': 'KB-8585', 'Pro': 'KB-5310'},
    'payroll': {'Start': 'KB-5939', 'Business': 'KB-3306', 'Trade': 'KB-2315', 'Pro': 'KB-9336'},
    'sms': {'Start': 'KB-2466', 'Business': 'KB-9903', 'Trade': 'KB-1574', 'Pro': 'KB-9254'},
    'fit': {'cafe or restaurant': 'KB-2042', 'logistics firm': 'KB-8486', 'online seller': 'KB-1161',
            'retail shop': 'KB-7005', 'service agency': 'KB-5139', 'small manufacturer': 'KB-2813'},
}
CHARGE_ITEMS = ('fee', 'acq_sur', 'pay_over', 'term', 'card', 'cert', 'ppay', 'token')
ORDER = ('chaser', 'which_bundle', 'charge', 'fee_rise', 'why_bundle', 'acq_surcharge', 'acq_rate', 'payments',
         'items', 'told_wrong', 'refund', 'switch', 'close_account')


def day_text(d):
    return f'{d.day} {d:%B %Y}'


class Composer:
    def __init__(self, ticket):
        self.t = ticket
        self.text = ticket['request_text']
        self.low = fix_typos(self.text).lower()
        self.day = ticket['day']
        self.bundle = ticket.get('client_bundle') or None
        self.client = clients().get(ticket.get('client_id'), {})
        self.citable = catalogue.citable()
        self.sentences, self.flags, self.done = [], [], set()
        self.second_line = False
        self.group = 'intro'

    def row(self, item, bundle=None):
        return lookup(bundle or self.bundle, item, self.day)

    def say(self, text, rows=(), kbs=(), verified=True):
        sources = [cite(r) for r in rows if r]
        for k in kbs:
            if k in self.citable:
                sources.append(f'{k} {knowledge_base()[k]["title"]}')
        self.sentences.append({'text': text, 'sources': sources, 'verified': verified, 'group': self.group})

    def flag(self, kind_, text):
        self.flags.append({'kind': kind_, 'text': text})

    def once(self, key):
        if key in self.done:
            return False
        self.done.add(key)
        return True

    def subscription(self):
        if not self.once('fee'):
            return
        r = self.row('fee')
        lead = '' if 'which' in self.done else f'Your company is on the {self.bundle} bundle. '
        self.say(f'{lead}The {self.bundle} subscription is {money(r["value"])} a month, '
                 'debited in advance on the first working day of each month, whether or not the account was used that month.',
                 [r], [KB['fee'][self.bundle]])
        self.revision('fee')

    def revision(self, item, force=False):
        if f'rev_{item}' in self.done:
            return
        rows = [r for r in bundle_rows_all(self.bundle, item) if r['valid_from'] <= self.day]
        if len(rows) < 2:
            return
        old, new = rows[-2], rows[-1]
        quoted = {v for k, v in charged_or_quoted(self.text)}
        if force or round(old['value'], 2) in quoted:
            self.done.add(f'rev_{item}')
            label = re.sub(r'\s*\(.*\)', '', new['description'])
            self.say(f'On {day_text(new["valid_from"])} the {self.bundle} {label} changed from {show(old)} to {show(new)}.',
                     [old, new], ['KB-3129'])

    def migration(self):
        if self.once('migration'):
            self.say('On 1 August 2025 the bank replaced the individual fees, including the monthly account maintenance fee, '
                     'with service bundles; clients were notified by a letter in the web office.', (), ['KB-1413'])

    def assignment(self):
        if not self.once('why'):
            return
        how, first = self.client.get('assigned_how', ''), self.client.get('bundle_assigned', '')
        if how == 'chosen at opening':
            self.say(f'You chose the {first} bundle when you opened the account.', (), ['KB-3529'])
        elif first == 'Trade':
            self.say('At the migration the bundle was assigned automatically from your usage in February to July 2025: '
                     'any active acquiring contract led to Trade, even with small card turnover.', (), ['KB-3529'])
        elif first == 'Business':
            self.say('At the migration the bundle was assigned automatically from your usage in February to July 2025: '
                     'twelve or more payments in any month of that period, or a payroll project, led to Business.', (), ['KB-3529'])
        elif first == 'Start':
            self.say('At the migration the bundle was assigned automatically from your usage in February to July 2025: '
                     'the company had no acquiring contract, no payroll project and fewer than twelve payments a month, so it was placed on Start.',
                     (), ['KB-3529'])
        elif first == 'Pro':
            self.say('At the migration the bundle was assigned automatically from your usage in February to July 2025, '
                     'which met the conditions for Pro.', (), ['KB-8678'], verified=False)
            self.flag('not verified', 'The Pro assignment rule is only in the migration letter, which is not a citable source: confirm before sending.')
        else:
            self.flag('check', 'The client card has no record of how the bundle was assigned: check the CRM before explaining it.')
        if first and first != self.bundle:
            self.say(f'Later the bundle was changed from {first} to {self.bundle}.', (), ['KB-8375'])

    def switch(self):
        if not self.once('switch'):
            return
        self.say('You can change the bundle yourself: in the web office open Accounts > Tariff and fees > Change bundle, '
                 'or in the app (version 5.0 and later) Account > Bundle and fees > Change bundle. '
                 'The new bundle applies from the first day of next month; the current month is not recalculated.',
                 (), ['KB-8375', 'KB-3756'])

    def alternatives(self):
        if not self.once('alternatives'):
            return
        b, fit = self.bundle, KB['fit'].get(self.client.get('segment') or self.t.get('client_segment'))
        if b in ('Trade', 'Pro'):
            mine = self.row('acq_min')
            bus, start = self.row('fee', 'Business'), self.row('fee', 'Start')
            ab, ast = self.row('acq', 'Business'), self.row('acq', 'Start')
            self.say(f'If your card sales are usually below {money(mine["value"])} a month, Business ({money(bus["value"])} a month, '
                     f'acquiring {pct(ab["value"])}) or Start ({money(start["value"])} a month, acquiring {pct(ast["value"])}) '
                     'have no minimum card turnover and may cost you less.', [mine, bus, ab, start, ast], [fit])
        elif b == 'Business':
            start, inc, over = self.row('fee', 'Start'), self.row('pay_incl', 'Start'), self.row('pay_over', 'Start')
            self.say(f'If you make only a few payments a month and have no payroll project, Start costs {money(start["value"])} a month '
                     f'with {int(inc["value"])} payments included, then {money(over["value"])} each.', [start, inc, over], [fit])
        elif b == 'Start':
            self.say('Start is the bundle with the lowest subscription.', [self.row('fee')], [KB['fee']['Start']])
        self.switch()

    def surcharge(self):
        if not self.once('surcharge'):
            return
        b = self.bundle
        if b in ('Trade', 'Pro'):
            acq, mn, sur = self.row('acq'), self.row('acq_min'), self.row('acq_sur')
            self.say(f'On {b} the acquiring rate is {pct(acq["value"])} of each card sale if card turnover in the calendar month '
                     f'is at least {money(mn["value"])}. In a month with lower card turnover a low-turnover surcharge of '
                     f'{money(sur["value"])} is debited on the first working day of the next month.', [acq, mn, sur], [KB['acq'][b]])
            self.revision('acq_sur', force=b == 'Trade')
            if 'fine' in self.low:
                self.say('The surcharge is an item of the bundle tariff, not a fine.', [sur])
            self.say('Your card turnover by day is in the settlement report: web office > Acquiring > Reports > Settlements.', (), ['KB-7068'])
            self.flag('check', 'Card turnover is not available to this tool: check the settlement report before confirming the surcharge was due.')
        else:
            self.say(f'There is no minimum card turnover on {b}, so the low-turnover surcharge does not apply to your account.',
                     [self.row('acq_min'), self.row('acq_sur')], [KB['acq'][b]])
            if charged_or_quoted(self.text):
                self.flag('check', f'The client is on {b} but mentions a surcharge: check the charged-fees list for this debit.')

    def acq_rate(self):
        if not self.once('acq_rate'):
            return
        acq = self.row('acq')
        self.say(f'On {self.bundle} the merchant acquiring rate is {pct(acq["value"])} of each card sale. Card sales are credited '
                 'on the next working day net of the commission; sales on Friday to Sunday arrive on Monday.',
                 [acq], [KB['acq'][self.bundle], 'KB-9765'])
        if re.search(r'used to be|2[.,]1', self.low):
            self.say('The rate you mention was the individual acquiring commission that applied until 31 July 2025.', (), ['KB-1413'])
        if re.search(r'less than expected|only part arrived|in the report', self.low):
            self.say('The settlement report shows sales, commission and the amount credited by day and terminal: '
                     'web office > Acquiring > Reports > Settlements.', (), ['KB-7068'])
        if re.search(r'lower|competitors|individual rate|discount', self.low):
            pro, pro_min = self.row('acq', 'Pro'), self.row('acq_min', 'Pro')
            self.say(f'The lowest standard rate is on Pro: {pct(pro["value"])} with card turnover of at least {money(pro_min["value"])} a month. '
                     'I have passed your request for an individual rate to the acquiring product team; they reply within one or two working days.',
                     [pro, pro_min], ['KB-6853'])
            self.escalate('Individual acquiring rate requested: pass to the acquiring product manager.')

    def payments(self):
        if not self.once('payments'):
            return
        inc, over = self.row('pay_incl'), self.row('pay_over')
        self.say(f'The {self.bundle} bundle includes {int(inc["value"])} outgoing payments per calendar month; each payment above that '
                 f'costs {money(over["value"])} and is charged on the day of the payment. Payments to the budget and between your own '
                 'accounts are not counted.', [inc, over], [KB['pay'][self.bundle]])
        self.revision('pay_over')
        self.say('You can see how many payments you have used this month in the web office (Accounts > Tariff and fees) '
                 'or in the app (Account > Bundle and fees).', (), ['KB-9518', 'KB-5649'])

    def item(self, item):
        if not self.once(item):
            return
        b = self.bundle
        if item == 'overdraft':
            r = lookup(CREDIT, 'overdraft_rate', self.day)
            self.say(f'The overdraft rate is {pct(r["value"])} a year, charged on the amount used.', [r], ['KB-8385'])
            if re.search(r'setting|set up|limit', self.low):
                self.say('There is no fee for setting the overdraft limit.', (), ['KB-8385'], verified=False)
                self.flag('not verified', 'The tariff table has no row for an overdraft setting fee: confirm before sending.')
            return
        rows = bundle_rows(b, self.day)
        if item == 'cashout':
            r = rows['cashout']
            self.say(f'On {b} cash withdrawal costs {pct(r["value"])} of the amount, minimum $3, including withdrawals by business card.', [r], [KB['cashout'][b]])
            self.revision('cashout')
        elif item == 'cert':
            free, r = rows['cert_free'], rows['cert']
            if free['value'] >= 99:
                text = f'On {b} certificates are free.'
            elif free['value'] > 0:
                n = int(free['value'])
                text = f'On {b} {n} certificate{"s" if n > 1 else ""} a month {"are" if n > 1 else "is"} free; each further certificate costs {money(r["value"])}.'
            else:
                text = f'On {b} each certificate costs {money(r["value"])}.'
            self.say(text, [free, r], [KB['cert'][b]])
            self.say('You can order it in the web office (Services > Certificates > Order) or in the app (Account > Documents > Order a certificate); '
                     "it is issued within two working days, electronically with the bank's signature or on paper in a branch.",
                     (), ['KB-5599', 'KB-8603', 'KB-5718'])
        elif item == 'indiv':
            f, p = rows['indiv_free'], rows['indiv_pct']
            self.say(f'On {b} transfers to private persons are free up to {money(f["value"])} per calendar month; above that the fee is '
                     f'{pct(p["value"])} of the amount. Salary paid under a payroll registry is not counted.', [f, p], [KB['indiv'][b]])
        elif item == 'term':
            inc, r = rows['term_incl'], rows['term']
            lead = f'The {b} bundle includes {int(inc["value"])} payment terminal{"s" if inc["value"] > 1 else ""}; each additional terminal' \
                if inc['value'] else f'Payment terminals are not included in {b}: each terminal'
            self.say(f'{lead} costs {money(r["value"])} a month.', [inc, r], [KB['term'][b]])
        elif item == 'card':
            r = rows['card']
            self.say(f'Business cards are included in the {b} subscription.' if r['value'] == 0 else
                     f'On {b} business card service costs {money(r["value"])} a month per card.', [r], [KB['card'][b]])
        elif item == 'token':
            r = rows['token']
            self.say(f'The e-signature certificate is included in the {b} subscription.' if r['value'] == 0 else
                     f'On {b} the e-signature certificate costs {money(r["value"])} a year.', [r], [KB['token'][b]])
        elif item == 'ppay':
            r = rows['ppay']
            self.say(f'On {b} a payment order on paper costs {money(r["value"])}.', [r], [KB['ppay'][b]])
        elif item == 'cashin':
            r = rows['cashin']
            self.say(f'Cash deposit on {b} is free.' if r['value'] == 0 else
                     f'On {b} cash deposit costs {pct(r["value"])} of the amount.', [r], [KB['cashin'][b]])
        elif item == 'payroll':
            r = rows['payroll']
            self.say(f'On {b} the payroll registry commission is {pct(r["value"])} of the registry amount.', [r], [KB['payroll'][b]])
        elif item == 'sms':
            self.say(f'SMS and push notifications are included in {b} for up to three phone numbers.', [rows['sms']], [KB['sms'][b]])

    def charge(self):
        found = charged_or_quoted(self.text, charged_only=True)
        if not found:
            self.subscription()
            return
        rows = bundle_rows(self.bundle, self.day)
        for k, v in found:
            hit = next((i for i in CHARGE_ITEMS if i in rows and kind(rows[i]) == k and round(rows[i]['value'], 2) == v), None)
            if hit == 'fee':
                self.subscription()
            elif hit == 'acq_sur':
                self.surcharge()
            elif hit == 'pay_over':
                self.payments()
            elif hit:
                self.item(hit)
            elif any(round(r['value'], 2) == v for r in bundle_rows_all(self.bundle, None)):
                item = next(r['fee_item'] for r in bundle_rows_all(self.bundle, None) if round(r['value'], 2) == v)
                {'fee': self.subscription, 'acq_sur': self.surcharge, 'pay_over': self.payments}.get(item, lambda: self.item(item))()
            else:
                other = [b for b in BUNDLES if b != self.bundle and round(lookup(b, 'fee', self.day)['value'], 2) == v]
                if other:
                    self.flag('check', f'{money(v)} is the {other[0]} subscription, but the CRM card shows {self.bundle} on this date: check the bundle history.')
                else:
                    self.say(f'I could not match {money(v)} to a fee of the {self.bundle} bundle. The list of fees charged, with the item and basis '
                             'of each debit, is in the web office: Accounts > Tariff and fees > Charged fees > Export.', (), ['KB-6176'])
                    self.flag('check', f'{money(v)} does not match any {self.bundle} fee on {self.day}: check the charged-fees list before sending.')

    def refund(self):
        if not self.once('refund'):
            return
        if charged_or_quoted(self.text, charged_only=True):
            self.charge()
        self.say('I cannot confirm a return of the fee in this reply. I have passed your request, with the dates and the amount, '
                 'to the tariffs product team (second line); they reply within one or two working days.', (), ['KB-5901'])
        self.escalate('Refund requested: pass to the tariffs product manager with the dates and the amount (KB-5901). Do not promise a refund.')

    def told_wrong(self):
        if self.once('told_wrong'):
            self.say('I am sorry that the earlier answer was not clear or not correct; the figures below are from the tariff table.', (), ['KB-4436'])
            self.say('I have registered your complaint about the earlier answer and passed it to the quality manager.', (), ['KB-4436'])
            self.flag('complaint', 'Close as CMP-01 and attach the earlier ticket (KB-4436).')

    def escalate(self, text):
        self.second_line = True
        self.flag('second line', text)

    def compare(self, names):
        for b in names:
            fee, inc, over, acq = (self.row(i, b) for i in ('fee', 'pay_incl', 'pay_over', 'acq'))
            mn = self.row('acq_min', b)
            extra = f' with card turnover of at least {money(mn["value"])} a month' if mn['value'] else ''
            self.say(f'{b}: {money(fee["value"])} a month, {int(inc["value"])} payments included (then {money(over["value"])} each), '
                     f'acquiring {pct(acq["value"])}{extra}.', [fee, inc, over, acq, mn], [KB['fee'][b]])

    def compose(self):
        asks, items = detect(self.text)
        self.asks, self.items = asks, items
        if self.bundle not in BUNDLES:
            self.say('I need to check which bundle your account is on before I can quote the fees; I will come back to you shortly.')
            self.flag('no bundle', 'The CRM card has no bundle for this date: no amounts were drafted. Check the client card.')
            if 'switch' in asks:
                self.switch()
            return
        if not asks and not items:
            self.flag('no draft', 'The question was not recognised: write the reply yourself.')
            return
        if 'told_wrong' in asks:
            self.told_wrong()
        for a in ORDER:
            if a == 'items':
                for i in items:
                    self.group = i
                    self.item(i)
            elif a in asks:
                self.ask(a)
        if 'told_wrong' in asks and not any(s['sources'] and s['sources'][0].startswith('Tariff') for s in self.sentences):
            self.subscription()
        if 'which_bundle' in asks and len(named_bundles(self.text)) >= 2:
            self.compare(named_bundles(self.text))
        self.group = 'alternatives'
        if (('switch' in asks and 'cheap' in self.low) or ('close_account' in asks and self.bundle == 'Trade')
                or (LOW_USAGE.search(self.text) and {'fee_rise', 'charge', 'acq_surcharge', 'why_bundle', 'close_account'} & set(asks))):
            self.alternatives()
        if 'close_account' in asks:
            self.flag('retention', 'The client mentions closing the account or moving to another bank.')
        if not self.sentences and 'chaser' in asks:
            self.flag('check', 'Chaser: the question is in the earlier ticket. Open the client history before replying.')
            self.say('Your earlier message is with us. You can see every fee charged, with its item and basis, in the web office: '
                     'Accounts > Tariff and fees > Charged fees > Export.', (), ['KB-6176'])
        for s in uncovered(self.text):
            self.flag('not covered', f'Not answered by the draft: "{s}"')

    def ask(self, a):
        self.group = a
        {
            'chaser': lambda: None,
            'which_bundle': self.which_bundle,
            'charge': self.charge,
            'fee_rise': self.fee_rise,
            'why_bundle': self.why_bundle,
            'acq_surcharge': self.surcharge,
            'acq_rate': self.acq_rate,
            'payments': self.payments,
            'told_wrong': lambda: None,
            'refund': self.refund,
            'switch': self.switch,
            'close_account': self.close_account,
        }[a]()

    def close_account(self):
        if self.sentences:
            return
        self.say('I am sorry the new tariffs do not suit you.')
        self.subscription()
        self.alternatives()
        self.group = 'close'
        self.say('If you still decide to close the account, sign the closing application in the web office (Accounts > Close account) '
                 'and transfer the balance; the account is closed within seven days if there are no holds.', (), ['KB-7896'])

    def why_bundle(self):
        self.assignment()
        self.switch()

    def which_bundle(self):
        if self.once('which'):
            self.say(f'Your company is on the {self.bundle} bundle. You can see the bundle, the payments used this month and the fees charged '
                     'in the web office (Accounts > Tariff and fees) or in the app (Account > Bundle and fees).',
                     [self.row('fee')], ['KB-9518', 'KB-5649'])

    def fee_rise(self):
        self.subscription()
        self.migration()
        if self.bundle == 'Business':
            self.revision('fee', force=True)

    def result(self):
        greeting = 'Hello,'
        if 'chaser' in self.asks or re.search(r'again|second|third|once more|still|no real answer|same template', self.low):
            greeting = 'Hello, and I am sorry you had to write again.'
        body = []
        for i, s in enumerate(self.sentences):
            if i and s['group'] == self.sentences[i - 1]['group']:
                body[-1] += ' ' + s['text']
            else:
                body.append(s['text'])
        sources = sorted({src.split(' ')[0] for s in self.sentences for src in s['sources'] if src.startswith('KB-')})
        footer = 'Sources: Krona Bank tariff table' + (f'; {", ".join(sources)}' if sources else '') + '.'
        text = '\n\n'.join([greeting, *body, footer, 'Kind regards,\nKrona Bank SME support']) if body else ''
        statements = audit(' '.join(body), self.day, self.bundle, self.text)
        for s in wrong(statements):
            for sent in self.sentences:
                if s['sentence'] in sent['text'] or sent['text'] in s['sentence']:
                    sent['verified'] = False
            self.flag('not verified', f'{s["amount"]} could not be matched to the tariff table: "{s["sentence"][:80]}"')
        return {
            'ticket_id': self.t.get('ticket_id', ''),
            'day': str(self.day),
            'bundle': self.bundle or '',
            'asks': self.asks + self.items,
            'text': text,
            'sentences': self.sentences,
            'flags': self.flags,
            'second_line': self.second_line,
            'statements': statements,
        }


def bundle_rows_all(bundle, item):
    from .data import tariff_rows
    return sorted((t for t in tariff_rows() if t['tariff'] == bundle and (item is None or t['fee_item'] == item)
                   and kind(t) != 'count'), key=lambda t: t['valid_from'])


def charged_or_quoted(text, charged_only=False):
    from .check import amounts
    if charged_only:
        return charged_amounts(text)
    return [(k, v) for k, v, _, _ in amounts(text)]


def draft(ticket):
    start = time.perf_counter()
    c = Composer(ticket)
    c.compose()
    out = c.result()
    out['ms'] = round((time.perf_counter() - start) * 1000, 1)
    return out
