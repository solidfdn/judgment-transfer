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


def limited_answer(cards, data, before, after, result_card, citation_ready, *, on_device=False):
    ja = data['language'] == 'ja'
    question = data['question']
    if data['selection']['kind'] == 'expense_demo':
        cards = [{**card, 'aliases':[card['name'],card['name'].split()[0]]} for card in cards]
    selected = scoped_cards(cards, question, data.get('case_id'))
    if on_device:
        lines = ['機内AIで回答の根拠を確認できなかったため、保存済みの比較記録を表示します。' if ja else
                 'The local AI could not verify an answer. Showing the saved comparison records.']
    else:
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
    return {'method':'record_lookup_local' if on_device else 'record_lookup_capacity','answer':'\n'.join(lines),'cases':output,
            'passages':refs,'approval':None,'before_run_id':before,'after_run_id':after,
            'trace_id':None,'model_version':None}

# These whole-question forms request only the saved decisions and their reasons.
# Anything with additional filters, hypotheticals, source attribution or fields
# continues through the comparison planner.
def reason_subjects(question):
    q = normalized(question).replace('’', "'").strip().rstrip('?？!！。．. ').strip()
    q = re.sub(r'\s+', ' ', q)
    who = r'(この案件|この申請|この件|[^、,?!。\n]{1,160}?)'
    person = who + r'(?:さん|氏)?(?:の(?:件|案件|申請))?'
    holding = r'(?:保留|確認待ち)'
    past_or_current = r'(?:のまま|だった|なの|になった|になっている|になりました|でした|です)?'
    why_suffix = r'(?:のですか|ですか|なの|のか|の|か)?'
    finish = r'(?:(?:は)?(?:何(?:ですか)?|なんですか|何でしょうか)|は|を(?:教えて(?:ください)?|説明して(?:ください)?|知りたい))?'
    reason = r'(?:(?:当初|最初|現在|今|補足前|補足後)の?)?(?:保留|確認待ち|判定|判断|対応)(?:になった|となった|だった|のままの|の)?理由'
    patterns = (
        person + r'と' + person + r'の(?:判定の|判断の|対応の)?違い' + finish,
        person + r'と' + person + r'で(?:判定|判断|対応)が違うのは(?:なぜ|どうして)(?:ですか)?',
        r'なぜ' + person + r'は進められて[、,] ?' + person + r'は保留のままだったのですか',
        r"(?:what(?:'s| is) the difference between|compare) " + who + r' and ' + who,
        r"why could " + who + r"'s claim move forward while " + who + r"'s stayed on hold",
        person + r'は(?:現在|今|補足後)(?:でも|も|は)?(?:保留|確認待ち)(?:のまま)?(?:ですか|でしょうか)?',
        person + r'の(?:現在|今|補足後)の(?:判定|判断|状態)(?:は|は何ですか)?',
        r'is ' + who + r"(?:'s claim)? (?:still |currently )?on hold(?: now)?",
        r'どの説明で[、,]? ?' + person + r'の保留が解除されましたか',
        person + r'の' + reason + finish,
        person + r'(?:が|は)' + holding + r'(?:だった|になった)(?:理由' + finish + r'|のは(?:なぜ|どうして)(?:ですか)?)',
        person + r'の保留が解除された理由' + finish,
        person + r'(?:が|は)(?:当初|最初|現在|今|補足前|補足後)?(?:なぜ|どうして)' + holding + past_or_current + why_suffix,
        r'(?:なぜ|どうして)' + person + r'(?:が|は)(?:当初|最初|現在|今|補足前|補足後)?' + holding + past_or_current + why_suffix,
        r'(?:なぜ|どうして)' + holding + past_or_current + why_suffix,
        r"(?:why (?:was|is)|why did) " + who + r"(?:'s claim)? (?:on hold|held|remain on hold|stay on hold|move forward)(?: initially| originally| now| after the guidance| before the guidance)?",
        r'which explanation let ' + who + r"'s claim move forward",
        r'(?:what is|what was) the reason for ' + who + r"'s (?:hold|decision)",
        reason + finish,
        r'(?:why (?:was|is) (?:this|the selected) case on hold|why did (?:this|the selected) case move forward)',
    )
    for pattern in patterns:
        match = re.fullmatch(pattern, q)
        if match:
            return [part.strip() for part in match.groups()]
    return None


def case_reason_answer(cards, data, before, after, result_card, citation_ready):
    subjects = reason_subjects(data['question'])
    if subjects is None:
        return None
    ja = data['language'] == 'ja'
    public = data['selection']['kind'] == 'expense_demo'
    selected = data.get('case_id')
    response = {'method':'record_lookup', 'trace_id':None, 'model_version':None, 'cases':[],
                'passages':[], 'approval':None, 'before_run_id':before, 'after_run_id':after}
    labels = {}
    for card in cards:
        values = [card['case_id'], card['name'], *card.get('aliases', [])]
        if public:
            values.extend(card['name'].split())
        for value in values:
            if value:
                labels.setdefault(normalized(value), set()).add(card['case_id'])
    ids = []
    for subject in subjects:
        if subject in ('この案件', 'この申請', 'この件', 'このケース', '選択中の案件', 'this case', 'the selected case'):
            if not selected:
                return {**response, 'answer': ('比較一覧で対象の案件を選ぶか、質問に案件名を入れてください。' if ja else
                                               'Select a case in the comparison or include its name in your question.')}
            ids.append(selected)
            continue
        matches = labels.get(subject, set())
        if not matches:
            # An unknown simple name requests a missing case. Leave extended phrases
            # (e.g. "Sam's colleague") to the planner, never substitute a similar name.
            if not re.fullmatch(r'[a-z][a-z0-9_-]*(?: [a-z][a-z0-9_-]*)?|[一-龯ァ-ヿ々ー]{1,12}', subject):
                return None
            if any(part in labels for part in subject.split()):
                return None
            return {**response, 'answer': (f'この比較には「{subject}」という案件の記録がありません。' if ja else
                                           f'This comparison has no recorded case named “{subject}”.')}
        if len(matches) > 1 and selected not in matches:
            return {**response, 'answer': ('同じ名前の案件が複数あります。比較一覧で対象を一つ選んでください。' if ja else
                                           'Several cases share this name. Select one in the comparison.')}
        case_id = selected if selected in matches else next(iter(matches))
        if selected and selected != case_id:
            return {**response, 'answer': ('質問に含まれる案件と選択中の案件が異なります。比較一覧から質問してください。' if ja else
                                           'This question includes a case outside your selection. Ask from the full comparison.')}
        ids.append(case_id)
    if not ids and selected:
        ids = [selected]
    if not ids:
        return {**response, 'answer': ('比較一覧で対象の案件を選ぶか、質問に案件名を入れてください。' if ja else
                                       'Select a case in the comparison or include its name in your question.')}
    rows = [c for cid in dict.fromkeys(ids) for c in cards if c['case_id'] == cid]
    lines = []
    for card in rows[:12]:
        item = result_card(card)
        sources = [s for s in card['sources'] if citation_ready(s)]
        if not public:
            for field in card.get('followup', {}).values():
                for s in field.get('sources', []):
                    if s.get('role') == 'approved_default_followup' and citation_ready(s) and s not in sources:
                        sources.append(s)
        if public:
            backed = (card.get('paired_reason_verified') and any(s['role']=='case_document' for s in sources)
                      and any(s['role']!='case_document' for s in sources))
        else:
            backed = ((card.get('condition_verified') and any(s['role'] in ('matched','added_match') for s in sources))
                      or any(s['role']=='approved_default_followup' for s in sources))
        backed = bool(backed and card.get('facts_verified'))
        reason = card['reason'] if backed else ('判断の理由を裏付ける原本をこの比較から確認できません。' if ja else
                                                'This comparison does not establish a source-backed reason for the decision.')
        item.update(reason=reason, sources=sources if backed else [])
        response['cases'].append(item)
        for s in item['sources']:
            if s not in response['passages']:
                response['passages'].append(s)
        name = card['name']
        if sum(c['case_id']==card['case_id'] for c in rows) > 1:
            name += f"（試行{card['repeat']}）" if ja else f" (trial {card['repeat']})"
        state = (f"当初は「{card['before']}」、補足後は「{card['after']}」です。" if ja else
                 f"Originally: {card['before']}. After guidance: {card['after']}.")
        if public:
            prefix = '' if reason.startswith(name + ' ') else name + ('：' if ja else ': ')
            lines.append(f'{prefix}{reason} {state}')
        else:
            detail = ('補足後の根拠：' if ja else 'Reason after guidance: ') + reason
            lines.append((f'{name}：{state} {detail}' if ja else f'{name}: {state} {detail}') +
                         (' 当初の判断理由はこの比較では特定できません。' if ja else
                          ' This comparison does not verify the original reason.'))
    if len(rows) > 12:
        lines.append(f'該当{len(rows)}試行のうち12試行を表示しました。' if ja else
                     f'Showing 12 of {len(rows)} matching trials.')
    return {**response, 'answer':'\n'.join(lines)}

