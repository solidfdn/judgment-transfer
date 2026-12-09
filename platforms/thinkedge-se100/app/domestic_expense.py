"""Interactive domestic travel exercise using JT's approved rule engine and signed browser owner."""
from copy import deepcopy
from functools import lru_cache
import json
from pathlib import Path

from flask import g, jsonify, render_template

from domestic_statement import register_statement
from approved_execution import PROTOCOL, decision_from_approved, validate_approved
from core.models import JTError, digest, validate_domain
from service import now

FIXTURE = Path(__file__).parent / 'fixtures/domestic_expense/demo.json'
DEMO_ROLE = '経理責任者（デモ）'
ACTIONS = {
    'ready_for_approval': ('書類確認完了・上長承認待ち', '上長', 'PROPOSE'),
    'hold_addressee': ('宛名を経費担当者に確認', '経費担当者', 'HOLD'),
    'hold_evidence': ('支払明細の追加を依頼', '申請者', 'HOLD'),
    'return_for_correction': ('申請額の修正を依頼', '申請者', 'HOLD'),
    'hold_identity': ('宿泊者・日程を確認', '経費担当者', 'HOLD'),
}
FIELD_LABELS = {
    'claimant_name': '申請者', 'company_name': '会社名', 'claimed_amount_jpy': '宿泊費申請額',
    'approved_stay_start': '承認した宿泊日', 'approved_stay_end': '承認したチェックアウト日',
    'receipt_addressee_name': '領収書の宛名', 'receipt_guest_name': '宿泊者',
    'receipt_stay_start': '宿泊日', 'receipt_stay_end': 'チェックアウト日',
    'employee_payment_amount_jpy': '本人支払額', 'employee_payment_status': '本人決済状況',
    'employee_payment_name': '本人決済名義',
}


def condition(field, operator, *, rhs=None, value=None):
    term = {'field_id': field, 'operator': operator}
    return dict(term, rhs_field_id=rhs) if rhs is not None else dict(term, value=value)


def original_bytes(document):
    return ('\n'.join(document['lines']) + '\n').encode('utf-8')


def original_ref(document, line):
    return {'source_id': document['id'], 'version_hash': digest(original_bytes(document)),
            'locator': 'line:' + str(line), 'quote': document['lines'][line - 1]}


def make_domain(pack, supplemented):
    policy, teaching = pack['policy'], pack['supplement']

    def rule(id_, priority, statement, action, terms, refs, *, any_of=False):
        return {'rule_id': id_, 'priority': priority, 'statement': statement, 'action_id': action,
                'when': {'all': [] if any_of else terms, 'any': terms if any_of else []},
                'source_refs': refs, 'approved_by': None}

    def sop(*lines):
        return [original_ref(policy, n) for n in lines]

    identity_dates = [('receipt_guest_name', 'claimant_name'), ('receipt_stay_start', 'approved_stay_start'),
                      ('receipt_stay_end', 'approved_stay_end')]
    payer = ['employee_payment_name', 'employee_payment_amount_jpy', 'employee_payment_status']
    matched_stay = [condition(a, 'eq', rhs=b) for a, b in identity_dates]
    matched_payment = [condition(payer[0], 'eq', rhs='claimant_name'), condition(payer[2], 'eq', value='PAID')]
    matched_amount = condition(payer[1], 'eq', rhs='claimed_amount_jpy')
    ready = matched_stay + matched_payment + [matched_amount]
    rules = [
        rule('stay_identity', 10, '宿泊者または宿泊日程が承認票と一致しません。', 'hold_identity',
             [condition(a, 'ne', rhs=b) for a, b in identity_dates], sop(3), any_of=True),
        rule('payer_unknown', 20, '明細で確認できない本人決済情報があります。名義・本人支払額・決済完了の記録が必要です。',
             'hold_evidence', [condition(f, 'exists', value=False) for f in payer], sop(4), any_of=True),
        rule('payer_not_verified', 25, '申請者名義の決済完了を明細で確認できません。', 'hold_evidence',
             [condition(payer[0], 'ne', rhs='claimant_name'), condition(payer[2], 'ne', value='PAID')], sop(4), any_of=True),
        rule('amount_mismatch', 30, '明細で確認できた本人支払額と申請額が異なります。', 'return_for_correction',
             matched_payment + [condition(payer[1], 'ne', rhs='claimed_amount_jpy')], sop(4, 5)),
        rule('address_company', 40, '会社宛てで宿泊者・日程・本人決済額を照合できました。上長が経費の可否を判断します。',
             'ready_for_approval', ready + [condition('receipt_addressee_name', 'eq', rhs='company_name')], sop(2, 3, 4, 7)),
    ]
    if supplemented:
        rules.append(rule('address_employee', 40, '本人宛てです。担当者の補足に従い、宿泊者、日程と本人名義の決済額を照合できました。',
                          'ready_for_approval', ready + [condition('receipt_addressee_name', 'eq', rhs='claimant_name')],
                          [original_ref(teaching, 2), *sop(3, 4, 7)]))
    rules.append(rule('other_addressee', 50, '会社宛て以外の領収書は、適用できる承認済み条件がなければ経費担当者に確認します。',
                      'hold_addressee', [condition('receipt_addressee_name', 'ne', rhs='company_name')], sop(6)))
    return {
        'schema_version': '1.0', 'domain_id': 'domestic_expense', 'version': int(supplemented),
        'title': pack['title'], 'goal': '国内出張の宿泊費について書類と支払根拠を照合する。',
        'input_fields': [
            {'field_id': field, 'label': label, 'type': 'number' if field.endswith('_jpy') else 'string',
             'description': label, 'required': True} for field, label in FIELD_LABELS.items()],
        'state_fields': [{'field_id': 'status', 'label': '書類確認の状態', 'type': 'string',
                          'description': '研修案件の書類確認の状態', 'required': True}],
        'actions': [{'action_id': key, 'label': label, 'description': label, 'disposition': disposition,
                     'effects': [{'field_id': 'status', 'value': key}], 'terminal': True} for key, (label, _, disposition) in ACTIONS.items()],
        'rules': rules, 'default_action_id': 'hold_addressee',
        'source_hashes': {r['source_id']: r['version_hash'] for item in rules for r in item['source_refs']},
        'default_handoff': {'followup_owner': '経費担当者', 'source_ref': original_ref(policy, 6)},
    }


def approved(domain, actor):
    snapshot = deepcopy(domain)
    for rule in snapshot['rules']:
        rule['approved_by'] = 'human:' + actor
    validate_approved(snapshot)
    return snapshot


@lru_cache(maxsize=1)
def materials():
    pack = json.loads(FIXTURE.read_text(encoding='utf-8'))
    baseline = approved(make_domain(pack, False), 'デモ教材・元の手順')
    draft = validate_domain(make_domain(pack, True))
    return pack, baseline, draft, digest([pack, baseline, draft])


def as_citation(ref):
    return {'document_id': ref['source_id'], 'line': int(ref['locator'].removeprefix('line:')), 'quote': ref['quote']}


def assess(domain, item, claim_yen=None, edited_document=None):
    facts = {field: item['facts'][field] for field in FIELD_LABELS}
    if claim_yen is not None:
        facts['claimed_amount_jpy'] = claim_yen
    result = decision_from_approved(domain, {'case_id': item['id'], 'facts': facts}, {'status': 'NEW'})
    label, recipient, _ = ACTIONS[result['action_id']]
    fields = []
    matched_rules = [rule for rule in domain['rules'] if rule['rule_id'] in result['rule_ids']]
    for rule in matched_rules:
        for term in rule['when']['all'] + rule['when']['any']:
            fields.extend([term['field_id'], term.get('rhs_field_id')])
    docs = {doc['id']: doc for doc in item['documents']}
    case_refs = []
    for field in dict.fromkeys(filter(None, fields)):
        document_id, line = item['fact_refs'][field]
        if field == 'claimed_amount_jpy' and edited_document:
            doc, line = edited_document, 1
        else:
            doc = docs[document_id]
        case_refs.append({'document_id': doc['id'], 'line': line, 'quote': doc['lines'][line - 1]})
    return {'action_id': result['action_id'], 'label': label, 'recipient': recipient, 'rule_ids': result['rule_ids'],
            'reason': ' '.join(rule['statement'] for rule in matched_rules) or '経費担当者に原本の確認を依頼します。',
            'refs': [as_citation(ref) for ref in result['source_refs']], 'case_refs': case_refs}


def register(app, service, mutation, body):
    path = '/api/v1/demo/domestic-expense'

    def key():
        # Bind the exercise to the exact sources and conditions the operator reviewed.
        return ('domestic_expense_demo', digest([g.ctx['owner'], materials()[3]]))

    def current():
        return service.repo.get(*key()) or {'revision': 0, 'approval': None}

    def view(state):
        pack, baseline, draft, scenario_hash = materials()
        approval = state['approval']
        after = None
        if approval:
            if approval.get('scenario_hash') != scenario_hash:
                raise JTError('STALE', '教材が更新されています。画面を更新してください。', 409)
            updated = approved(draft, approval['role'])
            after = {item['id']: assess(updated, item) for item in pack['cases']}
        return {**pack, **state, 'before': {item['id']: assess(baseline, item) for item in pack['cases']},
                'after': after, 'engine': PROTOCOL}

    def check_revision(payload, state):
        revision = payload.get('revision')
        if type(revision) is not int or revision < 0:
            raise JTError('INVALID_INPUT', '現在の教材の版を指定してください。')
        if revision != state['revision']:
            raise JTError('STALE', '別の操作で教材の状態が変わりました。画面を更新してください。', 409)

    register_statement(app, body, current, check_revision, materials, approved, assess)

    def change(approve):
        payload = body()
        if payload.get('confirmed') is not True:
            raise JTError('CONFIRMATION_REQUIRED', 'この教材への操作を確認してください。', 409)
        storage_key = key()
        def commit(values):
            state = values[storage_key] or {'revision': 0, 'approval': None}
            check_revision(payload, state)
            if approve == bool(state['approval']):
                raise JTError('STALE', 'すでにこの状態です。画面を更新してください。', 409)
            state = {'revision': state['revision'] + 1, 'approval': None}
            if approve:
                state['approval'] = {'role': DEMO_ROLE, 'at': now(), 'scenario_hash': materials()[3]}
            values[storage_key] = state
            return state
        return service.repo.atomic([storage_key], commit)

    @app.get('/demo/domestic-expense', strict_slashes=False)
    def domestic_expense_page():
        return render_template('jt_domestic_expense.html')

    @app.get(path)
    def domestic_expense_state():
        return jsonify(view(current()))

    # Retain only the small versioned approval receipt for idempotency. The
    # documents and decisions come from its immutable version of the exercise.
    @mutation
    def approval_receipt():
        return change(True)

    @mutation
    def reset_receipt():
        return change(False)

    def receipt_view(operation):
        response = app.make_response(operation())
        if response.status_code != 200:
            return response
        return jsonify(view(response.get_json()))

    @app.post(path + '/approve')
    def domestic_expense_approve():
        return receipt_view(approval_receipt)

    @app.post(path + '/reset')
    def domestic_expense_reset():
        return receipt_view(reset_receipt)

    @app.post(path + '/source-question')
    def domestic_expense_source_question():
        from domestic_question import select_passages

        payload = body()
        if set(payload) != {'revision'}:
            raise JTError('INVALID_INPUT', 'この教材の版を指定してください。')

        def require_unapproved():
            state = current()
            check_revision(payload, state)
            if state['approval']:
                raise JTError('ALREADY_APPROVED', 'このデモの補足はすでに承認されています。', 409)

        require_unapproved()

        @mutation
        def select():
            return select_passages(service.adapter, payload['revision'])

        response = select()
        # A presenter can approve or reset while inference is running in another tab.
        require_unapproved()
        return response

    @app.post(path + '/evaluate')
    def domestic_expense_evaluate():
        payload, state = body(), current()
        check_revision(payload, state)
        claim = payload.get('claim_yen')
        if type(claim) is not int or not 0 <= claim <= 999_999_999:
            raise JTError('INVALID_INPUT', '申請額は0円から999,999,999円までの整数で入力してください。')
        pack, baseline, draft, _ = materials()
        item = next((item for item in pack['cases'] if item['id'] == payload.get('case_id')), None)
        if item is None:
            raise JTError('NOT_FOUND', '教材内にこの案件はありません。', 404)
        edit = None
        if claim != item['facts']['claimed_amount_jpy']:
            edit = {'id': item['id'] + '-trial', 'title': '試算用の申請額',
                    'lines': [f'変更後の宿泊費申請額　{claim:,}円']}
        after = None
        if state['approval']:
            after = assess(approved(draft, state['approval']['role']), item, claim, edit)
        return jsonify(case_id=item['id'], claim_yen=claim, before=assess(baseline, item, claim, edit),
                       after=after, edited_document=edit)
