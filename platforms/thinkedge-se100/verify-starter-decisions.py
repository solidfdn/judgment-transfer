"""Compare the current starter kits with explicit, reviewed reference conditions."""
from core.models import digest, validate_case
from fresh_check import assessment
from help_center import CONTENT

SIGNER = 'human:test-reviewer'


def condition(field, value, operator='eq'):
    return {'field_id':field,'operator':operator,'value':value}


def stable_boolean(field, value):
    return [condition(field, True, 'exists'), condition(field, value)]


def verify(kit_id, fields, labels, cases, rules, exception_conditions):
    kit = CONTENT['ja']['kits'][kit_id]
    documents = kit['documents']
    source_ids = {key:'src_'+str(i+1).zfill(32) for i,key in enumerate(('procedure','default','explanation'))}
    sources = {source_ids[key]:{'name':documents[key]['filename']} for key in source_ids}
    hashes = {source_ids[key]:digest(documents[key]['text'].encode()) for key in source_ids}

    def make_rule(priority, doc, line, outcome, all_conditions, any_conditions):
        source_id = source_ids[doc]
        quote = documents[doc]['text'].splitlines()[line-1]
        return {'rule_id':'rule_'+str(priority),'priority':priority,'statement':quote,
                'action_id':outcome,'when':{'all':all_conditions,'any':any_conditions},
                'source_refs':[{'source_id':source_id,'version_hash':hashes[source_id],
                                'locator':'line:'+str(line),'quote':quote}], 'approved_by':SIGNER}

    domains = []
    for version in (0,1):
        conditions = [make_rule(*rule) for rule in rules]
        if version:
            conditions.append(make_rule(1,'explanation',1,'proceed',exception_conditions,[]))
        domain = {
            'schema_version':'1.0','domain_id':kit_id.replace('-','_'),'version':version,
            'title':kit['title'],'goal':kit['intro'],'state_fields':[{'field_id':'phase','type':'string','label':'phase','description':'Starting phase','required':False}],
            'input_fields':[{'field_id':field,'type':'number' if field=='elapsed' else 'boolean',
                             'label':field,'description':field,'required':True} for field in fields],
            'actions':[{'action_id':key,'label':value,'description':value,'terminal':True,'effects':[],
                        'disposition':'PROPOSE' if key=='proceed' else 'HOLD'} for key,value in labels.items()],
            'rules':conditions,'default_action_id':'default','source_hashes':hashes,
        }
        domains.append(domain)

    def cast(cell):
        return {'あり': True,'なし':False,'不明':None}.get(cell) if not cell.endswith('分') else int(cell[:-1])

    records = cases + [[row[0], tuple(cast(cell) for cell in row[1:])] for row in kit['new_cases']]
    expectations = {row[0]:row[1:3] for row in kit['answers']}
    for case_id, facts in records:
        assert case_id in expectations
        for domain in domains:
            case = {'case_id':case_id,'domain_id':domain['domain_id'],'split':'dev','stratum':'normal',
                    'facts':dict(zip(fields,facts,strict=True)),'raw_text':case_id,'initial_state':{}}
            validate_case(case,domain)
            approval = {'record_id':'approval-test','recorded_at':'2026-11-30T00:00:00Z',
                        'reviewer_name':'検証責任者','record_hash':'f'*64}
            result = assessment(domain,case,approval,sources)
            expected = expectations[case_id][domain['version']]
            assert result['completion']['status']=='completed' and result['action_label']==expected, (
                case_id,domain['version'],expected,result['action_label'])
            assert result['source_refs']
            if domain['version']==1 and case_id in ('K-102','K-202','I-102'):
                assert result['source_refs'][0]['name'] == documents['explanation']['filename']
    print(f'PASS {kit["title"]} {len(records)}件の前後判定と例外の出典（明示した参照条件）')


def main():
    verify('key-return',('key','received','alternative','checked','elapsed'),
           {'proceed':'返却記録を締める','hold':'確認待ち','default':'既定の保留'},
           [['K-101',(True,True,False,False,9)],['K-102',(True,False,True,True,12)],
            ['K-103',(True,False,True,False,17)],['K-104',(False,True,True,True,21)]],
           [(2,'procedure',3,'proceed',stable_boolean('key',True)+stable_boolean('received',True),[]),
            (3,'procedure',4,'hold',[],[condition('key',False),condition('received',False)])],
           stable_boolean('key',True)+stable_boolean('received',False)+stable_boolean('alternative',True)+
           stable_boolean('checked',True)+[condition('elapsed',True,'exists'),condition('elapsed',30,'lte')])
    verify('invoice-routing',('supplier','delivered','repeated','agreement','distinct'),
           {'proceed':'承認へ回す','hold':'確認待ち','default':'既定の保留'},
           [['I-101',(True,True,False,False,None)],['I-102',(True,True,True,True,True)],
            ['I-103',(True,True,True,True,None)],['I-104',(True,False,False,False,None)]],
           [(2,'procedure',3,'proceed',stable_boolean('supplier',True)+stable_boolean('delivered',True)+
             stable_boolean('repeated',False),[]),
            (3,'procedure',4,'hold',[],[condition('supplier',False),condition('delivered',False),
                                         condition('repeated',True)])],
           stable_boolean('supplier',True)+stable_boolean('delivered',True)+stable_boolean('repeated',True)+
           stable_boolean('agreement',True)+stable_boolean('distinct',True))
    print('SE100_STARTER_RULE_VERIFY=PASS')


if __name__=='__main__':
    main()
