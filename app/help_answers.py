"""Retrieve published bilingual help passages without workspace data or model calls."""
import json
from decimal import Decimal
import math
import re
import unicodedata
from collections import Counter
from functools import lru_cache
from pathlib import Path

from core import models
from help_sources import ADDITIONAL_SOURCES, PREFIX, reading_url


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


# Identify a documented relation, e.g. a changed source + an earlier approval,
# rather than treating topical overlap (the word "approval") as evidence.
# An intent can match only when all its concept groups are present.
CONCEPT_EXPRESSIONS = {
    "ai": r"gemini|\bai\b|\bmodel\b|software|モデル|生成ai",
    "rule": r"rules?|conditions?|guidance|policy|written instructions|規則|ルール|規程|規定|条件|手順書",
    "gap": r"\bgaps?\b|omitt|unstated|unwritten|undocumented|never states?|(?:couldn.t|cannot|can.t|could not|doesn.t).{0,10}(?:resolve|settle|specify)|silent|omit|not (?:written|cover|mention|spell)|hole|missing|書かれていな|明記され|書いていな|漏れ|欠け|抜け|未記載|記載がな|不足条件",
    "find": r"detect|spot|discover|notice|identify|know|expos(?:e|ed)|reveal|find|見つけ|発見|気づ|気付|検知|見抜|見落とし",
    "cite": r"\bcit(?:e|es|ed|ation|ations)\b|referenc(?:e|ed)|right page|correct page|引用|出典|参照箇所",
    "meaning": r"interpre|underst|misread|mistak|meaning|mislead|誤読|意味|解釈|読み違|正しく読|読み取りの正し",
    "evidence": r"document|receipt|file|sourc|evidence|input|paperwork|根拠|資料|文書|原本|ファイル|書類|原文|領収",
    "open": r"\b(?:see|open|inspect|locate|view|read)\b|where.{0,15}(?:find|look)|開[くきけ]|閲覧|原本.{0,5}(?:見|確認)|どこ.{0,6}見",
    "original": r"original|unalter|raw|元ファイル|原本|原文|元資料|元の文書|元の資料",
    "where": r"\bwhere\b|storage|stored|keeps?|holds?|保存|保管|格納|置く|どこ|どちらに",
    "pdf": r"pdf",
    "scan": r"scan|photo|image.only|no (?:selectable )?text|写真|画像のみ|画像だけ|画像しか|スキャン|文字を選択できな",
    "password": r"password|encrypt|protected|locked|パスワード|暗号|ロック",
    "video": r"\bvideo|mp4|\bmovie|動画|映像",
    "duration": r"seconds?|minutes?|timing|how long|length|duration|\bp95\b|秒|分間|長さ|所要時間|何分|上限時間|最長時間",
    "excel": r"\bworkbook|spreadsheet|\.xlsx?\b|excel|スプレッドシート|表計算|エクセル",
    "upload": r"upload|import|input|attach|ingest|support|accept|submit|register|read|export|アップロード|取[り]?込|登録|添付|受け付け|形式|提出",
    "conflict": r"conflict|contradict|disagree|oppos|different (?:actions|results|directions)|diverg|矛盾|競合|異なる(?:処理|対応|行動)|別々|食い違|衝突|正反対",
    "same_priority": r"equally.rank|same.{0,10}priority|equal.{0,10}priority|tie.{0,12}priority|priority.{0,5}tie|同(?:じ|一).{0,4}優先|優先.{0,5}(?:同じ|同一|等し)|同順位|(?:both|two).{0,28}(?:top|highest).{0,5}(?:priority|rank)|(?:top|highest).{0,5}(?:priority|rank).{0,16}(?:both|two)|(?:二つ|2つ|複数).{0,12}最優先|最優先.{0,10}(?:二つ|2つ|複数)",
    "agree": r"\bagree\b|both (?:say|tell us|instruct us|require us) to (?:advance|proceed|hold|return|approve)\b|same (?:action|outcome)|identical (?:action|outcome)|同じ(?:処理|対応|行動)|結論.{0,4}一致",
    "confidence": r"confidence|confident|確信|自信|信頼度",
    "go": r"proceed|action|advance|pass|allow|enough|permit|authority|判定|進め|回[すしり]|通[過るしす]|実行|適用|任せ",
    "ten": r"\b10\b|\bten\b|10件|10回|十[件回]",
    "measure": r"score|success|perfect|measure|accur|count|inferenc|what does|match|何を|何回|正答|精度|一致|回数|成功|何件|意味",
    "successor": r"successor|next (?:reviewer|worker|person)|trainee|new (?:hire|worker|staff|reviewer)|後任|次の担当|後継|引き継ぐ人|引き継いだ人",
    "learn": r"learn|train|prove|underst|reason|check|assess|test|apply|recall|理解|習得|身につ|確かめ|覚え|暗記|身に付|判断でき",
    "holdout": r"held.back|holdouts?|new cases|extra (?:two|cases)|additional|unseen|未見|未使用|追加.{0,8}(?:二|2)件|新規.{0,5}2件",
    "outcome": r"hold|reject|correct|return|proceed|which|who|result|outcome|誰|どち|どう|保留|戻|訂正|修正|認め|通過",
    "manager": r"\bmanager|supervisor|上長|上司|責任者",
    "changes": r"clarif|guidance|revise|before|after|change|teach|expla|補足|説明|追記|改訂|変化|変更|条件追加",
    "count": r"how many|how much|count|何件|いくつ|何人|増え",
    "terms": r"\breceipt|hotel bill|領収書|レシート",
    "person_billed": r"addressee|bill(?:ed)? to|made out|addressed|travell?er.s name|employee.s name|in.{0,12}name|名義|個人宛|本人宛|宛名",
    "owner": r"expert|owner|veteran|experienced|業務担当|担当者|ベテラン|熟練|経験者",
    "instruction": r"prompt|instruct|explicitly (?:tell|ask)|hint|cue|told|teach|ヒント|指示|誘導|プロンプト|依頼文",
    "payer": r"who.{0,26}(?:settled|paid|footed|covered)|who.{0,24}(?:payer|paying)|誰.{0,8}(?:払|負担)|支払者|支払ったのは",
    "claim_doc": r"claim|申請|請求フォーム",
    "unchanged": r"unchanged|(?:keep|kept|stay(?:ed)?|remain(?:ed)?).{0,10}(?:same|fixed|constant)|did not change|変えず|いじらず|そのまま|固定",
    "sam": r"\bsam\b|サム",
    "rowan": r"\browan\b|ローワン",
    "one_dollar": r"\$\s*1(?![\d.])|\b(?:one|1) dollar|1(?:米)?ドル|一ドル|348.{0,35}349|349.{0,35}348",
    "differ": r"differ|chang|alter|modify|correct|discrep|mismatch|変[わえ更]|差[額分異]|ずれ|ずら|書き換|修正|動か",
    "money": r"cost|price|bill\b|dollars?|toke[n]|spen[dt]|fee|pricing|料金|コスト|費用|課金|ドル|トークン",
    "read": r"read|review|gemini|model|読解|読取|読む|読み取|読ませ|整理|モデル",
    "total_runs": r"\b(?:both|two)\b|combined|total|altogether|add up|2回|二回|2件|両方|合計",
    "per_run": r"\b(?:each|apiece|average|individual|per (?:read|call|run))\b|1回あたり|1回当たり|平均|個別|それぞれ",
    "concurrent": r"concurr|simultaneous|at once|at the same time|in parallel|many users|\bload\b|同時|負荷|並列|集中",
    "tail": r"percentile|\bp95\b|slowest|slow.{0,8}5\s*%|遅.{0,9}(?:5\s*%|5パーセント)|95.{0,4}(?:%|パーセンタイル)",
    "edge": r"se100|thinkedge|openvino|オンプレ|on.prem|on.device|\bedge\b|エッジ",
    "local": r"cloud|offline|local|office|on.site|model|documents?|cpu|社内|ローカル|クラウド|機器内|データ|オフライン",
    "millis": r"milliseconds?|\b\d+\s*m(?:s|sec)\b|ミリ秒",
    "queue": r"queue|queu(?:ed|ing)|dispatch|enqueue|キュー|順番待ち|非同期",
    "replace": r"chang|revis|replac|amend|edit|差し替|変更|更新|改訂|入れ替|変え|新しく(?:な|し)",
    "active_job": r"midway|while.{0,15}(?:running|read|process)|before.{0,14}finish|in.progress|still (?:running|processing)|進行中|処理中|読解中|途中",
    "approval": r"approv|sign.off|signoff|confirm|承認|稟議|決裁",
    "previous": r"prior|before|previous|earlier|old|earli|already|古い|先の|既存|先ほど|承認済|送った後|以前",
    "private": r"private|non.public|非公開|プライベート",
    "residency": r"japan|country|region|境外|国内|海外|日本|リージョン|域内",
    "samebrowser": r"device|computer|pc|laptop|browser|端末|パソコン|ブラウザ",
    "other": r"another|other|different|second|別|違う|他の",
    "restore": r"resume|continue|reopen|retrieve|再開|開き直|引き継|復元",
    "identity": r"identity|employee|prove who|sso|authentication|本人確認|本人認証|本人保証|社員|身元|所属|本人性",
    "link": r"\blink\b|url|リンク",
    "comparison": r"compar|benchmark|before.and.after|replay|照合|比較|再実行",
    "build": r"software build|release|revision|app version|アプリ.{0,5}版|リビジョン|ビルド",
    "line": r"line number|line reference|行番号|引用行|行位置",
    "wrong": r"wrong|invalid|incorrect|false|mismatch|error|誤|違[いうっ]|ずれ|違反",
    "note": r"explanation|draft|clarification|advice|exception|理由|説明|下書き|案|補足|例外",
    "save": r"save|typ(?:e|ed|ing)|enter|record|submit|write|input|入力|保存|記入|記録|登録",
    "immediate": r"already|immedia|as soon as|automati|before approval|by itself|時点|すぐ|自動|そのまま|承認前",
    "subtract": r"subtract|infer|derive|calculat|差し引|引き算|逆算|推定|算出",
    "personal_share": r"employee.{0,18}(?:amount|pay|paid)|personal (?:pay|share)|本人(?:負担|.{0,3}支払)|自己負担",
    "missing": r"missing|absent|not (?:shown|stated|given)|without|不明|記載.{0,3}な|明記.{0,3}な|欠け",
    "universal": r"every|always|complet(?:e|eness)|guarantee|all (?:missing|omissions|exceptions)|no questions|100\s*%|すべて|全て|必ず|網羅|漏れなく|全条件|質問.{0,4}(?:ゼロ|0件)",
    "charge_approval": r"spending|expenditure|authoriz.{0,8}(?:expense|payment)|支出|支払承認|経費.{0,4}承認",
    "infer_role": r"why.{0,25}(?:use|need)|what.{0,18}(?:role|purpose)|why bother|何のため|なぜ.{0,12}(?:必要|使用|使)|役割|どこに.{0,5}(?:使|必要)",
    "execution": r"execut|deterministic|final decision|apply|applie|最終判定|適用|実行|決定論",
    "staff": r"experts?|reviewers?|staff|assessors?|employees?|担当者|ベテラン|経験者|熟練者",
    "benchmark": r"66[.]7|66[.]67|benchmark|earlier experiment|ベンチマーク|過去の比較試験",
    "source_of_rule": r"where.{0,20}(?:rule|answer).{0,14}(?:come|originate)|who.{0,12}(?:decide|supply|provide)|何を根拠に.{0,12}決め|誰.{0,8}(?:決め|決定)|条件をどこから",
    "chatbot": r"chatbot|chat bot|chatgpt|document assistant|document chat|チャット(?:ボット|ai)|文書対話",
    "alternative": r"compar|instead|rather than|better than|just use|different|why.{0,24}(?:use|need|choose)|違い|代わり|比較|で十分|でよい|でいい",
    "onsite": r"on.premis|stay.{0,18}(?:office|company|site)|(?:cannot|can't|never|mustn.t|not).{0,16}(?:leave|outside)|社外.{0,8}(?:出せ|出さ|出な|持ち出)|社内.{0,8}(?:限定|完結|とどめ|留め)",
    "data": r"documents?|data|originals?|files?|資料|原本|ファイル|データ|文書",
    "pixel": r"pixels?|megapixels?|画素|ピクセル",
    "image": r"image|png|jpeg|jpg|photo|画像|写真",
    "rollback": r"roll.{0,8}back|revert|restore.{0,12}(?:rule|version)|ロールバック|巻き戻|戻[しすせ]",
    "rule_version": r"rule|condition|version|history|承認条件|版|バージョン|履歴",
    "zero": r"\b(?:zero|0|false)\b|ゼロ|未確認.{0,6}いいえ|0円|0と",
    "state": r"case state|claim state|case status|案件.{0,4}状態|状態更新|ステータス|状態",
    "record": r"decision history|action record|execution receipt|audit (?:record|trail)|履歴|実行記録|証跡",
    "atomic": r"together|atomic|transaction|one (?:without|but not)|separately|同時|同じ.{0,4}処理|片方|一緒|別々|だけ|一括",
    "resume": r"later|resume|return|come back|pick.{0,4}up|再開|後から|あとで|後で|開き直",
    "processing": r"queued|pending|in.progress|processing|unfinished|処理中|読解中|待機中|キュー",
    "contractor": r"contractor|freelance|委託|請負",
    "rate": r"prorat|calendar.day|日割",
    "dispute": r"34,?000|3万4千|３万４千|33,?333|667",
    "duplicate": r"duplicat|repeat|twice|重複|二重|同じ番号",
    "invoice": r"\binvoic|請求書|請求番号",
    "delivery": r"deliver|shipment|納品|配送",
}
SEMANTIC_INTENTS = (
    ("K187", "rule gap universal"), ("K184", "rule gap source_of_rule"),
    ("K182", "approval rule charge_approval"), ("K186", "ai rule execution infer_role"),
    ("K188", "staff conflict"), ("K183", "benchmark ten measure"),
    ("K181", "tail duration rowan"), ("Q23", "concurrent tail"),
    ("Q04", "chatbot alternative"), ("Q32", "onsite data"), ("K125", "image pixel"),
    ("K152", "rollback rule_version"), ("E14", "missing zero"), ("K148", "state record atomic"),
    ("G02", "processing resume"), ("Q21", "contractor dispute"), ("Q01", "rule gap find"), ("Q07", "instruction terms person_billed"),
    ("Q08", "cite meaning"), ("Q06", "sam one_dollar"), ("Q06", "claim_doc terms unchanged differ"), ("K178", "rowan payer terms"),
    ("Q06", "terms one_dollar differ"), ("Q09", "owner person_billed terms"),
    ("Q10", "manager count changes"), ("Q11", "holdout outcome"),
    ("Q19", "successor learn"), ("Q17", "ten measure"), ("Q29", "confidence go"),
    ("Q27", "note save immediate"), ("Q14", "evidence replace approval previous"),
    ("Q20", "rowan read money total_runs"), ("Q20", "rule changes read money total_runs"), ("K180", "read money per_run rowan"),
    ("Q23", "concurrent read"), ("Q23", "tail duration"),
    ("Q32", "edge local"), ("E30", "edge millis"), ("K143", "same_priority conflict"),
    ("K144", "same_priority agree"), ("K100", "original open cite"),
    ("E32", "pdf scan"), ("K123", "pdf password"), ("K126", "video duration"),
    ("K179", "excel upload"), ("Q13", "original where upload"), ("G05", "queue read"),
    ("E29", "private residency"), ("K139", "active_job evidence replace"),
    ("K150", "approval link identity"), ("K158", "comparison build other"),
    ("K108", "other samebrowser restore"), ("K130", "cite line wrong"),
    ("E19", "subtract personal_share missing"), ("K121", "rate dispute"), ("Q28", "duplicate delivery invoice"),
)
SEMANTIC_INTENTS = tuple((key, frozenset(required.split())) for key, required in SEMANTIC_INTENTS)
CONCEPT_EXPRESSIONS = {key: re.compile(expr) for key, expr in CONCEPT_EXPRESSIONS.items()}


def _documented_relation(query, entries, known):
    features = {name for name, expr in CONCEPT_EXPRESSIONS.items() if expr.search(query)}
    found = [(key, required) for key, required in SEMANTIC_INTENTS
             if key in entries and required <= features]
    if not found:
        return known
    # Prefer the narrower of two otherwise equivalent interpretations. Other
    # independent relations remain separate choices for a compound question.
    selected = {key for key, required in found
                if not any(required < other for _, other in found)}
    if "K187" in selected or "K184" in selected:
        selected.discard("Q01")
    if "K181" in selected:
        selected.discard("Q23")
        selected.discard("Q20")
    if "K183" in selected:
        selected.discard("Q17")
    if "E30" in selected:
        selected.discard("Q32")
    if "K121" in selected:
        selected.discard("Q21")
    if "K180" in selected:
        selected.discard("Q20")
    if "K139" in selected:
        selected.discard("G05")
    if "Q07" in selected:
        selected.discard("Q09")
    if "K143" in selected:
        selected.discard("Q12")
    return sorted(selected) if selected else known


# Nine parallel questions about each published expense claim: claim, authorized
# dates, employee payment, company payment, hotel total, addressee, actual dates,
# decision and original evidence. Casey and Jamie have a tenth holdout question.
_EXPENSE_CASES = (
    (1, r"(?<![a-z])alex(?![a-z])|アレックス"), (10, r"(?<![a-z])sam(?![a-z])|サム"),
    (19, r"(?<![a-z])jordan(?![a-z])|ジョーダン"), (28, r"(?<![a-z])taylor(?![a-z])|テイラー"),
    (37, r"(?<![a-z])casey(?![a-z])|ケ[イー]シー"), (47, r"(?<![a-z])jamie(?![a-z])|ジェ[イー]ミー"),
)

# Require the actual field in the question. A name and a bare "how much" can
# refer to three different amounts. Likewise a date without an approved/actual
# qualifier does not distinguish the form from the receipt.
_EXPENSE_FIELDS = (
    (0, r"claim(?:ed)? (?:amount|sum)|amount (?:claimed|requested)|how (?:much|many dollars).{0,32}(?:claim\b|request\b|ask for)|(?:request|ask).{0,14}(?:reimburse|repay)|reimbursement request|申請額|申請金額|請求した(?:額|金額)|(?:いくら|何ドル).{0,9}申請|申請.{0,8}(?:いくら|何ドル)|精算に出した(?:額|金額)"),
    (1, r"(?:\bapproved|\bauthori[sz]ed|\bpermitted).{0,18}(?:dates?|stay|nights?)|(?:dates?|stay).{0,16}(?:approved|authori[sz]ed)|承認.{0,8}(?:日程|期間|宿泊日)|(?:認められた|許可された).{0,7}(?:日程|期間)"),
    (2, r"out.of.pocket|personal(?:ly| card)|employee(?:.s)? (?:card|payment|portion|share|paid)|own (?:card|money|funds|pocket)|paid (?:him|her|them)self|self.funded|本人(?:の)?(?:負担|支払|支出|カード)|自己負担|自腹|立[替て].{0,5}(?:額|金額|いくら)|自分で.{0,6}(?:払|負担|支出)|ポケットマネー"),
    (3, r"(?:company|corporat(?:e|ion)|employer|firm).{0,18}(?:portion|share|paid|prepaid|prepay|contribut|cover|subsid|deposit)|(?:paid|pre.?paid|covered) by (?:the |their |his |her )?(?:company|employer|firm)|会社.{0,10}(?:負担|前払|前に払|払った|立.?替|支払|持ち)|法人.{0,6}(?:負担|支払|カード)"),
    (4, r"hotel.{0,22}(?:total|charged)|(?:total|entire|whole|gross|full).{0,16}(?:hotel|bill|receipt|charge)|(?:receipt|hotel|bill).{0,10}(?:grand total|total)|宿泊(?:費|代)?(?:の)?(?:総額|合計)|(?:ホテル|領収書).{0,9}(?:総額|合計)|領収総額"),
    (5, r"addressee|billed to|made out to|addressed to|whose name.{0,20}(?:on|appear)|name.{0,8}on.{0,9}(?:bill|receipt)|(?:領収書|レシート).{0,6}(?:宛|名義)|(?:誰|どこ)宛|宛名|宛先"),
    (6, r"(?:actual(?:ly)?|receipt).{0,15}(?:stay|dates|arrival|departure|nights?)|(?:stay|nights?|dates?).{0,16}(?:match|differ|deviat)|(?:実際|実泊|領収書).{0,7}(?:日程|期間|宿泊日)|(?:日程|泊数|日付).{0,9}(?:一致|ずれ|合って)"),
    (7, r"(?:why|what).{0,35}(?:held|on hold|advanced|forwarded|returned|outcome|decision|status|result|next step|happened)|(?:did|does|could|can|was|is).{0,30}(?:go forward|advance|pass|escalated|sent back|put on hold)|(?:spending|expenditure).{0,18}approv|(?:approv|authoriz|sign off).{0,20}(?:spend|expenditure)|保留.{0,6}(?:訳|わけ|理由)|(?:なぜ|どうして).{0,18}(?:保留|進め|差し戻|通|上長|訂正)|(?:which way|what happened).{0,35}(?:file|claim).{0,14}go|(?:案件|申請|精算).{0,8}(?:結果|判定|結論|どうな|通った)|(?:最終的に|結局).{0,8}(?:どう|保留|通った)|(?:支出|精算).{0,5}(?:承認者|誰が承認)"),
    (8, r"(?:which|what|where).{0,22}(?:original (?:source|document|file)|source file|evidence file|case pdf)|原本.{0,7}(?:どこ|ファイル)|原資料.{0,8}(?:どこ|ファイル|pdf)|対象ファイル|出典ファイル"),
)

_CASE_OUTSIDE = re.compile(
    r"\b(?:if|hypothetical|suppose|instead|tomorrow|yesterday|private|my|our|salary|tax|shares?|stock|assets?|refund date|wire transfer|tips?|discount|passport|bank|phone|flight|breakfast|lunch|dinner|meal|currency|bitcoin|euros?|miles|points)\b"
    r"|(?:仮に|もし|だったら|としたら|ならば|私の|自社の|税額|税込|朝食|昼食|夕食|チップ|為替|ユーロ|ビットコイン|ポイント|旅券|口座|携帯|航空券)"
)

_INVOICE_DOCUMENT = re.compile(r"(?:\binv(?:oice)?\.?|請求書)\s*(?:no[.]?\s*)?[-#第]?\s*0?(14|16)(?!\d)")
_INVOICE_FIELDS = (
    (0, r"monthly|per month|月額|月単価"),
    (1, r"how many (?:service |billing |calendar )?days|(?:billing|service) period|何日|日数|対象期間"),
    (2, r"prorat|discrepanc|difference|expected (?:amount|fee)|before.tax|pre.tax|decision|outcome|held|on hold|calculated|日割|税抜額|差額|いくらずれ|どう判断|判定|結論|保留"),
    (3, r"which (?:agreement|contract)|contract (?:id|number)|matched (?:agreement|contract)|契約(?:番号|id)|どの契約|契約はどれ"),
)


def case_topic(query, entries):
    """Select one published case field, only for an unambiguous case and purpose."""
    if _CASE_OUTSIDE.search(query) or re.search(r"\bor\b|あるいは|または|それとも", query):
        return None
    people = [first for first, pattern in _EXPENSE_CASES if re.search(pattern, query)]
    invoices = set(_INVOICE_DOCUMENT.findall(query))
    if len(people) + len(invoices) != 1 or re.search(r"(?<![a-z])rowan(?![a-z])|ローワン", query):
        return None
    if invoices:
        first = 115 if invoices.pop() == "14" else 119
        fields = {offset for offset, pattern in _INVOICE_FIELDS if re.search(pattern, query)}
        # Day count and the computed figure are distinct. The word "proration"
        # can describe the context of both, so use the explicit day-count field.
        if fields == {1, 2} and not re.search(r"amount|how much|差額|金額|いくら", query):
            fields = {1}
    else:
        first = people[0]
        if re.search(r"\$\s*1(?!\d)|1(?:米)?ドル.{0,6}(?:差|ずれ|変更)|\b(?:currency|convert|compared? with|versus|what.?if)\b|何円|換算|比べ|比較", query):
            return None
        fields = {offset for offset, pattern in _EXPENSE_FIELDS if re.search(pattern, query)}
        if not fields and not re.search(r"company|employer|firm\b|corporate|会社|法人", query) and re.search(r"how (?:much|many dollars).{0,30}(?:pay|spend)\b|what (?:did|had).{0,28}(?:actually |personally )?(?:pay|spend)\b|(?:いくら|何ドル).{0,6}(?:支払|払った|払いました)|(?:払った|支払った).{0,5}(?:額|金額|いくら|何ドル)", query):
            fields.add(2)
        if fields == {1, 6} and re.search(r"match|differ|一致|ずれ|合って", query):
            fields = {6}
        if first in (37, 47) and re.search(r"hold.?out|held (?:back|out)|unseen|未見|未使用|条件作成.{0,9}(?:使|含)", query):
            fields.add(9)
    if len(fields) == 1:
        field = next(iter(fields))
        if people:
            # A date of payment or the person who authorized it is not the
            # amount shown on the receipt. Reject that mismatch in answer type.
            # "When did Sam submit?" requests a date. In "When Sam submitted,
            # whose name ...?" the main question requests a different field.
            date_requested = (re.search(r"^when\b|what date|何日に|いつ(?:支払|払)", query)
                              and not re.search(r",\s*(?:whose|what|who|how|which|where)\b", query))
            if (date_requested and field not in (1, 6)
                    or re.search(r"\bwho (?:paid|authorized|approved)|誰が(?:払|承認)", query)
                    and field not in (5, 7)):
                return None
            if re.search(r"(?<![a-z])(?:alex|sam|jordan|taylor|casey|jamie) (?:and|&|with) [a-z]", query):
                return None
        key = f"K{first + fields.pop():03d}"
        if key in entries:
            return key
    return None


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
NOTEBOOKLM = re.compile(r"(?<![a-z0-9])notebook\s*lm(?![a-z0-9])|ノートブック\s*(?:lm|エルエム)")
JT_NAME = re.compile(r"(?<![a-z0-9])jt(?![a-z0-9])|judgment transfer")
PRODUCT_COMPARISON = re.compile(
    r"\bdiffer\w* (?:from|than|to|between)|\b(?:differ|compare)\s*[?.!]*$|\bcompare (?:to|with|jt|notebook|judgment transfer)|"
    r"\bcompared (?:to|with)|\bversus\b|\bvs\b|instead of|rather than|\b(?:choose|use|prefer).{0,25}\bover\b"
    r"|違[いう]|異な|比較|比べ|代わり"
)
COMPETITOR_DETAIL = re.compile(
    r"\b(?:cost\w*|pric\w*|cheap\w*|fast\w*|speed|accur\w*|limit\w*|integrat\w*|privacy|security)\b"
    r"|料金|価格|費用|安い|速[さい]|精度|上限|連携|プライバシー|セキュリティ"
)
FIRST_USE = re.compile(r"first[- ]time|new to (?:jt|the app)|walkthrough|初めて|初回|実演|デモ")
OPEN_ORIGINAL_RECEIPT = re.compile(
    r"\b(?:open|view|see|inspect|find|locate) (?:the |an? )?original (?:hotel )?receipt\b(?!\s+(?:number|amount|date|total))"
    r"|(?:領収書の原本|元の領収書|原本の領収書)(?:は|を|って|が)?\s*(?:どこ|どの画面|どう.{0,5}(?:開|見))"
)
ID = re.compile(r"[qgek][0-9]{1,3}", re.I)

# Deictic questions provide no identity for a particular amount or difference.
# Offer distinct published examples, keeping the choice with the reader.
VAGUE_AMOUNTS = (
    (re.compile(r"(?:and |so )?(?:how much(?: (?:was|is) (?:it|that))?|(?:the |what )?amount|いくら(?:ですか|だった|でしたか)?|(?:その|あの)?金額(?:は|って)?)"),
     ("Q06", "Q20", "Q30")),
    (re.compile(r"(?:(?:and|so|then) )?(?:(?:what (?:is|was)|what about) )?(?:(?:the|that|this) )?(?:(?:dollar|yen|money) )?(?:figure|amount|sum|total)(?: in (?:dollars|yen))?"),
     ("Q06", "Q20", "Q30")),
    (re.compile(r"(?:what (?:was|is) )?(?:the |that )?(?:difference|discrepancy)|(?:その|あの|この)?(?:差額|金額差)(?:は|って|はいくら|は何)?"),
     ("Q06", "Q30", "E22")),
)
PRIVATE_LOOKUP = re.compile(
    r"(?:what|how much|show|count|who).{0,36}\b(?:my|our) (?:current |latest |uploaded )?(?:invoice|receipt|claim|case|employee|applicant)"
    r"|(?:amount|status|owner|total|name).{0,25}(?:i (?:just )?uploaded|my (?:uploaded )?(?:receipt|file|invoice))"
    r"|(?:私の|私が|今アップロードした|今登録した|自社の).{0,18}(?:申請|請求書|領収書|見積書|案件|ファイル|資料).{0,20}(?:金額|状態|結果|いくら|何ドル|何円|誰|連絡先|電話番号|住所|アドレス)"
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


def _source_info(url, label, language, answer_id):
    path, _, anchor = url.partition("#")
    filename = path.rsplit("/", 1)[-1]
    lines = re.fullmatch(r"L(\d+)(?:-L(\d+))?", anchor)
    location = ""
    if lines and not (filename in label and lines[1] in label):
        span = lines[1] + ("–" + lines[2] if lines[2] else "")
        location = f"{filename} · {span}行" if language == "ja" else f"{filename} · lines {span}"
    # The public API keeps the cited passage first. Reading views put its
    # accompanying source records ahead of a link back to the Q&A guide.
    guide = bool(re.fullmatch(r"(?:jury|product)-qa-(?:en|ja)\.md", filename))
    if guide or (filename == "rowan-review.json" and anchor == "L11-L15"):
        location = ""
    if filename.startswith("finale-recheck"):
        location = re.sub(r"^finale-recheck\.(?:md|json) · ", "", location)
    read_url = reading_url(url, language, answer_id=answer_id, label=label)
    return {"url": url, "read_url": read_url, "label": label, "location": location, "is_qa_guide": guide}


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
            sources = {primary: _source_info(primary, label, language, key)}
            for source in item.get("sources", []):
                url = _pinned_url(source["url"], revision)
                sources[url] = _source_info(url, source["label"], language, key)
            for path, en_label, ja_label in ADDITIONAL_SOURCES.get(key, ()):
                if key == "Q06" and language == "ja" and path.endswith("-en.jpg"):
                    path = path.replace("-en.jpg", ".jpg")
                url = PREFIX + path
                sources[url] = _source_info(url, ja_label if language == "ja" else en_label, language, key)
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
        "schema_version": "1.0", "domain_id": "public_help", "version": 3,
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


# Outside the released materials, these questions have no documented answer.
UNPUBLISHED_REQUEST = re.compile(
    r"\b(?:certified connector|certified for|oracle|netsuite|salesforce|workday|sap|penalty fee|minimum purchase|licen[sc]es?|subscription|service.level agreement|guaranteed uptime)\b"
    r"|(?:座席|旅券|携帯電話|自宅の住所|違約金|最優秀賞|来年度の料金|当社の規程|増設するリージョン)"
)
UNRECORDED_CASE_FIELD = re.compile(
    r"\b(?:airfare|plane|flight|taxi|cab|airline|salary|wages|tips?|earnings|loyalty|points|bank|passport|breakfast|dinner|meal|exchange rate)\b"
    r"|which (?:credit |payment )?card|card (?:brand|number|issuer)|earn per (?:month|week|hour)"
    r"|航空|飛行機|タクシー|朝食|食費|年収|月給|給料|ポイント|マイル|カード.{0,10}(?:番号|銘柄|種類|会社)|チップ|口座|旅券"
)
CASE_PERSON = re.compile(r"\b(?:alex|sam|jordan|taylor|casey|jamie|rowan)\b|アレックス|サム|ジョーダン|テイラー|ケ[イー]シー|ジェ[イー]ミー|ローワン")
NUMERIC_CLAIM = re.compile(r"[$¥€£%]|\b(?:users?|requests?|reviewers?|cases?|dollars?|percent|seconds?|minutes?|documents?)\b|同時|[人件名円秒分回割]|ドル")
ESTIMATE = re.compile(r"\b(?:millions?|billions?|\d+\s*[mk])\b.{0,22}(?:files?|docs?|documents?|users?|receipts?)|(?:万|億).{0,4}(?:件|人|文書|ファイル)")


# Editing the password on an original file is a different operation from
# admitting that file to JT. The published guide only explains admission.
EDIT_PASSWORD = re.compile(
    r"(?:how (?:do|can|should|would) (?:i|we)|instructions? (?:to|for)).{0,32}"
    r"(?:change|set|reset|recover|remove).{0,40}password"
    r"|(?:パスワード|暗証番号).{0,8}(?:変更|設定|再設定|解除).{0,12}(?:方法|仕方|手順|するには)"
)
INVOICE_BILLING_PERIOD = re.compile(r"\bmonthly\b|\bper month\b|月額")
INVOICE_RATE = re.compile(r"\b(?:rate|fee|amount|charge|retainer|cost)\b|報酬|単価|料金|月額(?:は|いくら)")
PRODUCT_PRICE = re.compile(r"\b(?:jt|license|subscription|platform|plan|seat)\b|製品|サービス|ソフト|プラン|ライセンス")


UNPUBLISHED_MEASUREMENT = re.compile(
    r"(?:claude|sonnet|gpt[- ]?\d|gpt-?[a-z0-9.]+).{0,65}(?:cost|spend|dollars?|latency|time|費用|いくら|何秒)|"
    r"(?:cost|spend|dollars?|latency|time).{0,65}(?:claude|sonnet|gpt[- ]?\d)|"
    r"(?:storage|firestore|bucket).{0,35}(?:bill|fees?|cost|price|料金|費用)|"
    r"(?:electricity|energy consumption|消費電力|電気代)|"
    r"(?:page views|video views|\bviews per|\bviews did|audience size|attendance figures?|"
    r"(?:number of|how many) (?:attendees|visitors|spectators)|来場者数|観客数|再生(?:数|回数|され)|アクセス数)|"
    r"(?:promot(?:ed|ion)|salar(?:y|ies)|passport|airfare|私たちの予算)|"
    r"(?:reviewers?|people|employees?).{0,25}(?:confidence|independently agreed)|"
    r"翻訳.{0,20}(?:精度|何パーセント)|何人.{0,15}(?:泊まり|宿泊した)"
)


def _quantities(value):
    # Split thousands separators only inside numbers. A comma after a number
    # is ordinary punctuation. Convert compact English/Japanese magnitudes.
    value = re.sub(r"(?<=\d),(?=\d)", "", _normalize(value))
    def japanese(match):
        return str(int(match[1]) * 10000 + int(match[2] or 0) * 1000)
    value = re.sub(r"(\d+)万(?:(\d+)千)?", japanese, value)
    value = re.sub(r"(\d+)千", lambda m: str(int(m[1])*1000), value)
    values = set()
    for match in re.finditer(r"(?<![a-z0-9])(\d+(?:[.]\d+)?)(?:\s*(million|billion|thousand|[mk])\b)?", value):
        scale = {"billion": 1000000000, "million": 1000000, "m": 1000000, "thousand": 1000, "k": 1000}
        values.add(Decimal(match[1]) * scale.get(match[2],1))
    return values


def _unsupported_quantity(query, answer):
    if not NUMERIC_CLAIM.search(query):
        return False
    # Example IDs and product version suffixes are not amounts.
    requested = _quantities(query)
    supported = _quantities(answer)
    missing = requested - supported
    if (len(missing) == 1 and re.search(r"about|approx|roughly|約|およそ", query)
            and any(abs(n - next(iter(missing))) <= abs(n)*Decimal("0.05") for n in supported)):
        return False
    if not missing:
        return False
    # Upper-tail "slowest 5%" and the documented 95th percentile describe the same tail.
    if missing == {5} and 95 in supported and re.search(r"slow|tail|遅", query):
        return False
    # Japanese notation 3万4千円 etc. and dates are handled by their dedicated
    # documented question, as are checks against an explicit file-duration limit.
    if re.search(r"(?:動画|mp4|video)", query) and re.search(r"max|limit|上限|まで|長さ", answer, re.I):
        return False
    return True


def answer(question, language="en"):
    """Return the public help disposition, its policy trace, and any cited passage."""
    revision, entries, weights = _index()
    policy = _policy()
    lang = language if language in LANGUAGES else "en"

    hint = {}
    check_quantity = False

    def result(keys=(), coverage=0.0, related=False, concept=False):
        matches = [entries[key][0][lang] for key in keys]
        if (check_quantity and len(matches) == 1
                and _unsupported_quantity(query, matches[0]["answer"] + " " + matches[0]["question"])):
            related, coverage, concept = True, 0.0, False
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

    literal = _exact(query, entries, set())
    if literal:
        return result(literal, 1.0)
    check_quantity = True
    if (UNPUBLISHED_REQUEST.search(query) or UNPUBLISHED_MEASUREMENT.search(query) or ESTIMATE.search(query)
            or ("pdf" in query and EDIT_PASSWORD.search(query))
            or (CASE_PERSON.search(query) and UNRECORDED_CASE_FIELD.search(query))):
        return result()

    if re.fullmatch(r"(?:which|what) (?:approval|version|comparison|file|one)(?: did you mean| was that)?[?!.]*|(?:どの|どっちの)(?:承認|版|ファイル)(?:のどっちの話|の話|のこと)?(?:ですか)?[?。！]*", query):
        return result()
    if (PRIVATE_LOOKUP.search(query) or
            re.search(r"private (?:file|upload).{0,45}(?:another|other) workspace|(?:今夜|今日|明日).{0,18}(?:宿泊費|ホテル代|ホテル).{0,15}(?:最安|安い)|(?:最安|安い).{0,15}(?:宿泊費|ホテル代)", query)):
        return result()
    bare = query.strip(" ?？。.!！")
    for pattern, keys in VAGUE_AMOUNTS:
        if pattern.fullmatch(bare):
            return result([key for key in keys if key in entries], related=True)

    # Operational prices and unrelated live data must never acquire a demo answer.
    if COMMERCIAL_PRICE.search(query):
        # Named invoice evidence includes a contractual monthly rate. Other
        # commercial or deployment prices are outside the public help sources.
        if (_INVOICE_DOCUMENT.search(query) and INVOICE_RATE.search(query)
                and not COMMERCIAL_PRICE.search(INVOICE_BILLING_PERIOD.sub("", query))
                and not PRODUCT_PRICE.search(query)):
            invoice_rate = case_topic(query, entries)
            if invoice_rate in ("K115", "K119"):
                return result([invoice_rate], concept=True)
        return result()
    if NOTEBOOKLM.search(query):
        # The guide describes JT's workflow. It has no NotebookLM support or benchmark data.
        if JT_NAME.search(query) and PRODUCT_COMPARISON.search(query) and not COMPETITOR_DETAIL.search(query):
            return result(["Q04"], concept=True)
        return result()
    if re.search(r"\b(?:gold|crude oil|bitcoin) (?:cost|price)|price of (?:gold|crude oil|bitcoin)|金相場|原油価格", query):
        return result()
    exact = _exact(query, entries, _terms(query))
    if exact:
        return result(exact, 1.0)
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
    if (FIRST_USE.search(query) and OPEN_ORIGINAL_RECEIPT.search(query) and not rowan
            and not any(re.search(pattern, query) for _, pattern in _EXPENSE_CASES)):
        own_file = re.search(r"\b(?:my|our) (?:own |private )*(?:workspace|receipt|file|upload)|\buploaded\b"
                             r"|自分の|私の|自社の|登録した|アップロードした", query)
        return result(["K100" if own_file else "Q31"], concept=True)
    cues = _documented_relation(query, entries, jury_topics(query))
    selected_case = case_topic(query, entries)
    if selected_case and not cues:
        return result([selected_case], concept=True)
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
    if concepts and not re.search(r"\band (?:also |who|where|why|how|what)\b|それと|さらに|それから", query):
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
        # Both searches can contribute an option. The title-only route must not
        # erase a better answer identified by the actual passage and its aliases.
        choices = list(dict.fromkeys([nearby[0], *passage["ids"], *nearby[1:]]))[:4]
        return result(choices, best)
    return result(passage["ids"], related=True)
