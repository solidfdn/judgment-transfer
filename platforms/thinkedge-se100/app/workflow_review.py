"""Flag circular inputs before approval and identify literal, pre-existing records."""
import re
import unicodedata

VERDICT = re.compile(r'\b(accepted|acceptance|eligible|eligibility|compliant|compliance|valid|validity|permitted|permission|allowed|matches|matched|matching)\b', re.I)
JA_VERDICT = re.compile(r'一致|適格|適合|妥当|合否|許可の可否|受理可否|有効(?:性|か|判定|$)')
# A record label and an existing record declaration must occur in the same
# sentence. A rule saying "if X matches" does not declare a recorded result.
# Each match returns only the expression denoting the entries in the source.
# An unrelated clause mentioning a field elsewhere in the quote cannot qualify.
CARRIER = r'(?:台帳|帳票|照合票|申請書|原票|資料|記録表|フォーム|システム|記録|票|欄)'
ENTRY_SPANS = tuple(re.compile(pattern, re.I) for pattern in (
    r'(?:入力|記録|記載|収集|読取|読み取り|照合)(?:する)?(?:[0-9０-９一二三四五六七八九十百]+(?:つの|個の|件の|種類の)?)?(?:項目|欄)(?:として|には|は|が|に|[：:])\s*(?P<entries>.+)',
    r'^(?P<entries>[^:：]+?)を個別に記録する$',
    CARRIER+r'(?:には|に|では|の)(?P<entries>.+?)(?:を|が|は)(?:それぞれ)?(?:記録|記載|登録|保存|転記|表示|明記|列挙|載)',
    CARRIER+r'(?:に(?:は)?)(?:既に|あらかじめ|予め)?(?:記録|記載|登録)(?:済みの|された|されている)(?P<entries>.+)',
    CARRIER+r'(?:に(?:は)?|の)(?P<entries>[^、,]+?)(?:チェック)?欄(?:が|は|で|に|の|[：:])',
    r'(?P<entries>[^、,]+?)(?:は|が)(?:既に|あらかじめ|予め)?'+CARRIER+r'に(?:記録|記載|登録)(?:済|され|してある)',
    r'\b(?:form|ledger|register|log|report|record|sheet|source document)\s+(?:already\s+)?(?:lists?|records?|shows?|contains?|states?|includes?|captures?)\s+(?P<entries>.+)',
    r'\b(?:input|recorded|existing|source)\s+(?:fields?|columns?|values?|entries|statuses)\s*(?:include[sd]?|are|[:=])\s*(?P<entries>.+)',
    r'(?P<entries>.+?)\s+(?:is|are|was|were)\s+(?:already\s+|explicitly\s+)?(?:recorded|entered|logged|stated|listed|marked)\b',
    r'\b(?:check\s?box|tick box|column|field)\s+(?:labelled|labeled|named|called)\s+(?P<entries>.+)',
    r'(?P<entries>.+?)\s+(?:check\s?box|tick box)\s+(?:on|in|from)\s+',
))
NOT_INPUT = re.compile(
    r'場合|ならば?|であれば|ときは|したら|であれ|のとき|と判定|と判断|とみな|判断(?:し|する)|判定(?:し|する)|(?:照合|審査|比較|判定|承認)(?:した|の|作業の)?(?:結果を|後に?)|(?:確認|判定|照合|判断|計算)(?:して|し[、,]|後)|(?:記載|記録|登録)(?:しない|しません|せず|していな|されていな|がな[いく])|'
    r"\b(?:if|unless|determine|calculate|decide|infer|compare|upon|after|never|not|doesn.t)\b",
    re.I,
)
LEGACY_CHECKBOX = re.compile(r'\b(copy|read|transcribe)\b.*\b(checkbox|check box|tick box)\b', re.I)


def name_of(field):
    words = re.sub(r'([a-z])([A-Z])', r'\1 \2', field['field_id'])
    return words.replace('_', ' ').replace('-', ' ')


def judgment_input(field):
    name = name_of(field) + ' ' + field['label']
    return bool(VERDICT.search(name) or JA_VERDICT.search(field['label'])) and (
        field['type'] == 'boolean' or bool(re.match(r'^(is|can|meets|passes)\b', name, re.I)))


def normalized(text):
    text = unicodedata.normalize('NFKC', text).casefold()
    text = re.sub(r'(?<=[ぁ-龯])(?:の|が|は)(?=[ぁ-龯])', '', text)
    if re.search('[ぁ-龯]', text):
        return re.sub(r'[^\w]+|_', '', text)
    return ' '.join(re.findall(r'[a-z0-9]+', text))


def field_aliases(field):
    label = re.sub(r'[（(][^）)]*[）)]', '', field['label']).strip()
    bare = re.sub(r'(?:しているか(?:どうか)?|したか(?:どうか)?|の?有無|の?状況|の?フラグ|フラグ|の?結果|の?状態)$', '', label)
    # English field IDs can be in another language than their display labels.
    words = re.sub(r'^(?:(?:is|was|recorded)\s+)+', '', name_of(field), flags=re.I)
    # A verdict-like ID cannot become a different quoted fact simply by
    # relabelling it (e.g. changing "is eligible" to "quantity").
    aliases = {words}
    if VERDICT.search(label) or JA_VERDICT.search(label):
        aliases.update((label,bare))
    return {normalized(a) for a in aliases if len(normalized(a)) >= 2}


def named_in(alias, sentence):
    if re.search('[ぁ-龯]', alias):
        return alias in normalized(sentence)
    # Match English words, preserving the distinction between valid/invalid
    # and eligible/ineligible, even inside bilingual source material.
    terms = ' '.join(re.findall(r'[a-z0-9]+', unicodedata.normalize('NFKC', sentence).casefold()))
    return ' '+alias+' ' in ' '+terms+' '


def statements(text):
    return (part.strip() for part in re.split(r'[。；;!?！？\n]|(?<=[A-Za-z0-9])\.(?=\s|$)', text) if part.strip())


def record_evidence(domain, observations, literal_sources):
    """Find a literal source passage for each verdict-like input declaration.

    Rule quotes and observed extraction quotes were checked by the service.
    Source fallbacks yield exact text and locations from the same source version.
    """
    pending = {f['field_id']: field_aliases(f) for f in domain['input_fields'] if judgment_input(f)}
    found = {}
    if not pending:
        return found
    hashes = domain['source_hashes']

    def read(reference):
        if reference.get('version_hash') != hashes.get(reference.get('source_id')) or not reference.get('version_hash'):
            return
        for sentence in statements(reference.get('quote', '')):
            if len(sentence) > 4000 or NOT_INPUT.search(sentence):
                continue
            for clause in re.split(r'(?:だが|ですが|一方|ただし|ものの|けれども|\bbut\b|\bwhereas\b|\bwhile\b)', sentence, flags=re.I):
                for pattern in ENTRY_SPANS:
                    match = pattern.search(clause)
                    if match:
                        for fid, aliases in list(pending.items()):
                            if any(named_in(alias, match['entries']) for alias in aliases):
                                found[fid] = dict(reference, quote=sentence)
                                del pending[fid]
            if not pending:
                break

    for rule in domain.get('rules', ()):
        for ref in rule.get('source_refs', ()):
            read(ref)
    for observation in observations:
        if observation.get('status') == 'OBSERVED':
            for ref in observation.get('source_refs', ()):
                read(ref)
    if pending:
        for ref in literal_sources():
            read(ref)
            if not pending:
                break
    return found


def input_issues(domain, verified_records=None):
    issues = []
    for field in domain['input_fields']:
        fid, label = field['field_id'], field['label']
        description = field.get('description', '')
        # The context-free compatibility helper describes a declared checkbox.
        # Every service path supplies its own verified records, including {}.
        recorded = (fid in verified_records if verified_records is not None
                    else bool(LEGACY_CHECKBOX.search(description)))
        if judgment_input(field) and not recorded:
            issues.append({'code':'INPUT_IS_DECISION', 'field_id':fid,
                'message':label+' asks for a judgment. Use the stated document values and express the decision in the conditions.',
                'message_ja':'「'+label+'」が資料に記録済みの項目かを確認してください。記録済みの場合は、資料名と項目名が分かる説明を追加してください。この業務で照合・判断する場合は、比較元の値を入力にして条件案を作り直してください。'})
        if field['type'] == 'number' and re.search(r'\b(marked|only if|only when)\s+["\x27]?(paid|approved|accepted)\b', description, re.I):
            issues.append({'code':'CONDITIONAL_INPUT', 'field_id':fid,
                'message':label+' combines a numeric value and a status. Read them separately, then check the status in the conditions.',
                'message_ja':'「'+label+'」には数値と状態が含まれています。数値と状態を別々に読み取り、判断条件で状態を確認してください。'})
    return issues
