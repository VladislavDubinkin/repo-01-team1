import re

from .check import amounts, sentences
from .typos import fix_typos

FEE_FILTER = re.compile(r'\bfees?\b|bundle|tariff|subscription|surcharge|commission|why (?:was|am) i charged|what am i paying', re.I)

ASKS = {
    'refund': r'\bback\b|refund|please return|\breturn (?:the|my|it)|returns? the difference|compensat',
    'told_wrong': r'was told|wrong answer|the answer of .* said|they said|support (?:wrote|said|told)|you wrote that|which one is true|wrong information|quote wrong numbers|operator (?:said|told|wrote)',
    'acq_surcharge': r'surcharge|nobody told me there is a minimum|sold too little|an extra \$|on top of the commission|besides the commission|sales last month were',
    'acq_rate': r'acquiring (?:rate|commission)|what commission|commission for our terminals|got less than expected|used to be \d|% in the report|rate be lowered|acquiring rates|how much is your commission|only part arrived',
    'payments': r'payments? (?:are )?(?:supposed to be )?included|number of payments|payments are left|for every payment|for the payment to|payment orders? .*commission|within the bundle|for payments|went through but with a fee|previous ones this month were free',
    'which_bundle': r'which bundle|which one do i have|which column is mine|which one is mine|which tariff|what bundle|difference between \w+ and \w+',
    'why_bundle': r'who decide|how was the bundle chosen|why was (?:our company|i|we) put|nobody asked|did not agree|without our consent|did not sign|usage profile|bundle am i on and why|who looked at it|what profile|why am i on|never asked for it',
    'switch': r'chang\w* (?:the |my )?bundle|recalculat|switch|cheaper one|move to (?:start|business|trade|pro)|transfer (?:our company|us|me) to the|from today and not from next month|no such button|where do i do that',
    'fee_rise': r'fee go up|went up|used to pay|quiet month cost nothing|out of nowhere|the monthly fee|instead of \$',
    'charge': r'why (?:was|am) i charged|what is this for|what for\b|what am i paying|what is "|debit of \$|was taken from|basis for this charge|which tariff item|still took \$|is it a fine|so what am i paying',
    'chaser': r'message about the fee|respond to my earlier message|no reply yet|still waiting|waiting since|any update|i asked about|anyone looking|answer about',
    'close_account': r'close the account|closing the account|another bank|tariffs do not suit',
}
ITEMS = {
    'cashout': r'cash withdrawal|withdraw',
    'cert': r'certificate|reference letter',
    'indiv': r'transfers? to (?:individuals|private persons)',
    'overdraft': r'overdraft',
    'term': r'terminal (?:rent|fee)|additional terminal|another terminal|second terminal|terminals? cost',
    'card': r'business card (?:fee|service)|card service fee',
    'token': r'e-signature|token',
    'ppay': r'on paper|paper order',
    'cashin': r'cash deposit',
    'payroll': r'payroll (?:commission|registry)|salary registry|salary (?:fee|commission)',
    'sms': r'\bsms\b|notification fee',
}
PRICE_CUE = re.compile(r'how much|\bfee\b|cost|price|free|charg|commission|\brate\b|what is the', re.I)
CHASER = {
    'acq_surcharge': r'answer about the acquiring surcharge',
    'payments': r'answer about the (?:payment fee|fee for payments)',
    'which_bundle': r'(?:about|regarding) my bundle|about the bundle|where is "?tariff',
}
LOW_USAGE = re.compile(r'rare|season|weekend|in a drawer|few operations|five or six payments|quiet|do not use half|almost no operations|every dollar|freelancer|two regular clients|thin margins', re.I)
QUESTION = re.compile(r'\w\?|^(?:how|where|when|can|could|is|are|do|does|what|which|why|please (?:issue|send|state))\b|\bhow do i\b|\bwhere (?:is|are|can|do)\b', re.I)
GENERIC = re.compile(r'hello\?|excuse me|sorry to bother|anyone looking|no reply yet|any update|how many times|can a person|who looked|what profile|is that correct|please (?:answer|explain|reply|confirm)|answer the question|need a human|is it urgent|we look forward|hope you can help|is it a fine|under which tariff item|which one is true|what for\b|who decides|where do i do that|can it be done', re.I)
CHARGE_AMOUNT = re.compile(r'charged \$|debit of \$|\$[\d.,]+ (?:was taken|has been debited|on top|because)|still took \$|bundle subscription \w+" \$|"[^"]+" \$|paying \$|return \$|refund of \$|the fee of \$|it is \$|extra \$|of \$[\d.,]+ for|commission of \$', re.I)
FILLER = re.compile(r'^(?:subject:|hello|hi\b|good (?:morning|afternoon|day|evening)|dear|to the support|thank|kind regards|best regards|regards|thanks|pls help|\[)', re.I)


def is_fee_ticket(text):
    return bool(FEE_FILTER.search(text or ''))


def detect(text):
    low = fix_typos(text or '').lower()
    asks = [a for a, p in ASKS.items() if re.search(p, low)]
    asks += [a for a, p in CHASER.items() if re.search(p, low) and a not in asks]
    items = [i for i, p in ITEMS.items() if re.search(p, low)] if PRICE_CUE.search(low) else []
    return asks, items


def charged_amounts(text):
    out = []
    for s in sentences(text):
        if CHARGE_AMOUNT.search(s):
            out += [(k, v) for k, v, _, _ in amounts(s) if k == '$' and (k, v) not in out]
    return out


def uncovered(text):
    out = []
    for s in sentences(re.sub(r'^Subject:[^\n]*\n?', '', text or '')):
        low = fix_typos(s).lower()
        if FILLER.search(s) or GENERIC.search(low) or not QUESTION.search(s):
            continue
        if not any(re.search(p, low) for p in list(ASKS.values()) + list(ITEMS.values())) and not FEE_FILTER.search(low):
            out.append(s)
    return out
