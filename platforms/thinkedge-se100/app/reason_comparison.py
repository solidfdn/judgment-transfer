"""Compare two unapproved interpretations of public practice cases with the on-device model."""
import json
import re
import unicodedata
from functools import lru_cache
from pathlib import Path

from adapters.local_ov import obj
from core.models import JTError, digest
from reason_packs.search import witness
from service import ident, now

PACKS = {'masters':'競技の年齢区分', 'expense':'宿泊費の突合（負担内訳を確認済みの例）'}
SIDES = ('predecessor', 'successor')


def load_pack(name):
    if not isinstance(name, str) or name not in PACKS:
        raise JTError('INVALID_INPUT','比較する公開練習を選んでください。')
    return _read_pack(name)


@lru_cache(maxsize=2)
def _read_pack(name):
    return json.loads((Path(__file__).parent / 'reason_packs' / (name + '.json')).read_text(encoding='utf-8'))


class SpeakerNote:
    def __init__(self, text):
        self.text = text

    def prompt(self):
        return json.dumps({'speaker_note':self.text},ensure_ascii=False)


def workspace(service, wid, ctx, *, write=False):
    if service.adapter.mode != 'LOCAL_OV':
        raise JTError('NOT_FOUND','On-device comparison is unavailable.',404)
    ws = service.workspace(wid,ctx)
    if write and ws['frozen']:
        raise JTError('FROZEN','確定済みの評価領域です。',409)
    return ws


def overview(service, wid, ctx):
    ws = workspace(service,wid,ctx)
    records = {}
    for pack, sides in ws.get('reason_read_ids',{}).items():
        records[pack] = {side:service.repo.get('reason_reads',rid) for side,rid in sides.items()}
    comparisons = {pack:service.repo.get('reason_comparisons',rid) for pack,rid in ws.get('reason_comparison_ids',{}).items()}
    return {'reads':records,'comparisons':comparisons,'packs':{
        name:{'label':label,'scope':load_pack(name)['scope'],'sources':load_pack(name)['sources'],
              'practice_cases':load_pack(name)['history'],'outcomes':load_pack(name)['outcomes'],'slots':{k:{'label':s['label'],'choices':s['choices']} for k,s in load_pack(name)['slots'].items()}} for name,label in PACKS.items()}}


def mentions(text, terms):
    value = unicodedata.normalize('NFKC',text).casefold()
    return any(unicodedata.normalize('NFKC',term).casefold() in value for term in terms)


def supports_choice(text, start, end, spec, choice):
    """Require the cited term and its subject to belong to the same statement."""
    terms = spec['markers'][choice]
    scopes = spec.get('scope_markers')
    for clause in re.finditer(r'[^、,。;；.!?！？\n]+', text):
        left, right = max(start, clause.start()), min(end, clause.end())
        if left >= right or not mentions(text[left:right], terms):
            continue
        fragment = clause.group()
        if scopes and not mentions(fragment, scopes):
            continue
        if re.search(r'ではな|でなく|ではありませ|を使わな|を使いませ|を用いな|を基準にしな|を見な|を見ませ|\b(?:not|never)\b', fragment, re.I):
            continue
        return True
    return False


def read_note(service, wid, body, ctx):
    ws = workspace(service,wid,ctx,write=True)
    name, side, text = body.get('pack'), body.get('side'), body.get('text')
    pack = load_pack(name)
    if side not in SIDES or not isinstance(text,str) or not 1 <= len(text.strip()) <= 1600:
        raise JTError('INVALID_INPUT','前任・後任を選び、本人の判断理由を1〜1,600文字で記録してください。')
    # The model sees only this speaker and the allowed vocabulary. Known decisions and
    # the other person's words are used exclusively by the later comparison.
    terms = {key:{'label':spec['label'],'choices':spec['choices']} for key,spec in pack['slots'].items()}
    item = {key:obj(choice={'enum':list(spec['choices'])}, quote={'type':'string','minLength':1})
            for key,spec in terms.items()}
    schema = {'anyOf':[obj(question={'type':'string','minLength':1,'maxLength':200}), obj(bindings=obj(**item))]}
    previous = ws.get('reason_read_ids',{}).get(name,{}).get(side)
    # A completed job against the same input may be reopened independently of other speakers.
    source_hash = digest(text.encode())
    rid = ident('reason',ctx)
    old = service.repo.get('reason_reads',rid)
    if old:
        if (old['workspace_id'],old['pack'],old['side'],old['source_hash']) != (wid,name,side,source_hash):
            raise JTError('IDEMPOTENCY_CONFLICT','別の説明が同じ依頼番号を使用しています。',409)
        return old
    instruction = ('本人が使った判断基準を読み取る。規程として正しいかは判定しない。範囲が不明なら、'
        '本人に一問だけ日本語で質問する。二競技がある場合、一方だけの説明を双方に拡張しない。'
        '全項目を特定できた場合のみ、選択肢のIDと、この人の文中で一意の逐語引用を返す。'
        '業務項目と選択肢 '+json.dumps(terms,ensure_ascii=False,separators=(',',':')))
    answer,trace = service.adapter.generate('read_judgment_reason',instruction,schema,SpeakerNote(text),220,timeout=90)
    result = {'read_id':rid,'workspace_id':wid,'pack':name,'pack_hash':digest(pack),'side':side,
              'text':text,'source_hash':source_hash,'created_at':now(),'trace_id':trace['trace_id'],
              'elapsed_ms':trace.get('elapsed_ms'), 'state':'needs_clarification'}
    if 'question' in answer:
        result['question'] = answer['question']
    else:
        bindings = {}
        for slot,item in answer['bindings'].items():
            quote = item['quote']
            at = text.find(quote)
            spec = pack['slots'][slot]
            if (not quote.strip() or at<0 or text.find(quote,at+1)>=0
                    or not supports_choice(text,at,at+len(quote),spec,item['choice'])):
                result['question'] = pack['slots'][slot]['label']+'について、判断に使う条件を原文で教えてください。'
                break
            bindings[slot]={'choice':item['choice'],'quote':quote,'start_cp':at,'end_cp':at+len(quote),
                            'quote_hash':digest(quote.encode())}
        else:
            result.update(state='unconfirmed',bindings=bindings)
    wk,rk=('workspaces',wid),('reason_reads',rid)
    def commit(values):
        w=values[wk]
        if w['frozen'] or w.get('reason_read_ids',{}).get(name,{}).get(side)!=previous:
            raise JTError('VERSION_CONFLICT','判断理由が更新されました。現在の記録を開いてください。',409)
        w.setdefault('reason_read_ids',{}).setdefault(name,{})[side]=rid
        w.get('reason_comparison_ids',{}).pop(name,None)
        values[rk]=result
        return result
    return service.repo.atomic([wk,rk],commit)


def bound_rules(pack, record):
    slots=pack['slots']
    bindings=record['bindings']
    def substitute(value):
        if isinstance(value,list):
            return [substitute(v) for v in value]
        if isinstance(value,dict):
            if set(value)=={'binding'}:
                key=value['binding']
                return slots[key]['values'][bindings[key]['choice']]
            return {k:substitute(v) for k,v in value.items()}
        return value
    rules=substitute(pack['templates'])
    for rule in rules:
        rule['refs']=[record['read_id']+'/'+ref.split(':',1)[1] if ref.startswith('binding:') else ref
                      for ref in rule['refs']]
    return rules


def compare(service, wid, body, ctx):
    ws=workspace(service,wid,ctx,write=True)
    name=body.get('pack')
    pack=load_pack(name)
    ids=body.get('reads')
    if (body.get('confirmed') is not True or not isinstance(ids,dict) or set(ids)!=set(SIDES)
            or ws.get('reason_read_ids',{}).get(name)!=ids):
        raise JTError('CONFIRMATION_REQUIRED','現在の二人分の原文と解釈を確認してください。',409)
    records={side:service.repo.get('reason_reads',ids[side]) for side in SIDES}
    if any(not r or r['workspace_id']!=wid or r['pack_hash']!=digest(pack) or
           r['side']!=side or r['state']!='unconfirmed' for side,r in records.items()):
        raise JTError('CLARIFICATION_REQUIRED','不足する説明を本人に確認してください。',409)
    hypotheses={side:bound_rules(pack,r) for side,r in records.items()}
    result=witness(pack,hypotheses,pack['history'])
    cid=ident('difference',ctx)
    saved={'comparison_id':cid,'workspace_id':wid,'pack':name,'pack_hash':digest(pack),'reads':ids,
           'recorded_at':now(),'practice_history':pack['history'],'result':result}
    wk,ck=('workspaces',wid),('reason_comparisons',cid)
    def commit(values):
        w=values[wk]
        if w['frozen'] or w.get('reason_read_ids',{}).get(name)!=ids:
            raise JTError('VERSION_CONFLICT','判断理由が更新されました。再度確認してください。',409)
        values[ck]=saved
        w.setdefault('reason_comparison_ids',{})[name]=cid
        return saved
    return service.repo.atomic([wk,ck],commit)
