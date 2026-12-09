"""Read the original folios with local AI and verify applicable procedure citations."""
import re

from adapters.json_wire import pattern
from core.models import JTError
from domestic_expense import assess, materials, original_ref, as_citation

PASSAGE_TIMEOUT_SECONDS = 60


def mismatch():
    return JTError('PASSAGE_UNVERIFIED', '機内AIの読み取りと原本の記載を照合できませんでした。', 422)


class HotelFolios:
    def __init__(self, cases):
        self.folios = {}
        for letter, case in cases:
            doc_id, _ = case['fact_refs']['employee_payment_amount_jpy']
            self.folios[letter] = next(doc for doc in case['documents'] if doc['id'] == doc_id)

    def prompt(self):
        return '\n\n'.join(f'案件 {letter}｜{document["title"]}\n' + '\n'.join(document['lines'])
                           for letter, document in self.folios.items())

    def verify(self, letter, case, reading):
        document = self.folios[letter]
        _, amount_row = case['fact_refs']['employee_payment_amount_jpy']
        status_doc, status_row = case['fact_refs']['employee_payment_status']
        amount_match = re.fullmatch(r'本人カード支払額　((?:[0-9]+|[0-9]{1,3}(?:,[0-9]{3})+)円|記載なし)', document['lines'][amount_row - 1])
        status_match = re.fullmatch(r'本人カード決済　(決済完了|記載なし)', document['lines'][status_row - 1])
        if status_doc != document['id'] or not amount_match or not status_match:
            raise mismatch()

        amount_text, status_text = amount_match[1], status_match[1]
        amount = None if amount_text == '記載なし' else int(amount_text[:-1].replace(',', ''))
        paid = status_text == '決済完了'
        expected = {'amount': amount, 'paid': int(paid)}
        if reading != expected:
            raise mismatch()

        verified = {'employee_payment_amount_jpy': amount, 'employee_payment_status': 'PAID' if paid else None}
        if any(value != case['facts'][key] for key, value in verified.items()):
            raise mismatch()
        return {**case, 'facts': {**case['facts'], **verified}}


def select_passages(adapter, revision):
    from adapters.local_ov import LocalModel

    if adapter.mode != 'LOCAL_OV':
        raise JTError('LOCAL_REQUIRED', 'この照合にはSE100の機内AIを使用します。', 503)
    if isinstance(adapter.processor, LocalModel) and not adapter.processor.ready:
        raise JTError('MODEL_UNAVAILABLE', 'SE100で機内モデルを読み込めません。', 503, True)
    pack, baseline, _, _ = materials()
    case_ids = ('JP-002', 'JP-003')
    by_id = {case['id']: case for case in pack['cases']}
    pair = list(zip('ab', (by_id[key] for key in case_ids), strict=True))
    evidence = HotelFolios(pair)
    instruction = (
        '案件aと案件bの宿泊精算明細を別々に読みます。'
        '「本人カード支払額」に円の金額が書かれていれば、amountにその数字を整数で入れます。'
        '「記載なし」の場合はamountをnullにします。宿泊料合計・会社事前払いの金額は使いません。'
        '「本人カード決済」が「決済完了」ならpaidは1、「記載なし」なら0です。'
        'それぞれの案件についてamountとpaidを持つJSONを返してください。'
    )
    reading = {'type': 'object', 'properties': {
        'amount': {'type': ['integer', 'null'], 'minimum': 0},
        'paid': {'type': 'integer', 'enum': [0, 1]},
    }, 'required': ['amount', 'paid'], 'additionalProperties': False}
    schema = {'type': 'object', 'properties': {'a': reading, 'b': reading},
              'required': ['a', 'b'], 'additionalProperties': False}
    schema['x-jt-compact-regex'] = pattern(schema)
    result, trace = adapter.generate('domestic_demo_policy_passages', instruction, schema, evidence,
                                     limit=48, timeout=PASSAGE_TIMEOUT_SECONDS)
    policy = pack['policy']
    passages = []
    for letter, case in pair:
        verified_case = evidence.verify(letter, case, result[letter])
        check = assess(baseline, verified_case)
        lines = [ref['line'] for ref in check['refs'] if ref['document_id'] == policy['id']]
        if len(lines) != 1:
            raise mismatch()
        ref = original_ref(policy, lines[0])
        passages.append({'case_id': case['id'], 'name': case['name'],
                         'source': {**as_citation(ref), 'version_hash': ref['version_hash']}})
    return {'method': 'local_openvino', 'revision': revision, 'trace_id': trace['trace_id'],
            'model': trace['settings']['model'], 'elapsed_ms': trace['elapsed_ms'], 'passages': passages}
