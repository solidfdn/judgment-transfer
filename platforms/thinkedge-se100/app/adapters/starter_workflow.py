"""Reviewed starter-kit mappings. The original source versions select the mapping."""
from core.models import digest
from help_center import CONTENT

INITIAL_DOCUMENTS = ('procedure', 'default', 'end-point')

PROFILES = {
    'key-return': {
        'keys': ('key_recorded', 'time_recorded', 'substitute_receipt', 'supervisor_confirmed', 'elapsed_minutes'),
        'go': (True, True), 'hold': (False, False), 'exception': (True, False, True, True),
        'ja': {
            'labels': ('鍵番号', '受取時刻', '代替受領票', '当番責任者の確認', '受付までの経過分数'),
            'descriptions': (
                "今回の返却台帳に鍵番号の記載があるか。鍵番号そのものは入力しない。",
                "今回の返却台帳に受取時刻の記載があるか。時刻そのものは入力しない。",
                "今回の案件に代替受領票があるか。",
                "当番責任者が確認した記録が今回の案件にあるか。",
                "受付票に記載された、今回の受付までの経過時間を分単位で記録する。",
            ),
            'actions': ('返却記録を締める', '確認待ち', '既定の保留'),
            'followups': (('総務受付', '保管棚へ鍵を戻す'), ('総務受付', '台帳の未記載項目を調べる'),
                          ('記録管理係', '不明箇所を再照会票に記録する')),
            'exception_step': '保管棚へ鍵を戻す',
        },
        'en': {
            'labels': ('key ID', 'receipt time', 'substitute receipt', 'duty supervisor confirmation', 'elapsed minutes'),
            'descriptions': (
                "Whether a key ID is recorded for this return. Record its presence, not the ID itself.",
                "Whether a receipt time is recorded for this return. Record its presence, not the clock time.",
                "Whether a substitute receipt is present for this return.",
                "Whether confirmation by the duty supervisor is recorded for this return.",
                "Elapsed time to reception for this return, in minutes as stated in the source.",
            ),
            'actions': ('Close the return record', 'Hold for confirmation', 'Default hold'),
            'followups': (('Facilities reception', 'puts the key back on the storage shelf'),
                          ('Facilities reception', 'checks the missing entries in the return register'),
                          ('records clerk', 'enters the unresolved items on a follow-up slip')),
            'exception_step': 'returns the key to the shelf',
        },
    },
    'invoice-routing': {
        'keys': ('supplier_verified', 'delivery_verified', 'number_reused', 'staged_agreement_active', 'distinct_delivery'),
        'go': (True, True, False), 'hold': (False, False, True), 'exception': (True, True, True, True, True),
        'ja': {
            'labels': ('取引先の確認済み記録', '納品の確認済み記録', '請求書番号が既出かどうか',
                       '分割請求契約が有効か', '前回とは別の納品か'),
            'descriptions': (
                "今回の請求書について取引先の確認済み記録があるか。",
                "今回の請求書について納品の確認済み記録があるか。",
                "今回の請求書番号が以前使われた番号か。初出と記載されていれば既出ではない。",
                "今回の請求書について有効な分割請求契約があるか。",
                "今回の納品が前回とは別の納品だと確認できるか。照合結果が不明なら空欄。",
            ),
            'actions': ('承認へ回す', '確認待ち', '既定の保留'),
            'followups': (('経理責任者', '支払の可否を判断する'), ('買掛金担当', '照合を行う'),
                          ('買掛金担当', '根拠がない項目を照会する')),
            'exception_step': '支払の可否を判断する',
        },
        'en': {
            'labels': ('supplier verification', 'delivery verification', 'invoice number was used before',
                       'staged billing agreement is active', 'delivery is distinct'),
            'descriptions': (
                "Whether the supplier has been verified for this invoice.",
                "Whether delivery has been verified for this invoice.",
                "Whether this invoice number has been used previously. A stated first use is not a repeat.",
                "Whether an active staged billing agreement applies to this invoice.",
                "Whether this delivery is distinct from the previous delivery. If no comparison is recorded, leave it unknown.",
            ),
            'actions': ('Route for approval', 'Hold for confirmation', 'Default hold'),
            'followups': (('Finance approver', 'decides whether to approve payment'),
                          ('Accounts Payable', 'follows up'), ('Accounts Payable', 'ask for the missing evidence')),
            'exception_step': 'decides whether to approve payment',
        },
    },
}


def identify(sources):
    hashes = {source['version_hash']: source for source in sources if source['mime'] == 'text/plain'}
    if len(hashes) != len(sources) or len(hashes) != len(INITIAL_DOCUMENTS):
        return None
    for lang, content in CONTENT.items():
        for kit_id, kit in content['kits'].items():
            documents = kit['documents']
            expected = {key: digest(documents[key]['text'].encode()) for key in INITIAL_DOCUMENTS}
            if set(expected.values()) == hashes.keys():
                return kit_id, lang, kit, {key: hashes[hashed] for key, hashed in expected.items()}
    return None


def ref(source, locator, quote):
    return {'source_id': source['source_id'], 'version_hash': source['version_hash'], 'locator': locator, 'quote': quote}


def present(key):
    return {'field_id': key, 'operator': 'exists', 'value': True}


def known(key, value):
    return [present(key), {'field_id': key, 'operator': 'eq', 'value': value}]


def followup(owner, step):
    return {'followup_owner': owner, 'followup_step': step}


def rule(name, priority, action, conditions, sources, handoff):
    return {'rule_id': name, 'priority': priority, 'statement': sources[0]['quote'],
            'when': {'all': conditions, 'any': []}, 'action_id': action, 'source_refs': sources,
            'approved_by': None, **handoff}


def source_review(sources):
    match = identify(sources)
    if match is None:
        return None
    _, _, _, original = match
    passages = {
        'purpose_scope': [('procedure', 'line:1')],
        'required_information': [('procedure', 'line:2')],
        'steps_operations': [('procedure', 'line:3-4')],
        'decision_conditions': [('procedure', 'line:3-4')],
        'exceptions_human_review': [('default', 'line:1'), ('procedure', 'line:4')],
        'completion': [('end-point', 'line:1-2')],
    }
    checks = [{'aspect': aspect, 'status': 'documented',
               'source_refs': [{'source_id': original[key]['source_id'], 'locator': locator}
                               for key, locator in locations]}
              for aspect, locations in passages.items()]
    return {'checks': checks, 'questions': []}


def initial_draft(goal, domain_id, sources):
    match = identify(sources)
    if match is None:
        return None
    kit_id, lang, kit, original = match
    profile = PROFILES[kit_id]
    localized = profile[lang]
    fields = []
    for key, label, description in zip(profile['keys'], localized['labels'], localized['descriptions'], strict=True):
        fields.append({'field_id': key, 'type': 'number' if key == 'elapsed_minutes' else 'boolean',
                       'label': label, 'description': description, 'required': False})

    def original_line(doc, line):
        quote = kit['documents'][doc]['text'].splitlines()[line - 1]
        return ref(original[doc], f'line:{line}', quote)

    go_sources = [original_line('procedure', 3), original_line('end-point', 1)]
    hold_sources = [original_line('procedure', 4), original_line('end-point', 2)]
    go_fields = zip(profile['keys'], profile['go'])
    go, hold, default = [followup(*pair) for pair in localized['followups']]
    rules = [rule('starter_proceed', 2, 'proceed', [cond for key, value in go_fields for cond in known(key, value)],
                  go_sources, go)]
    for index, (key, value) in enumerate(zip(profile['keys'], profile['hold']), 1):
        rules.append(rule(f'starter_hold_{index}', 3, 'hold', known(key, value), hold_sources, hold))
    actions = [{'action_id': name, 'label': label, 'description': label, 'terminal': True,
                'effects': [], 'disposition': 'PROPOSE' if name == 'proceed' else 'HOLD'}
               for name, label in zip(('proceed', 'hold', 'default'), localized['actions'], strict=True)]
    return {'schema_version': '1.0', 'domain_id': domain_id, 'version': 0, 'title': kit['title'],
            'goal': goal or kit['title'], 'input_fields': fields,
            'state_fields': [{'field_id': 'jt_case_state', 'label': 'Status', 'description': 'Case status',
                              'type': 'string', 'required': False}], 'actions': actions,
            'rules': rules, 'default_action_id': 'default',
            'default_handoff': {**default, 'source_ref': original_line('default', 1)},
            'source_hashes': {source['source_id']: source['version_hash'] for source in sources}}


def supplemental_rules(domain, text, source):
    if domain['version'] != 0:
        return None
    originals = [{'source_id': key, 'version_hash': value, 'mime': 'text/plain'}
                 for key, value in domain['source_hashes'].items()]
    match = identify(originals)
    if match is None:
        return None
    kit_id, lang, kit, _ = match
    explanation = kit['documents']['explanation']['text']
    if text.strip().splitlines() != explanation.strip().splitlines():
        return None
    original = initial_draft(domain['goal'], domain['domain_id'], originals)
    current_rules = [{**item, 'approved_by': None} for item in domain['rules']]
    # Earlier approvals used the field label as its description. Accept only that exact historical field set.
    old_fields = [{**f, 'description':f['label']} for f in original['input_fields']]
    if (current_rules != original['rules'] or domain['input_fields'] not in (original['input_fields'], old_fields)
            or domain['actions'] != original['actions']):
        return None
    profile = PROFILES[kit_id]
    conditions = [condition for key, value in zip(profile['keys'], profile['exception'])
                  for condition in known(key, value)]
    if kit_id == 'key-return':
        conditions.extend([present('elapsed_minutes'), {'field_id': 'elapsed_minutes', 'operator': 'lte', 'value': 30}])
    localized = profile[lang]
    quote = text.strip().splitlines()[0]
    reference = ref(source, 'human:1', quote)
    handoff = followup(localized['followups'][0][0], localized['exception_step'])
    return {'rules': [rule('starter_exception', 1, 'proceed', conditions, [reference], handoff)]}
