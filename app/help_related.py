"""Rank candidate published passages for a long question when the guide title search is inconclusive."""
import math
import re
import unicodedata
from collections import Counter
from dataclasses import dataclass

# Normalize inflections and common alternate words used for the same product concept.
LEXICON = (
    "invoice bill billing 請求書 請求", "claim reimbursement expenses 申請 精算", "receipt 領収書 受領書",
    "policy procedure sop handbook manual 規程 手順書 マニュアル",
    "expert veteran experienced ベテラン 経験者", "successor replacement inherit handover trainee 後任 引継 引継ぎ 引き継ぎ",
    "source original evidence 原本 根拠", "recorded saved recording replay 再生 保存済み 収録",
    "live stage onstage fresh ライブ 当日 その場", "prompt instruction hint clue cue tip steer nudge 誘導 ヒント プロンプト 依頼文 指示",
    "upload uploader uploading uploaded 登録 アップロード", "model inference モデル 推論",
    "private privacy access 閲覧 プライバシー", "funds finance 支払 財務",
    "same identical equal matching fixed constant frozen unchanged 一致 固定 同じ 同一", "prior previous earlier original 元 以前",
    "unknown absent unstated unwritten undocumented missing unmentioned omitted 不足 未記載 書かれていない",
    "unseen holdout 未見 未使用", "detect spot notice discover find 見つけ 気づ",
    "approval authorize approve approved signoff 承認", "old outdated expired changed replaced updated 差し替え 改訂",
    "book booking reservation 予約", "invoice-number 請求番号", "addressee 宛名",
    "amount sum total 金額 合計", "employee claimant traveller traveler 申請者 社員 本人",
    "duplicate repeated 重複", "case 案件", "advance proceed forward eligible 通過",
    "discrepancy difference mismatch 不一致 差額 食い違い", "criterion criteria indicator metric kpi 指標",
    "risk error erroneous incorrect 誤り", "check verify verification 照合 確認 検証",
    "reproduce reproducible repeatable reproducibility repeat recheck 再実行 再現性 再現",
    "site premises offline locally onsite offline 端末内 オンプレ",
    "cost price cents spend spending fees token-cost 料金 費用", "latency duration timing seconds fast speed 秒数 秒 時間",
    "experiment benchmark trial test 試験 テスト", "concurrent simultaneously simultaneous 同時 同時実行",
    "success probability confidence threshold 閾値 確信度", "gap exception 例外",
    "priority rank ranked precedence 優先順位", "publish published release 公開",
    "pilot rollout adoption trial 導入 試行", "team group 部署 チーム",
    "proration prorated prorate 日割", "split divided prepaid deposit prepayment 前払 前払い",
    "staged phased 分割", "customer client 顧客", "determine decision 判断 判定",
    "whereabouts location 地域 所在", "finalize finalise 確定",
    "image scanned scan スキャン", "video footage movie 動画", "suggest propose proposal condition 条件",
    "service architecture cloud サービス クラウド 構成", "queue queued queuing キュー",
)
# Common conversational words carry little evidence about the question.
EXTRA_STOP = set("""
another after before just really exactly suppose sure already well actually want wants need needs
needed happen happened might suddenly through no all some part only got too still above can sometime
something put though enough just takes took reached twice current enough person previous once both out
there also given giving following least service system first mean means makes one
""".split())
WORDS = re.compile(r"[a-z]+|[0-9]+(?:\.[0-9]+)?|[ァ-ヿー]+|[一-鿿々]+")
KANJI = re.compile(r"[一-鿿]")
PRICING = re.compile(
    r"\b(?:per (?:seat|month|user|year)|pric(?:ing|e) plan|enterprise licen[sc]e|subscription|"
    r"monthly (?:charge|cost|price|rate|plan)|annual (?:charge|cost|price|rate|plan))\b"
    r"|月額(?:料金|費用|プラン)|料金プラン|サブスク|利用料.{0,4}(?:月|年)"
)


# These requests ask for a live market quote or a specific identifier. The public
# guide contains historical demonstrations and no lookup service for those facts.
UNSUPPORTED_LOOKUP = re.compile(
    r"\b(?:exchange rate|currency rate|market price|stock price|forex|share price|trading price)\b"
    r"|為替(?:相場|レート)|交換レート|(?:今|現在|今日).{0,12}(?:株価|相場)"
    r"|\b(?:room|phone|telephone|passport|mobile|card|account|flight|tracking) (?:number|no\.)\b"
    r"|\b(?:thread count|contact number|postal address|home address|(?:e-?mail) address|wifi password)\b"
    r"|(?:客室|部屋|携帯|電話|旅券|便|口座|カード|追跡)番号|取引先.{0,6}連絡先|メールアドレス|電子メールアドレス|スレッド数|糸密度"
)


def _normalize(text):
    return unicodedata.normalize("NFKC", text).casefold().replace("’", "'").replace("'", "")


def _stem(word):
    if len(word) > 5 and word.endswith("ing"):
        base = word[:-3]
        return base[:-1] if base[-1] == base[-2] else base
    if len(word) > 5 and word.endswith(("ies", "ied")):
        return word[:-3] + "y"
    if len(word) > 5 and word.endswith("ed"):
        return word[:-2]
    if len(word) > 3 and word.endswith("s") and not word.endswith("ss"):
        return word[:-1]
    return word


CONCEPTS = {_stem(word): str(index) for index, group in enumerate(LEXICON) for word in group.split()}
JAPANESE_CONCEPTS = [(word, concept) for word, concept in CONCEPTS.items() if re.search(r"[ぁ-鿿]", word)]


def _features(text, stop):
    text = _normalize(text)
    words = set()
    concepts = set()
    for word in WORDS.findall(text):
        if word in stop or word in EXTRA_STOP:
            continue
        if KANJI.search(word) and len(word) > 1:
            words.update(word[i:i + 2] for i in range(len(word) - 1))
        else:
            base = _stem(word)
            words.add(base)
            if base in CONCEPTS:
                concepts.add(":" + CONCEPTS[base])
    for word, concept in JAPANESE_CONCEPTS:
        if word in text:
            concepts.add(":" + concept)
    return words | concepts


@dataclass(frozen=True)
class Candidate:
    score: float
    ident: str
    coverage: float
    evidence_agrees: bool


class PassageSearch:
    def __init__(self, entries, stop):
        self.stop = stop
        self.documents = {}
        frequencies = Counter()
        for ident, (local, phrases, *_) in entries.items():
            aliases = [_features(phrase, stop) for phrase in phrases]
            titles = set().union(*aliases)
            body = _features(" ".join(local[lang]["answer"] for lang in ("ja", "en")), stop)
            self.documents[ident] = (aliases, titles, body)
            frequencies.update(titles | body)
        size = len(self.documents)
        self.weight = {term: math.log1p((size - count + 0.5) / (count + 0.5))
                       for term, count in frequencies.items()}

    def match(self, query):
        empty = {"ids": [], "verified": False, "coverage": 0.0}
        normalized = _normalize(query)
        if PRICING.search(normalized) or UNSUPPORTED_LOOKUP.search(normalized):
            return empty
        terms = _features(query, self.stop)
        words = {x for x in terms if not x.startswith(":")}
        known_words = words & self.weight.keys()
        if len(known_words) < 2 or len(known_words) < 0.32 * len(words):
            return empty
        # Unknown terms still count against coverage, so a familiar incidental
        # product word cannot route an unrelated query to an unrelated answer.
        possible = sum(self.weight.get(term, 1.8) for term in terms)
        ranked = []
        for ident, (aliases, title, body) in self.documents.items():
            hits = terms & (title | body)
            if len(hits & words) < 2 or not (title & terms):
                continue
            title_weight = sum(self.weight[t] for t in hits & title)
            body_weight = sum(self.weight[t] for t in hits - title)
            strongest_alias = max((sum(self.weight[t] for t in hit) for alias in aliases
                                   if (hit := terms & alias)), default=0)
            score = title_weight * 0.35 + strongest_alias * 0.65 + body_weight * 0.62
            coverage = sum(self.weight[t] for t in hits) / possible
            if score >= 3.8 and coverage >= 0.36:
                # Titles/aliases and passage text independently support the intent.
                # Multiple lexical facts are required, not several synonyms for one word.
                title_hits, body_hits = words & title, words & body
                distinctive = {term for term in words & hits if self.weight[term] >= 1.8}
                numbers_supported = all(not term[0].isdigit() or term in hits for term in words)
                evidence_agrees = (len(words & hits) >= 3 and len(title_hits) >= 2
                                   and len(body_hits) >= 2 and len(distinctive) >= 2
                                   and numbers_supported)
                ranked.append(Candidate(score, ident, coverage, evidence_agrees))
        ranked.sort(key=lambda item: (-item.score, item.ident))
        if not ranked:
            return empty
        best = ranked[0]
        runner_up = ranked[1].score if len(ranked) > 1 else 0.0
        verified = (best.coverage >= 0.74 and best.evidence_agrees
                    and best.score >= 1.25 * runner_up and best.score - runner_up >= 2.0)
        if verified:
            return {"ids": [best.ident], "verified": True, "coverage": best.coverage}
        minimum = max(3.8, best.score * 0.56)
        return {"ids": [item.ident for item in ranked[:3] if item.score >= minimum],
                "verified": False, "coverage": best.coverage}


# The underlying catalogue is loaded once. Use identity to refresh the derived
# index when a new catalogue is loaded (including during a test reload).
_index_inputs = None
_search = None


def related_match(query, entries, stop):
    """Return ranked public IDs, measured lexical coverage, and the evidence check."""
    global _index_inputs, _search
    if _index_inputs is not entries:
        _search = PassageSearch(entries, stop)
        _index_inputs = entries
    return _search.match(query)


def related_candidates(query, entries, stop):
    """Return the IDs of candidate passages."""
    return related_match(query, entries, stop)["ids"]
