"""Explicit import of declarative conditions against the original materials."""
import copy
import uuid

from core.models import JTError, check, digest
from draft_condition_review import require_review

DRAFT_FORMAT = 'jt-workflow-draft/1'
GUIDANCE_FORMAT = 'jt-owner-guidance/1'


def invalid(en, ja):
    return JTError('CONDITION_FILE_INVALID', ja + ' / ' + en, 422)


def source_refs(domain):
    if domain.get('default_handoff'):
        yield domain['default_handoff']['source_ref']
    for rule in domain['rules']:
        yield from rule['source_refs']


def base_fingerprint(domain):
    # Workspace IDs, signatures and the version counter vary on a fresh import.
    base = copy.deepcopy(domain)
    for ref in source_refs(base):
        ref['source_id'] = ref['version_hash']
    base['source_hashes'] = sorted(base['source_hashes'].values())
    for rule in base['rules']:
        rule['approved_by'] = None
    base.pop('version')
    return digest(base)


def import_draft(packet, sources):
    if not isinstance(packet, dict) or packet.get('format') != DRAFT_FORMAT:
        raise invalid('Choose a JT workflow draft file.', 'JTの判断条件ファイルを選んでください。')
    domain = copy.deepcopy(packet.get('domain'))
    check('DomainSpec', domain)
    old = domain['source_hashes']
    current = {source['source_id']:source['version_hash'] for source in sources}
    if sorted(current.values()) != sorted(old.values()):
        raise invalid('The set of source versions differs from the saved workflow.',
                      '保存時と資料の内容または構成が異なります。元の資料を確認してください。')
    by_hash = {}
    for sid, hashed in current.items():
        by_hash.setdefault(hashed, []).append(sid)
    for ref in source_refs(domain):
        sid, hashed = ref['source_id'], ref['version_hash']
        if old.get(sid) != hashed:
            raise invalid('Citation does not match its source version.', '引用と元資料の版が一致しません。')
        if current.get(sid) == hashed:
            continue
        if len(by_hash[hashed]) != 1:
            raise invalid('Two files have identical contents and ambiguous references.',
                          '同じ内容の資料が複数あり、引用先を特定できません。')
        ref['source_id'] = by_hash[hashed][0]
    domain['source_hashes'] = current
    for rule in domain['rules']:
        rule['approved_by'] = None
    return domain


def import_guidance(packet, domain, source):
    if not isinstance(packet, dict) or packet.get('format') != GUIDANCE_FORMAT:
        raise invalid('Choose a JT guidance file.', 'JTの補足条件ファイルを選んでください。')
    if (packet.get('base_fingerprint') != base_fingerprint(domain)
            or packet.get('human_text_sha256') != source['version_hash']):
        raise invalid('The approved conditions or the entered explanation differ from the saved guidance.',
                      '現在の承認条件または入力した補足の本文が、保存時の内容と異なります。')
    rules = copy.deepcopy(packet.get('rules'))
    if not isinstance(rules, list) or not rules:
        raise invalid('Guidance must contain at least one rule.', '補足する条件を1件以上指定してください。')
    for rule in rules:
        check('Rule', rule)
        for ref in rule['source_refs']:
            if (ref['source_id'] != 'explanation' or ref['version_hash'] != source['version_hash']
                    or ref['locator'] != 'human:1'):
                raise invalid('Cite the entered explanation in each guidance rule.',
                              '追加・変更する各条件に、入力した補足の原文を指定してください。')
            ref['source_id'] = source['source_id']
        rule['approved_by'] = None
    require_review(domain, rules)
    return {'rules':rules}


def guidance_trace(repo, result, source):
    trace = {'trace_id':'trace_' + uuid.uuid4().hex, 'mode':'HUMAN_IMPORT', 'purpose':'draft_rules',
             'settings':{'method':'source_bound_guidance_file'}, 'source_hashes':{source['source_id']:source['version_hash']},
             'result':result, 'attempts':[]}
    repo.put('traces', trace['trace_id'], trace)
    return trace
