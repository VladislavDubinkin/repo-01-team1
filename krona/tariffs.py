from .data import BUNDLES, tariff_rows

CREDIT = 'Credit products'


def kind(row):
    unit = row['unit']
    if unit.startswith('%'):
        return '%'
    if unit.startswith('$'):
        return '$'
    return 'count'


def lookup(tariff, item, day):
    for t in tariff_rows():
        if t['tariff'] == tariff and t['fee_item'] == item and t['valid_from'] <= day <= t['valid_to']:
            return t
    return None


def bundle_rows(tariff, day):
    return {t['fee_item']: t for t in tariff_rows()
            if t['tariff'] == tariff and t['valid_from'] <= day <= t['valid_to']}


def money_values(tariffs, day):
    vals = set()
    for t in tariff_rows():
        if t['tariff'] in tariffs and t['valid_from'] <= day <= t['valid_to'] and kind(t) != 'count':
            vals.add((kind(t), round(t['value'], 2)))
            if 'minimum $' in t['unit']:
                vals.add(('$', float(t['unit'].split('minimum $')[1].split()[0])))
    return vals


def money(v):
    if v == int(v):
        return f'${int(v):,}'
    return f'${v:,.2f}'


def pct(v):
    return f'{v:g}%'


def show(row):
    return pct(row['value']) if kind(row) == '%' else money(row['value'])


def cite(row):
    until = '' if row['valid_to'].year == 9999 else f' to {row["valid_to"]}'
    return f'Tariff table: {row["tariff"]} / {row["description"]} (row {row["row"]}, valid from {row["valid_from"]}{until})'


def is_bundle(name):
    return name in BUNDLES
