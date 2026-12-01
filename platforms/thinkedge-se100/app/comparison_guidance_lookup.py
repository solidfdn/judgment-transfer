"""Attribute changed owned decisions only to an added source matched in that recorded run."""
import re
import unicodedata


def guidance_lookup(cards, data, attempted, before, after, result_card, citation_ready):
    if data['selection']['kind'] != 'runs':
        return None
    q = unicodedata.normalize('NFKC',data['question']).casefold().strip().rstrip(' ?!。.')
    if not re.fullmatch(
            r'どの(?:説明|補足)(?:によって|で)[、,]?\s*どの案件の(?:判定|判断|対応)が変わ(?:りましたか|った(?:のですか|のか)?)'
            r'|which (?:explanation|guidance) changed the (?:outcome|decision),? and for which cases', q):
        return None

    ja = data['language'] == 'ja'
    selected_id = data.get('case_id')
    scope = [c for c in cards if not selected_id or c['case_id'] == selected_id]
    changed = [c for c in scope if c['changed']]
    output, refs, lines = [], [], []
    if not changed:
        lines.append('比較できた記録で、判断が変わった案件はありません。' if ja else
                     'None of the paired records shows a change in decision.')
    for card in changed[:12]:
        # owned_comparison checks the signed source version, the matching rules,
        # the after-run receipt, immutable case facts and before/after rule change.
        sources = [s for s in card['sources'] if s['role'] == 'added_match' and citation_ready(s)
                   ] if card.get('condition_verified') and card.get('facts_verified') else []
        item = result_card(card)
        item['sources'] = sources
        name = card['name']
        if card['case_id'] != name:
            name += f" ({card['case_id']})"
        if sum(c['case_id']==card['case_id'] for c in scope) > 1:
            name += f"（試行{card['repeat']}）" if ja else f" (trial {card['repeat']})"
        left, right = card['before'], card['after']
        if left == right and card.get('before_outcome') != card.get('after_outcome'):
            left += f" ({card['before_outcome']})"
            right += f" ({card['after_outcome']})"
        lines.append(f'{name} · {left} → {right}')
        if not sources:
            item['reason'] = ('この変化を説明する追加条件を、判定記録から特定できません。' if ja else
                              'The decision record does not identify added guidance that accounts for this change.')
            lines.append(item['reason'])
        else:
            for s in sources:
                lines.append(f"補足後の判断に適用された説明：「{s['quote']}」（{s['name']}、{s['locator']}）" if ja else
                             f"Guidance matched by the later decision: “{s['quote']}” ({s['name']}, {s['locator']}).")
                if s not in refs:
                    refs.append(s)
        output.append(item)
    if len(changed)>12:
        lines.append(f'判断が変わった{len(changed)}試行のうち12試行を表示しました。' if ja else
                     f'Showing 12 of {len(changed)} changed trials.')
    if not selected_id and attempted > len(scope):
        lines.append(f'{attempted-len(scope)}試行は前後の記録を照合できませんでした。' if ja else
                     f'No verifiable pair was available for {attempted-len(scope)} trials.')
    return {'method':'record_lookup', 'trace_id':None, 'model_version':None,
            'answer':'\n'.join(lines), 'cases':output, 'passages':refs, 'approval':None,
            'before_run_id':before, 'after_run_id':after}
