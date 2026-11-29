"""Render a narrowly scoped lookup using already verified comparison records."""
import re
import unicodedata


def normalized(value):
    return unicodedata.normalize('NFKC', value).casefold()


def transition_requested(question):
    return bool(re.search(r'前後|補足前|変更前|承認前|追加前|変わ|変化|違い|比較|before|after|compare|change|differ', question, re.I))


def handoff_requested(question):
    return bool(re.search(r'次.{0,4}(?:対応|手順|作業|担当)|引き?継ぎ先|引継先|follow.?up|next (?:step|action|owner)|assignee|who (?:handles|takes over)', question, re.I))


def scoped_cards(cards, question, selection):
    from case_aliases import alias_scope
    ids, issue=alias_scope(cards,question,selection)
    if issue:return []
    if ids is not None:return [card for card in cards if card['case_id'] in ids]
    question = normalized(question)
    def mentioned(card):
        for token in (card['case_id'], card['name']):
            if not token:
                continue
            token = normalized(token)
            if re.search(r'(?<![a-z0-9_-])'+re.escape(token)+r'(?![a-z0-9_-])', question):
                return True
        return False
    named = [c for c in cards if mentioned(c)]
    if selection:
        # A selected case never expands the owner's chosen case scope.
        return [c for c in (named or cards) if c['case_id'] == selection]
    return named


def transition(card, ja):
    label = card['name']
    identity=card.get('upload_identity') or {}
    if identity.get('filename') and label not in (identity['filename'],identity['filename'].rsplit('.',1)[0]):
        label += ' (' + identity['filename'] + ')'
    elif not card.get('aliases') and card['case_id'] != label:
        label += ' (' + card['case_id'] + ')'
    trial = '試行' if ja else 'trial '
    return f"{label} ({trial}{card['repeat']}) · {card['before']} → {card['after']}"


def followup_lines(card, ja):
    result = []
    for field, display in (('followup_step', ('Next step', '次の対応')),
                           ('followup_owner', ('Responsible person or team', '次の担当'))):
        item = (card.get('followup') or {}).get(field, {})
        source = next(iter(item.get('sources', [])), {})
        if item.get('value') and source.get('name') and source.get('locator'):
            value = f"{item['value']} ({source['name']}, {source['locator']})"
        elif item.get('conflict'):
            value = '適用された条件の記録が一致せず、要確認' if ja else 'conflicting approved instructions; confirmation required'
        else:
            value = '適用された条件の引継ぎ項目に記録なし' if ja else 'not recorded in the applied rule’s follow-up fields'
        if source.get('role')=='approved_default_followup':
            value += ('［既定の保留の引継ぎ］' if ja else ' [approved default-hold handoff]')
        result.append(display[ja] + ('　' if ja else ': ') + value)
    return result


def limited_answer(cards, data, before, after, result_card, citation_ready):
    ja = data['language'] == 'ja'
    question = data['question']
    if data['selection']['kind'] == 'expense_demo':
        cards = [{**card, 'aliases':[card['name'],card['name'].split()[0]]} for card in cards]
    selected = scoped_cards(cards, question, data.get('case_id'))
    lines = ['Geminiの利用上限に達したため、保存済みの比較記録を表示します。' if ja else
             'The Gemini usage limit has been reached. Showing saved comparison records.']
    output, refs = [], []
    for card in selected[:12]:
        lines.append(transition(card, ja))
        safe_sources = [s for s in card['sources'] if citation_ready(s)]
        item = result_card(card)
        item['sources'] = safe_sources
        hidden_raw = any(s.get('quote') and s['quote'].strip() == item['reason'].strip() and
                         s not in safe_sources for s in card['sources'])
        if hidden_raw:
            item['reason'] = '原文の出典を確認できません。' if ja else 'The source of the passage could not be verified.'
        lines.append(item['reason'])
        if card.get('facts_verified') and re.search(r'記載|記録|不足|入力|値|確認|欠け|未記|違い|missing|field|value|record|differ', question, re.I):
            facts = card['facts']
            values = []
            for field, label in list(card['field_labels'].items())[:12]:
                value = facts.get(field)
                if value is None:
                    value = '記載なし' if ja else 'not recorded'
                elif isinstance(value, bool):
                    value = ('はい' if value else 'いいえ') if ja else ('yes' if value else 'no')
                values.append(str(label) + ('：' if ja else ': ') + str(value))
            if values:
                lines.append(('記録された入力　' if ja else 'Recorded inputs: ') + ('、' if ja else ', ').join(values))
        if handoff_requested(question) and data['selection']['kind'] != 'expense_demo':
            lines.extend(followup_lines(card, ja))
            for detail in card.get('followup',{}).values():
                for citation in detail.get('sources',[]):
                    if citation_ready(citation) and citation not in refs:
                        refs.append(citation)
        output.append(item)
        for s in safe_sources:
            if s not in refs:
                refs.append(s)
    if len(selected) > 12:
        lines.append((f'該当する{len(selected)}試行のうち12試行を表示しました。' if ja else
                      f'Showing 12 of {len(selected)} matching trials.'))
    if not selected:
        lines.append('比較一覧で案件を選ぶと、その案件の保存済みの判断と根拠を確認できます。' if ja else
                     'Select a case in the comparison to read its saved decisions and evidence.')
    return {'method':'record_lookup_capacity','answer':'\n'.join(lines),'cases':output,
            'passages':refs,'approval':None,'before_run_id':before,'after_run_id':after,
            'trace_id':None,'model_version':None}
