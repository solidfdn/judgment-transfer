"""Replay one unchanged claim with the exercise's additional payment statement."""
from copy import deepcopy
from pathlib import Path

from flask import jsonify

from core.models import JTError

SOURCE = Path(__file__).parent / 'fixtures/domestic_expense/additional_statement.txt'
CASE = 'JP-003'


def register_statement(app, body, current, check_revision, materials, approve_domain, assess):
    path = '/api/v1/demo/domestic-expense/statement'

    def document():
        return {'id': CASE + '-additional-payment', 'title': '追加提出のカード決済明細',
                'lines': SOURCE.read_text(encoding='utf-8').splitlines()}

    @app.get(path)
    def domestic_additional_source():
        return jsonify(document())

    @app.post(path)
    def domestic_additional_replay():
        payload, state = body(), current()
        check_revision(payload, state)
        if not state['approval']:
            raise JTError('CONFIRMATION_REQUIRED', '先に担当者の補足条件を承認してください。', 409)
        if set(payload) != {'case_id', 'revision'} or payload['case_id'] != CASE:
            raise JTError('INVALID_INPUT', 'この追加明細は対応する申請と組み合わせてください。')
        pack, _, draft, scenario_hash = materials()
        if state['approval']['scenario_hash'] != scenario_hash:
            raise JTError('STALE', '補足条件の版が変わりました。', 409)
        original = next(item for item in pack['cases'] if item['id'] == CASE)
        revised = deepcopy(original)
        doc = document()
        # The issuer's receipt reference binds this single new source to the claim.
        receipt = next(d for d in original['documents'] if d['id'] == CASE + '-receipt')
        if doc['lines'][1].split('　')[-1] != receipt['lines'][0].split('　')[-1]:
            raise JTError('INVALID_INPUT', '追加明細の領収書番号と案件の番号が一致しません。')
        revised['documents'].append(doc)
        fields = {
            '本人決済名義': ('employee_payment_name', str),
            '本人カード支払額': ('employee_payment_amount_jpy', lambda v: int(v.removesuffix('円').replace(',', ''))),
            '本人カード決済': ('employee_payment_status', lambda v: 'PAID' if v == '決済完了' else v),
        }
        for line, text in enumerate(doc['lines'], 1):
            label, _, value = text.partition('　')
            if label in fields:
                field, convert = fields[label]
                revised['facts'][field] = convert(value)
                revised['fact_refs'][field] = [doc['id'], line]
        domain = approve_domain(draft, state['approval']['role'])
        return jsonify(case_id=CASE, name=original['name'], claim_yen=original['facts']['claimed_amount_jpy'],
                       document=doc, revision=state['revision'], before=assess(domain, original),
                       after=assess(domain, revised))
