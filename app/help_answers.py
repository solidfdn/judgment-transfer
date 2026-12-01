"""Retrieve published bilingual help passages without workspace data or model calls."""
import json
import math
import re
import unicodedata
from collections import Counter
from functools import lru_cache
from pathlib import Path

from core import models


CATALOG = Path(__file__).with_name("fixtures") / "help_catalog.json"
EDGE_CATALOG = CATALOG.with_name("help_edge_topics.json")
SUPPLEMENT = CATALOG.with_name("help_supplement.json")
REPOSITORY = "https://github.com/solidfdn/judgment-transfer/blob/"
LANGUAGES = ("en", "ja")

# Search vocabulary only. Responses and evidence links always come from the catalogue.
TOPIC_TERMS = {
    "G01": ("自社の資料で試したい",),
    "G02": ("close my tab", "how to reopen a closed tab"),
    "G03": ("run it locally", "run jt locally", "run local simulation", "ローカルで実行する方法"),
    "Q01": ("a policy leaves an exception unstated", "where does the missing clause come from", "how does Gemini notice an omitted rule", "手順書に明記されていない例外をどう発見", "手順書に書かれていない判断条件を本当に見つけられるのか", "find missing decision rule", "Gemini finds unstated conditions", "discover undocumented rule", "unwritten rule", "missing decision rule", "unstated condition", "tacit knowledge", "暗黙知", "書かれていない条件", "未記載の判断条件を検出", "Geminiが未記載の条件を発見", "未記載の条件", "暗黙知を見つけられる", "暗黙知を本当に見つけられる"),
    "Q02": ("what is judgment transfer", "what is jt", "what is jt used for", "what does jt do", "purpose", "who is it for", "jtとは", "何をする", "誰の判断", "製品概要", "JTの目的", "機能概要", "サービス概要"),
    "Q03": ("fresh review versus saved decisions", "what is computed on stage and what do you replay", "live document reading and recorded case comparison", "実演で新たに処理する部分と保存結果を使う部分", "会場で動く部分と録画を見せる部分", "live demo", "live versus recorded", "prerecorded", "ライブ実演", "会場で実演する部分", "録画", "デモのどこがライブ"),
    "Q04": ("differentiation", "what makes jt different", "difference from rag", "difference from chatgpt", "rules engine", "document assistant", "rag", "差別化", "何が違う", "ルールエンジンとの違い"),
    "Q05": ("upload limit", "file size limit", "supported formats", "what data can I upload", "scanned pdf upload", "upload a scanned pdf", "supported file types", "file formats", "how many files", "upload pdf", "対応形式", "アップロード上限", "ファイルサイズ", "登録できるファイル", "対応ファイル", "アップロード可能なファイル形式", "何ファイルまで一度にアップロード", "スキャンPDF"),
    "Q06": ("one dollar", "1 dollar", "$1 change", "sam receipt", "サムの領収書", "1ドル差"),
    "Q07": ("leading question about receipt addressee", "did the prompt tell Gemini whose name to look for", "did you hint that Gemini should check the addressee", "was the instruction to inspect the name on the receipt", "did you tell the model what to look for in the receipt", "did the prompt give away the missing condition", "宛名を調べるようあらかじめ指示したのか", "領収書の宛名を調べるヒントを与えたのか", "ローワンさんの宛名に誘導していないか", "leading prompt", "prompting about the name", "name on receipt", "誘導", "宛名を指示", "領収書の宛名を探索する指示", "Geminiに宛名の探索を指示", "プロンプトで宛名を指定"),
    "Q08": ("wrong interpretation", "citation accuracy", "trust a citation", "citation error", "誤読", "引用の正しさ", "引用が正しくても"),
    "Q09": ("owner clarification", "employee addressed receipt", "owner added", "本人宛の条件", "追加した条件", "本人宛の領収書"),
    "Q10": ("revised rule changed outcomes", "original and revised rules", "four claims", "how many of the four claims changed", "which claim changed", "why did sam advance", "4件の比較", "どの案件が変わった", "サムだけ", "サムの判定が変わった", "条件改訂で何が変化"),
    "Q11": ("held out claims", "unseen cases", "casey and jamie", "未使用の案件", "未見案件", "ジェイミー"),
    "Q12": ("missing evidence", "two approved rules conflict", "two conflicting rules", "missing documentation", "conflicting rules", "missing facts", "根拠不足", "証拠不足", "条件が矛盾", "ルールの競合"),
    "Q13": ("cloud architecture", "which cloud services", "what model", "Gemini model version", "cloud stack", "システム構成", "アーキテクチャ", "使用モデル"),
    "Q14": ("who approves", "who approves a rule", "approval authority", "source changes", "reapproval", "承認者", "判断は誰が承認する", "誰が承認", "根拠資料が改訂", "再承認"),
    "Q15": ("retry", "duplicate requests", "idempotency", "transaction", "再試行", "二重実行", "冪等性"),
    "Q16": ("privacy", "data access", "access to raw documents", "who can read original files", "who can see my files", "workspace access", "customer deployment requirements", "プライバシー", "アクセス権", "誰が見られる", "資料の公開範囲", "文書の閲覧権限", "誰が文書を閲覧", "誰が原本を見られる"),
    "Q17": ("ten matching actions versus extraction accuracy", "is ten out of ten about the rule outcomes or reading accuracy", "ten benchmark decisions had no model calls", "10件一致は読取精度なのかルールの結果なのか", "10件の一致が検証した対象", "how accurate is jt", "10 out of 10", "10/10", "meaning of the 10/10 score", "ten outcomes", "ten decisions", "10件中10件", "10回の判定", "10/10の意味", "10/10が示すもの"),
    "Q18": ("how accurate is jt", "benchmark", "accuracy benchmark", "three way comparison", "66.7 percent", "ベンチマーク", "比較試験", "66.7%"),
    "Q19": ("handover check", "successor understanding", "next reviewer understood", "引き継ぎの確認", "後任の理解", "判断が伝わったか"),
    "Q20": ("what was the price and elapsed time for the two document reviews", "what did the Rowan document reading run cost", "ローワンさんの資料読解にかかった費用と時間", "費用はどれくらいですか", "費用はどのくらいですか", "cost", "how much did it cost", "how much does it cost", "model cost", "cost of test run", "reading latency", "how long did the live reading take", "費用", "コスト", "所要時間", "モデル利用料"),
    "Q21": ("contractor invoice", "outside expenses", "proration", "経費以外", "日割り", "業務委託の請求"),
    "Q22": ("another team", "adopt jt", "team prerequisites", "他部署", "別の部署", "自社導入の準備"),
    "Q23": ("concurrency", "simultaneous reviews", "50 requests", "load test", "同時実行", "50件同時", "負荷試験"),
    "Q24": ("pilot", "measure value", "pilot metrics", "実証導入", "導入効果", "試験導入"),
    "Q25": ("two similar cases", "different expert decisions", "contrasting decisions", "似た2件", "判断が分かれた", "似た案件"),
    "Q26": ("identical facts", "same facts", "additional information", "事実が同じ", "項目がすべて同じ"),
    "Q27": ("save a draft", "draft rule", "before approval", "下書き", "承認前の保存"),
    "Q28": ("duplicate invoice", "different delivery", "invoice after approval", "重複請求書", "別の納品", "承認後の請求"),
    "Q29": ("which inputs must stay fixed for a reproducible decision", "are identical facts and approved rules guaranteed the same next action", "rerun with the same rules facts and starting state", "同じ判断を再現するためにそろえる入力", "同一のルールと事実と開始状態での再実行", "confidence", "model confidence threshold", "deterministic decision", "確信度", "信頼度", "判定の再現性"),
    "Q30": ("two payers", "split payment", "$40 difference", "二者の支払", "40ドル差", "会社前払"),
    "Q31": ("judge walkthrough", "judges try demo", "verify the demo", "審査員が試す", "審査員自身", "デモを確かめる"),
    "Q32": ("on prem", "on premises", "on device", "offline edition", "edge edition", "thinkedge", "openvino", "オンプレ", "オンプレミス", "社内に置く", "機器内"),
}

# These concepts express distinctions the published jury guide explicitly demonstrates.
# A title match to a single word such as "Gemini", "name" or "accuracy" is insufficient.
JURY_CONCEPTS = {
    "Q07": (
        r"prompt|instruct|hint|nudg|coach|leading|told|tell.{0,12}(?:model|gemini)|preprogram|誘導|指示|ヒント|プロンプト|予告",
        r"receipt|addressee|bill(?:ed)? to|whose name|employee.{0,16}name|rowan|領収書|宛名|ローワン",
        r"name|addressee|billed|look for|focus|check for|to look|addressed|rowan|宛名|名義|探す|ローワン",
    ),
    "Q03": (
        r"live|on.?stage|in the room|right now|会場|その場|実演|ライブ|当日",
        r"record(?:ed|ing)|replay|pre.?computed|saved|pre.?run|動画|再生|収録|録画|保存",
        r"\bdemo(?:nstration)?\b|presentation|on.?stage|in the room|four claims|jury|before.and.after|審査|会場|発表|実演|デモ",
    ),
    "Q17": (
        r"10\s*(?:/|out of|of)\s*10|ten.{0,14}ten|10件.{0,3}(?:全|一致)|10回.{0,3}(?:全|一致)",
        r"measur|accur|interpret|ocr|read|extract|perfect|mean|scor|metric|精度|読取|読み取|何を|意味|指標|数え",
    ),
    "Q29": (
        r"reproduc|same (?:result|action|decision)|repeatab|determin|same next|再現|同じ(?:判定|結果|判断|次の処理)",
        r"input|version|fixed|freeze|frozen|starting state|facts|condition|rule|initial state|入力|同じ条件|固定|版|事実|初期状態",
    ),
    "Q20": (
        r"\bcosts?\b|\bprice\b|token.{0,6}(?:bill|usage|count)|how much.{0,18}(?:spend|spent|did.{0,8}cost)|費用|コスト|料金|トークン",
        r"document read|live (?:read|review)|rowan|two (?:reads|runs|document reviews)|model usage|read(?:ing)? test|資料読解|読解|読取|ローワン|モデル利用",
    ),
}
JURY_CONCEPTS = {key: tuple(re.compile(pattern) for pattern in group)
                 for key, group in JURY_CONCEPTS.items()}


# Alternative ways to identify a cited subject plus the comparison or action being asked about.
# Keep each tuple conjunctive; neither a bare number nor a product noun is an intent.
JURY_ALTERNATES = [
    ("Q17", (r"\b(?:ten|10)\b|10件|10回", r"ocr|extract|read.{0,12}receipt|文字認識|読解精度|読み取|読取",
             r"accura|correct|right|perfect|score|proof|measur|match|精度|正解|正し|一致|意味")),
    ("Q06", (r"\$\s*1(?![0-9])|\bone dollar\b|\b1 dollar\b|1(?:米)?ドル|348.{0,55}349|349.{0,55}348",
             r"receipt|paid field|hotel bill|claim|領収|受領|申請|支払", r"chang|differ|mismatch|alter|349|ずれ|差|変更|書き換|変え")),
    ("Q11", (r"jamie|ジェイミー|held.?out|unseen|additional.{0,12}(?:two|cases)|追加.{0,10}(?:2件|二件)|未見",
             r"employ(?:ee|er)|company|personal|prepa(?:id|y)|portion|share|reimburs|ホテル.{0,3}総額|本人負担|会社|精算")),
    ("Q11", (r"hotel|accommodation|宿泊|ホテル", r"employer|company|会社", r"reimburs|refund|pay back|本人に戻|本人に返|本人.?.?精算")),
    ("Q14", (r"\bai\b|gemini|モデル|生成ai|aiは|aiが", r"rule|condition|判断条件|ルール",
             r"activat|publish|self.approv|without.{0,10}approv|on its own|自(?:分|動).{0,8}(?:適用|本番|承認)|承認を経ず")),
    ("Q14", (r"replac|revis|changed|入れ替|差し替|改訂|置き換", r"source|document|procedure|資料|手順書|原本",
             r"prior approval|old approval|same approval|reapprov|承認.{0,6}流用|古い承認|再承認")),
    ("Q20", (r"(?:rule|deterministic).{0,15}(?:run|execut|apply|evaluat)|appl(?:y|ying|ication).{0,15}(?:approved |the )?rule|ルール.{0,10}(?:実行|適用)|承認.{0,8}条件.{0,8}適用",
             r"cost|bill|charg|inference|model call|token|課金|料金|費用|モデル呼|推論|トークン")),
    ("Q19", (r"next reviewer|second reviewer|incoming reviewer|new reviewer|successor|recipient|後任|引き継ぐ人|引継ぎ先",
             r"learn|underst|comprehend|grasp|prove|reason|判断の理由|理解|習得|身につ|身に付|学ん")),
    ("Q03", (r"contractor|invoice|prorat|請求書|日割", r"demo|stage|event|live|record(?:ed|ing)|公開|会場|その場|実演|収録",
             r"document review|live reading|recalculat|precomput|replay|saved result|receipt demo|expense demo|再計算|宿泊費|経費デモ|資料読解")),
    ("Q29", (r"rerun|repeat|replay|reproduc|再現|再実行|リプレイ",
             r"constant|frozen|same inputs|fixed|同じ入力|何を固定|変えない",
             r"rule|policy|decision|start.{0,5}state|judgment|事実|判定|判断|ルール|条件")),
    ("K179", (r"\bexcel\b|\.xlsx?\b|エクセル|スプレッドシート",
              r"upload|accept|import|read|format|direct|submit|register|取込|取り込|対応|読め|アップロード|登録")),
]
JURY_SIGNATURES = list(JURY_CONCEPTS.items()) + [
    (key, tuple(re.compile(pattern) for pattern in required)) for key, required in JURY_ALTERNATES
]


def jury_topics(query):
    return list(dict.fromkeys(key for key, required in JURY_SIGNATURES
                              if all(term.search(query) for term in required)))


# Ignore framing such as "can you tell me" so it cannot match unrelated questions.
STOP = set("""
a about actually am an and any are as at be between by can could did do does for from give happens happen
has have how i if in is it its jt judgment ll me my of on or our please s should
tell than that the their them then there these they this to transfer us use was we were
what when where which why will with would you your
""".split())
WORDS = re.compile(r"[0-9]+(?:[./][0-9]+)+|[a-z0-9]+|[ぁ-ゟァ-ヿ一-鿿々ー]+")
JAPANESE = re.compile(r"[ぁ-ゟァ-ヿ一-鿿々ー]")
JA_TERMS = re.compile(r"[ァ-ヿー]+|[一-鿿々]+")
JA_FILLER = re.compile(r"教えて(?:ください)?|について|ですか|ますか|できますか|でしょうか|ください|どのように|どうやって|ありますか")
# Fold spelling and inflection to the terms used in published guide questions.
WORD_FORMS = {
    "detect": "find", "detects": "find", "discover": "find", "spot": "find", "identify": "find",
    "unstated": "missing", "unwritten": "missing", "undocumented": "missing",
    "condition": "rule", "disagree": "conflict", "conflicting": "conflict",
    "revised": "new", "updated": "new", "changed": "change",
    "locally": "local", "deploying": "deploy", "uploaded": "upload", "closed": "close",
    "differentiate": "difference", "meaning": "mean", "costs": "cost",
}
JA_CONCEPTS = (
    (re.compile(r"(?:何|なに)が(?:でき|出来)|できること|可能なこと"), "機能概要"),
    (re.compile(r"(?:どんな|どのような|どういう)(?:サービス|ツール|製品)"), "サービス概要"),
    (re.compile(r"気(?:づ|付)[ぁ-ゟ]*|見つけ[ぁ-ゟ]*|発見"), "検出"),
    (re.compile(r"探[ぁ-ゟ]+"), "探索"),
    (re.compile(r"読め[ぁ-ゟ]*"), "閲覧"),
)
COMMERCIAL_PRICE = re.compile(
    r"\b(?:subscri(?:be|ption)|licen[cs](?:e|ing)|monthly|annual|per (?:seat|month|year)|pricing plan)\b"
    r"|月額|年額|月々|料金プラン|ライセンス|サブスク|サービス.{0,3}いくら|契約料金"
)
ID = re.compile(r"[qgek][0-9]{1,3}", re.I)

# Deictic questions provide no identity for a particular amount or difference.
# Offer distinct published examples, keeping the choice with the reader.
VAGUE_AMOUNTS = (
    (re.compile(r"(?:and |so )?(?:how much(?: (?:was|is) (?:it|that))?|(?:the |what )?amount|いくら(?:ですか|だった|でしたか)?|(?:その|あの)?金額(?:は|って)?)"),
     ("Q06", "Q20", "Q30")),
    (re.compile(r"(?:what (?:was|is) )?(?:the |that )?(?:difference|discrepancy)|(?:その|あの|この)?(?:差額|金額差)(?:は|って|はいくら|は何)?"),
     ("Q06", "Q30", "E22")),
)
PRIVATE_LOOKUP = re.compile(
    r"(?:what|how much|show|count|who).{0,36}\b(?:my|our) (?:current |latest |uploaded )?(?:invoice|receipt|claim|case|employee|applicant)"
    r"|(?:amount|status|owner|total|name).{0,25}(?:i (?:just )?uploaded|my (?:uploaded )?(?:receipt|file|invoice))"
    r"|(?:私の|私が|今アップロードした|今登録した|自社の).{0,18}(?:申請|請求書|領収書|見積書|案件|ファイル|資料).{0,20}(?:金額|状態|結果|いくら|誰|連絡先|電話番号|住所|アドレス)"
)



def _normalize(value):
    return unicodedata.normalize("NFKC", value).casefold().strip()


def _terms(value):
    terms = set()
    text = JA_FILLER.sub(" ", _normalize(value))
    for pattern, concept in JA_CONCEPTS:
        text = pattern.sub(" " + concept + " ", text)
    for word in WORDS.findall(text):
        if JAPANESE.match(word):
            # Bigrams preserve Japanese compound terms without a tokenizer at runtime.
            for run in JA_TERMS.findall(word):
                if len(run) == 1 or re.match(r"[ァ-ヿー]", run):
                    terms.add(run)
                else:
                    terms.update(run[i:i + 2] for i in range(len(run) - 1))
        elif word not in STOP:
            if len(word) > 3 and word.endswith("s") and not word.endswith(("ss", "us", "is")):
                word = word[:-1]
            terms.add(WORD_FORMS.get(word, word))
    return terms


def _pinned_url(url, revision):
    prefix = REPOSITORY + revision + "/"
    if not isinstance(url, str) or not url.startswith(prefix):
        raise ValueError("Help source must reference the catalogue's GitHub revision")
    location = url[len(prefix):]
    if (not re.fullmatch(r"[A-Za-z0-9_./-]+(?:#[A-Za-z0-9_.-]+)?", location)
            or any(piece in ("", ".", "..") for piece in location.split("#")[0].split("/"))):
        raise ValueError("Invalid public help source path")
    return url


@lru_cache(maxsize=1)
def _index():
    catalog = json.loads(CATALOG.read_text(encoding="utf-8"))
    revision = catalog["revision"]
    if not re.fullmatch(r"[0-9a-f]{40}", revision):
        raise ValueError("Help catalogue requires a full Git revision")
    edges = json.loads(EDGE_CATALOG.read_text(encoding="utf-8"))
    supplement = json.loads(SUPPLEMENT.read_text(encoding="utf-8"))
    if edges["revision"] != revision or supplement["revision"] != revision:
        raise ValueError("Help catalogues must reference the same public revision")
    entries = {}
    frequencies = Counter()
    for record in catalog["entries"] + edges["entries"] + supplement["entries"]:
        key = record["id"]
        if not re.fullmatch(r"[QGEK][0-9]{2,3}", key) or key in entries:
            raise ValueError("Invalid or duplicate public help ID")
        phrases = list(TOPIC_TERMS.get(key, ()))
        local = {}
        for language in LANGUAGES:
            item = record[language]
            primary = _pinned_url(item["source_url"], revision)
            label = "公開資料の該当箇所" if language == "ja" else "Published source passage"
            sources = {primary: {"url": primary, "label": label}}
            for source in item.get("sources", []):
                url = _pinned_url(source["url"], revision)
                sources[url] = {"url": url, "label": source["label"]}
            local[language] = {"id": key, "question": item["question"], "answer": item["answer"],
                               "source_url": primary, "sources": list(sources.values())}
            extra = supplement.get("aliases", {}).get(key, {}).get(language, [])
            phrases.extend([item["question"], *item.get("aliases", []), *extra])
        normalized = {_normalize(phrase).rstrip("？?。.") for phrase in phrases}
        word_sets = [_terms(phrase) for phrase in phrases]
        vocabulary = set().union(*word_sets)
        body = set().union(*(_terms(local[lang]["answer"]) for lang in LANGUAGES))
        frequencies.update(vocabulary)
        entries[key] = (local, normalized, vocabulary, body, word_sets)
    weights = {term: 1 + math.log((1 + len(entries)) / (1 + count))
               for term, count in frequencies.items()}
    return revision, entries, weights


def _exact(query, entries, terms):
    normalized = _normalize(query).rstrip("？?。.")
    literal = [key for key, (_, phrases, _, _, _) in entries.items() if normalized in phrases]
    if literal or len(terms) < 2:
        return literal
    return [key for key, (_, _, _, _, word_sets) in entries.items() if terms in word_sets]


def _rank(query, entries, weights):
    terms = _terms(query)
    exact = _exact(query, entries, terms)
    if exact:
        return [(1.0, key) for key in exact]
    if not terms:
        return []

    total = sum(weights.get(term, 4.0) for term in terms)
    candidates = []
    for key, (_, _, title, body, word_sets) in entries.items():
        matched = terms & title
        if not matched or (key == "Q20" and COMMERCIAL_PRICE.search(query)):
            continue
        phrase_support = max(sum(weights[term] for term in terms & words) for words in word_sets)
        score = 0.60 * phrase_support + 0.40 * sum(weights[term] for term in matched)
        score += 0.20 * sum(weights.get(term, 4.0) for term in (terms - matched) & body)
        coverage = min(1.0, score / total)
        if coverage >= 0.58:
            candidates.append((coverage, key))
    return sorted(candidates, key=lambda item: (-item[0], item[1]))


# Shipped help policy. Rules are authored in this module and have no recorded
# human approver. The ordinary JT evaluator determines which action is permitted.
HELP_POLICY = (
    "Return a cited passage only for a single pinned candidate with lexical coverage of at least 0.74.",
    "Offer the published questions for pinned candidates with lexical coverage of at least 0.58.",
    "Offer related published questions for the reader to choose; a related passage alone cannot release an answer.",
    "Show a cited passage when the question identifies one documented topic by all its required concepts.",
)


@lru_cache(maxsize=1)
def _policy():
    source_hash = models.digest(HELP_POLICY)
    def field(name, kind, description):
        return {"field_id": name, "label": name, "type": kind, "required": True, "description": description}

    def rule(index, name, action, count_operator, minimum_coverage=None, topic_signature=False):
        conditions = [
            {"field_id": "pinned", "operator": "eq", "value": True},
            {"field_id": "candidate_count", "operator": count_operator, "value": 1},
            {"field_id": "related", "operator": "eq", "value": minimum_coverage is None and not topic_signature},
        ]
        if topic_signature:
            conditions.append({"field_id": "topic_signature", "operator": "eq", "value": True})
        if minimum_coverage is not None:
            conditions.append({"field_id": "coverage", "operator": "gte", "value": minimum_coverage})
        return {
            "rule_id": name, "priority": index, "action_id": action, "approved_by": None,
            "statement": HELP_POLICY[index],
            "source_refs": [{"source_id": "help_policy", "version_hash": source_hash,
                             "locator": f"HELP_POLICY[{index}]", "quote": HELP_POLICY[index]}],
            "when": {"all": conditions, "any": []},
        }

    return models.validate_domain({
        "schema_version": "1.0", "domain_id": "public_help", "version": 2,
        "title": "JT public help", "goal": "Answer product questions from published sources.",
        "input_fields": [field("pinned", "boolean", "Every candidate links to the catalogue revision."),
                         field("candidate_count", "number", "Number of relevant candidate passages."),
                         field("coverage", "number", "Strongest candidate's lexical coverage."),
                         field("related", "boolean", "The supporting passages are suggestions only."),
                         field("topic_signature", "boolean", "All parts of one documented topic signature match.")],
        "state_fields": [field("status", "string", "Current help disposition.")],
        "actions": [{"action_id": action, "label": label, "description": label, "terminal": True,
                     "disposition": "PROPOSE" if action == "answered" else "HOLD",
                     "effects": [{"field_id": "status", "value": action}]}
                    for action, label in [("answered", "Show a cited passage"),
                                          ("choices", "Ask the reader to choose a published question"),
                                          ("unavailable", "Hold the answer")]],
        "default_action_id": "unavailable", "source_hashes": {"help_policy": source_hash},
        "rules": [rule(0, "single_sourced_passage", "answered", "eq", 0.74),
                  rule(1, "clarify_sourced_question", "choices", "gte", 0.58),
                  rule(2, "related_published_questions", "choices", "gte"),
                  rule(3, "documented_topic_concepts", "answered", "eq", topic_signature=True)],
    })


# Interpret only facts named by the reader. All remaining controls stay unselected.
# Each field lists its published scenario option and phrases that identify it.
SCENARIO_CUES = {
    "invoice": r"\b(?:invoice|supplier|staged billing)\b|請求(?:書|番号)|分割請求",
    "expense": r"\b(?:expense|receipt|hotel stay)\b|領収書|宿泊|経費|レシート",
    "support": r"\b(?:support ticket|workaround|affected users?|users? (?:are )?affected)\b|サポート|障害|回避策|影響(?:人数|利用者)|[人名]が影響",
    "file-upload": r"\b(?:upload|uploaded|scanned pdf|locked pdf|blank text file)\b|アップロード|スキャンpdf|空のテキスト",
}
FIELD_PHRASES = {
    "invoice": {
        "number_repeated": {
            "yes": r"duplicate invoice number|repeated invoice number|invoice number (?:is |was )?(?:repeated|duplicated)|(?:請求書?番号|伝票番号)(?:が|は)(?:重複|同じ)",
            "no": r"unique invoice number|new invoice number|invoice number (?:is |was )?unique|(?:請求書?番号|伝票番号)(?:が|は)(?:新規|一意)",
        },
        "supplier_verified": {"yes": r"verified supplier|supplier (?:is |was )?verified|取引先(?:が|は)確認済"},
        "delivery_verified": {"yes": r"verified delivery|delivery (?:is |was )?verified|納品(?:が|は)確認済"},
        "staged_agreement": {"yes": r"staged.billing agreement|分割請求の(?:合意|契約)(?:がある|があります|あり)"},
        "distinct_delivery": {"yes": r"(?:a |for )different delivery|別の納品(?:分|を確認|です|なら)",
                              "no": r"(?:the |for )same delivery|同じ納品(?:分|です|なら)"},
    },
    "expense": {
        "bill_to": {"company": r"company.addressed receipt|(?:receipt|bill) (?:is )?(?:addressed|billed) to the company|会社宛(?:て)?の領収書",
                    "claimant": r"employee.addressed receipt|(?:receipt|bill) (?:is )?(?:addressed|billed) to the claimant|(?:本人|申請者)宛(?:て)?の領収書",
                    "missing": r"missing addressee|no addressee (?:is )?shown|宛名の記載なし"},
        "guest": {"claimant": r"claimant (?:is |was )?the guest|宿泊者(?:が|は)申請者本人",
                  "missing": r"guest name (?:is )?missing|宿泊者名の記載なし"},
        "payment": {"paid": r"receipt (?:is |was )?marked paid|領収書(?:が|は|に)支払済",
                    "due": r"payment outstanding|本人負担分(?:が|は)未払い"},
    },
    "support": {
        "affected_users": {"19": r"(?<![\d.])19 (?:affected users|users (?:are )?affected)|(?<!\d)19[人名](?:が影響|に影響)",
                           "20": r"(?<![\d.])20 (?:affected users|users (?:are )?affected)|(?<!\d)20[人名](?:が影響|に影響)"},
        "workaround": {"yes": r"(?:a |verified )workaround (?:is )?available|回避策(?:が|は)(?:あります|ある|利用可能)",
                       "no": r"no workaround (?:is )?available|回避策(?:が|は)(?:ありません|ない|なし)"},
        "interrupted": {"yes": r"service (?:is |was )?interrupted|サービス(?:が|は)(?:中断|停止)"},
    },
    "file-upload": {
        "file_profile": {"scanned-pdf": r"(?:scanned|image.only) pdf|(?:スキャン|画像のみの)pdf",
                         "locked-pdf": r"(?:password.protected|locked) pdf|パスワード(?:付き|保護)の?pdf",
                         "blank-txt": r"(?:blank|empty) text file|空のテキストファイル",
                         "unsupported-xlsx": r"\.xlsx\b|xlsx(?:ファイル|を)"},
        "workspace_state": {"empty": r"empty workspace|空のワークスペース",
                            "four-files": r"(?:already|currently) (?:has |holds )?(?:four|4) files|既に4ファイル",
                            "five-files": r"(?:already|currently) (?:has |holds )?(?:five|5) files|既に5ファイル"},
    },
}
CONDITIONAL_QUERY = re.compile(r"\b(?:if|suppose|assuming|what happens|what about|what would)\b|なら|場合|たら|するとどう")
UNCERTAIN_CLAUSE = re.compile(
    r"\b(?:not|never|unverified|maybe|without|or|at least|more than|less than|at most|approximately)\b|(?:否定|かもしれ|ではな|していな|しておら|してません|せず|以外|せんでした|以上|以下|未満|または|かどうか|していますか)"
)
CASE_ID = re.compile(r"(exp|inv|sup|fil)-([0-9]{3,4})")


def _scenario(query):
    case_id = CASE_ID.fullmatch(query)
    if case_id:
        prefix, number = case_id.groups()
        family = {"exp": "expense", "inv": "invoice", "sup": "support", "fil": "file-upload"}[prefix]
        from help_cases import scenario_by_id
        from help_file_scenarios import file_by_id
        lookup = file_by_id if prefix == "fil" else scenario_by_id
        try:
            case = lookup(f"{prefix.upper()}-{int(number):03d}", "en")
        except ValueError:
            return {}
        return {"scenario_family": family, "scenario_id": case["id"], "scenario_facts": case["choices"]}
    families = [key for key, pattern in SCENARIO_CUES.items() if re.search(pattern, query)]
    if len(families) != 1:
        return {}
    family = families[0]
    if query.endswith(("?", "？")) and re.match(r"^(?:is|are|was|were|do|does|did|has|have)\b", query):
        return {"scenario_family": family, "scenario_facts": {}}
    facts = {}
    # A recognized negative or uncertain clause may still identify a family, but
    # must never be treated as an assertion of the corresponding positive fact.
    clauses = [part for part in re.split(r"[,;。；、]|\b(?:and|but)\b", query) if not UNCERTAIN_CLAUSE.search(part)]
    for field, options in FIELD_PHRASES[family].items():
        found = {value for value, expression in options.items()
                 if any(re.search(expression, clause) for clause in clauses)}
        if len(found) == 1:
            facts[field] = found.pop()
    if facts or CONDITIONAL_QUERY.search(query):
        return {"scenario_family": family, "scenario_facts": facts}
    return {}


def answer(question, language="en"):
    """Return the public help disposition, its policy trace, and any cited passage."""
    revision, entries, weights = _index()
    policy = _policy()
    lang = language if language in LANGUAGES else "en"

    hint = {}

    def result(keys=(), coverage=0.0, related=False, concept=False):
        matches = [entries[key][0][lang] for key in keys]
        facts = {"pinned": bool(matches) and all(item["source_url"] for item in matches),
                 "candidate_count": len(matches), "coverage": coverage, "related": related, "topic_signature": concept}
        action, rule_ids, _ = models.permitted(policy, facts)
        if action == "choices":
            matches = [{"id": item["id"], "question": item["question"]} for item in matches]
        elif action == "unavailable":
            matches = []
        return {"revision": revision, "status": action, "matches": matches, **hint,
                "decision": {"policy_version": policy["version"], "action_id": action, "rule_ids": rule_ids}}

    if not isinstance(question, str) or len(question) > 500:
        return result()
    query = _normalize(question)
    if not query:
        return result()
    # Travel bookings are outside the expense evidence review covered by JT.
    if re.search(r"ど(?:こ|の).*?(?:ホテル|旅館).*?予約(?:でき|したい)|where can i (?:book|reserve) (?:a |the )?(?:hotel|room)", query):
        return result()
    hint = _scenario(query)
    if CASE_ID.fullmatch(query):
        return result()
    if ID.fullmatch(query):
        key = query.upper()
        if key not in entries:
            key = f"{key[0]}{int(key[1:]):02d}"
        return result([key], 1.0) if key in entries else result()

    exact = _exact(query, entries, _terms(query))
    if exact:
        return result(exact, 1.0)

    if (PRIVATE_LOOKUP.search(query) or
            re.search(r"private (?:file|upload).{0,45}(?:another|other) workspace|(?:今夜|今日|明日).{0,18}(?:宿泊費|ホテル代|ホテル).{0,15}(?:最安|安い)|(?:最安|安い).{0,15}(?:宿泊費|ホテル代)", query)):
        return result()
    bare = query.strip(" ?？。.!！")
    for pattern, keys in VAGUE_AMOUNTS:
        if pattern.fullmatch(bare):
            return result([key for key in keys if key in entries], related=True)

    # Operational prices and unrelated live data must never acquire a demo answer.
    if COMMERCIAL_PRICE.search(query) or re.search(r"\b(?:gold|crude oil|bitcoin) (?:cost|price)|price of (?:gold|crude oil|bitcoin)|金相場|原油価格", query):
        return result()
    # Two independently recognized topics need an explicit choice.
    pieces = re.split(r"\band\b|[?？;；。]|および|それと|と", query)
    topics = []
    if 1 < len(pieces) <= 8:
        for piece in pieces:
            if not piece.strip():
                continue
            ranks = _rank(piece, entries, weights)
            if ranks and ranks[0][0] >= 0.80 and (len(ranks) == 1 or ranks[0][0] - ranks[1][0] > 0.10):
                topics.append(ranks[0][1])
    if len(set(topics)) > 1:
        return result(list(dict.fromkeys(topics))[:4], 1.0)

    from help_related import UNSUPPORTED_LOOKUP, related_match
    if UNSUPPORTED_LOOKUP.search(query):
        return result()
    sam = re.search(r"(?<![a-z])sam(?![a-z])|サム", query)
    rowan = re.search(r"(?<![a-z])rowan(?![a-z])|ローワン", query)
    contrast = re.search(r"compar|differ|versus|instead|separate|confus|contrast|違い|違う|別の|混同|比較", query)
    cues = jury_topics(query)
    if sam and contrast and (rowan or "Q07" in cues):
        if "K177" in entries:
            return result(["K177"], concept=True)
        return result(["Q06", "Q07"], related=True)
    # Sam's published demo explicitly names the receipt check. The neutral-prompt
    # experiment uses Rowan's material, so its answer must not speak for Sam.
    if sam and "Q07" in cues:
        return result(["Q06", "Q07"], related=True)
    concepts = cues
    if len(concepts) > 1:
        return result(concepts, related=True)
    # A compound question can mention one jury topic and ask about something else.
    if concepts and not re.search(r"\b(?:also|and (?:who|where|why|how|what))\b|それと|さらに|それから", query):
        return result(concepts, concept=True)

    ranked = _rank(query, entries, weights)
    best = ranked[0][0] if ranked else 0.0
    nearby = [key for score, key in ranked if score >= best - 0.11][:4]
    if best >= 0.74 and len(nearby) == 1:
        return result(nearby, best)
    passage = related_match(query, entries, STOP)
    if passage["verified"] and (not nearby or passage["ids"][0] in nearby):
        return result(passage["ids"], passage["coverage"])
    if nearby:
        return result(nearby, best)
    return result(passage["ids"], related=True)
