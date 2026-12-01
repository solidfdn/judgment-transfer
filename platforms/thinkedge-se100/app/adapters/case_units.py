"""Check the unit attached to a proposed measurement before displaying it for human review."""
import re
import unicodedata

UNITS = (
    ('minutes','minute','min','mins','分','分間'), ('hours','hour','hr','hrs','時間'),
    ('seconds','second','sec','secs','秒','秒間'), ('days','day','日','日間'),
    ('kg','kilograms','kilogram','キログラム'), ('g','grams','gram','グラム'),
    ('bar','バール'), ('kpa',), ('mpa',), ('psi',),
    ('usd','us dollars','us dollar','米ドル','us$'), ('jpy','yen','円'),
    ('eur','euros','euro','ユーロ','€'), ('gbp','英ポンド','£'),
    ('万円',), ('%','percent','パーセント'), ('°c','摂氏'), ('°f','華氏'),
)
UNIT = {alias: names[0] for names in UNITS for alias in names}
TOKEN = '|'.join(map(re.escape, sorted(UNIT, key=len, reverse=True)))
NUMBER = r'(?<![\d.,])[+-]?(?:\d{1,3}(?:,\d{3})+|\d+)(?:\.\d+)?(?!\d|[.,]\d)'
AMOUNT = re.compile(r'(?P<number>' + NUMBER + r')\s*(?P<unit>' + TOKEN + r')(?![a-z])')
PREFIX_AMOUNT = re.compile(r'(?<![a-z])(?P<unit>usd|jpy|eur|gbp|us\$|€|£)\s*(?P<number>' + NUMBER + r')')


def unit_for(field):
    label = unicodedata.normalize('NFKC',field['label']).casefold()
    description = unicodedata.normalize('NFKC',field.get('description','')).casefold()
    suffix = re.search(r'\((' + TOKEN + r')\)$', label)
    if not suffix:
        suffix = re.search(r'(?:\bin |(?:unit|単位)\s*[:=]\s*)(' + TOKEN + r')\.?$', description)
    if not suffix:
        suffix = re.search(r'(分|秒|日)数$', label)
    return UNIT[suffix[1]] if suffix else None


def compatible_unit(field, suggestion):
    if field['type'] != 'number' or suggestion['status'] != 'INFERRED':
        return True
    declared = unit_for(field)
    if not declared:
        return True
    units = set()
    for ref in suggestion['source_refs']:
        text = unicodedata.normalize('NFKC', ref['quote']).casefold()
        for pattern in (AMOUNT, PREFIX_AMOUNT):
            for match in pattern.finditer(text):
                if float(match['number'].replace(',', '')) == suggestion['value']:
                    units.add(UNIT[match['unit']])
    return units == {declared}
