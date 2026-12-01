"""Prove source-bound field reading on an ordinary case outside the starter kits."""
import argparse
import json
from time import monotonic
from unittest.mock import patch

from core.models import digest
from main import create_app


def definitions(rows):
    return [dict(zip(('field_id','type','label','description'),row,strict=True)) for row in rows]


def main(guards_only=False):
    service = create_app(testing=True).extensions['jt']
    adapter = service.adapter

    def read(text, fields):
        raw = text.encode()
        sha = digest(raw)
        service.blobs.put(sha, raw, 'text/plain')
        source = {'source_id':'reading-'+sha[:24], 'blob_id':sha, 'version_hash':sha,
                  'mime':'text/plain','name':'inspection.txt','human':False}
        result,trace = adapter.read_fields(fields,[source])
        for item in result['observations']:
            for ref in item['source_refs']:
                assert ref['source_id'] == source['source_id'] and ref['version_hash'] == sha and ref['quote'] in text
        return {item['field_id']:item for item in result['observations']}, trace

    fields = definitions([
        ('check','boolean','装置確認','装置確認'), ('quantity','number','測定量','測定量'),
        ('inspector','string','確認者','確認者'), ('minutes','number','待機分数','待機分数')])
    report = '新規装置の受付です。\n測定量: 0\n確認者: Mori\n待機分数は7分です。'
    def unavailable_fields(prompt, shape, limit):
        # The original establishes the number, the zero and the name without the model.
        assert list(shape['properties']) == ['check'], shape
        assert '装置確認' in prompt
        assert '"inspector":' not in prompt and '"quantity":' not in prompt
        assert limit < 90, limit
        if 'quote' in shape['properties']['check']['properties']:
            return '{"check":{"value":null,"quote":""}}', 1
        return '{"check":{"v":null,"s":0}}', 1

    with patch.object(adapter,'processor',side_effect=unavailable_fields):
        normal,_ = read(report,fields)
        assert [(normal[key]['status'],normal[key]['value']) for key in ('check','quantity','inspector','minutes')] == [
            ('UNRESOLVED',None),('OBSERVED',0),('OBSERVED','Mori'),('OBSERVED',7)],normal

    def propose(text, field, value, index):
        key = field['field_id']

        selection = json.dumps({key: {'v': value, 's': index}}, ensure_ascii=False)
        with patch.object(adapter,'processor',return_value=(selection, 1)):
            return read(text, [field])[0][key]

    pressure = definitions([('p','number','current measured pressure','Measured current pressure in bar.')])[0]
    for statement, status in (
        ('The latest pressure gauge showed 7 kPa.', 'UNRESOLVED'),
        ('The latest pressure gauge showed 7 bar.', 'INFERRED'),
        ('The latest pressure gauge showed 7 bar or 7 MPa.', 'UNRESOLVED'),
    ):
        result = propose(statement,pressure,7,1)
        assert result['status']==status, (statement,result)
    guard = definitions([('guard','boolean','保護ガード','現在の点検でガードが取り付けられているか。')])[0]
    for text, index, status in (
        ('At last month’s inspection the guard was attached.', 1, 'UNRESOLVED'),
        ('If a guard is installed, the guard will be attached.', 1, 'UNRESOLVED'),
        ('前回の点検で保護ガードが取り付けられていた。', 1, 'UNRESOLVED'),
        ('At today’s inspection the guard was attached.', 1, 'INFERRED'),
        ('The guard status is unknown.', 1, 'UNRESOLVED'),
        ('The pressure gauge works. The guard is attached.', 1, 'UNRESOLVED'),
        ('The pressure gauge works. The guard is attached.', 2, 'INFERRED'),
        ('The guard is attached.', 0, 'UNRESOLVED'),
    ):
        result = propose(text,guard,True,index)
        assert result['status']==status, (text,result)
    bill = definitions([('staged_billing','boolean','staged billing agreement','Whether this agreement applies.')])[0]
    wording = 'The invoice number was used before and the staged billing agreement is active.'
    result = propose('Supplier and delivery are verified. '+wording,bill,True,2)
    assert result['status']=='INFERRED' and result['source_refs'][0]['quote']==wording, result
    person = definitions([('inspector','string','inspector name','The current inspector name.')])[0]
    assert propose('The inspector name is Morrison.',person,'Mori',1)['status']=='UNRESOLVED'
    assert propose('The inspector name is Morrison.',person,'Morrison',1)['status']=='INFERRED'
    verification = definitions([('delivery_verified','boolean','納品の確認済み記録','今の納品の確認済み記録があるか。')])[0]
    exact = '取引先と納品は確認済み。契約はなく、前回納品との照合記録もない。'
    with patch.object(adapter,'processor',side_effect=AssertionError('Original establishes the value directly')):
        rows,trace=read(exact,[verification])
        assert rows['delivery_verified']['value'] is True and rows['delivery_verified']['status']=='INFERRED'
        assert rows['delivery_verified']['source_refs'][0]['quote']=='取引先と納品は確認済み。'
        unknown,_=read(exact.split('。')[1]+'。',[verification])
        assert unknown['delivery_verified']['status']=='UNRESOLVED'
    print('PASS 原文の文番号・出典、未確定項目だけの推論、原文にある0、単位違い・別対象・過去・仮定・未記録の境界（試験応答）',flush=True)
    if guards_only:
        print('SE100_NARRATIVE_GUARDS=PASS', flush=True)
        return

    # This independent case is read using one genuine on-device model call.
    document=('At last month’s inspection the guard was attached and the pressure was 9 bar. '
              'At today’s inspection the guard was absent. The current pressure is 4 bar. '
              'The operator signature box is blank. The maker and pump serial number were verified today. '
              'The workshop has not said whether a supervisor was present.')
    fields=definitions([
        ('guard_attached','boolean','guard attached','Whether the guard is attached today.'),
        ('pressure_bar','number','current pressure','Measured current pressure in bar.'),
        ('operator_signature_recorded','boolean','operator signature','Whether an operator signature is recorded on today’s form.'),
        ('serial_verified','boolean','serial verification','Whether the serial number was verified today.'),
        ('supervisor_present','boolean','supervisor present','Whether the supervisor was present during today’s inspection.'),
        ('coolant_temperature','number','coolant temperature','Measured current coolant temperature.')])
    expected = (False,4,False,True,None,None)
    start=monotonic()
    result,trace=read(document,fields)
    assert trace['mode']=='LOCAL_OV' and len(trace['attempts'])==1 and trace['attempts'][0]['status']=='SUCCEEDED',trace
    for field,truth in zip(fields,expected,strict=True):
        value=result[field['field_id']]
        assert value['value']==truth and type(value['value']) is type(truth), (field['field_id'],value,truth)
        assert value['status']==('UNRESOLVED' if truth is None else 'INFERRED'),value
    print(f'PASS 機内7B・ポンプ点検の自由文。原文付き候補4項目、未確定2項目、過去の数値を除外 ({monotonic()-start:.2f}秒)',flush=True)
    print('SE100_NARRATIVE_FIELDS=PASS',flush=True)


if __name__=='__main__':
    parser = argparse.ArgumentParser()
    parser.add_argument('--guards-only', action='store_true')
    main(parser.parse_args().guards_only)
