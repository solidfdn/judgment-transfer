#!/usr/bin/env python3
"""Publish the bilingual Ask JT reference from the canonical question and source records."""
import argparse
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
FIXTURES = ("help_catalog", "help_edge_topics", "help_supplement")

# A topic can bring together records from more than one fixture.
SECTIONS = (
    ("jury", "Finale jury questions", "決勝審査での質問", "Q01-Q32"),
    ("workspace", "Starting, reviewing and resuming work", "業務の開始・資料の確認・作業の再開", "G01-G09 K097-K114"),
    ("approvals", "Approvals and rule execution", "承認とルールの適用", "E01-E05 E26 E37 K143-K152"),
    ("rules", "Defining and testing decision rules", "判断条件の定義と検証", "E06-E14 E38-E39"),
    ("handover", "Handover, history and case comparisons", "引き継ぎ・履歴・案件の比較", "E15-E18 E40-E42 E44 K153-K159"),
    ("deployment", "Budgets, processing locations and the on-device edition", "予算・処理場所・端末内での実行", "E27-E31 E43"),
    ("materials", "Files, citations and queued reviews", "ファイル形式・根拠の照合・読解の受付", "E32-E34 K123-K142 K179"),
    ("expense-rules", "How the expense rules apply", "経費精算の条件をどう適用するか", "E19-E23 E25"),
    ("expense-four", "The four original expense claims", "最初の経費申請4件", "K001-K036"),
    ("expense-holdout", "Casey and Jamie’s additional expense claims", "追加の経費申請2件（ケイシー、ジェイミー）", "K037-K056"),
    ("keys", "Key-return procedure and cases", "鍵の返却手順と案件例", "K057-K076"),
    ("invoices", "Invoice routing and contractor fees", "請求書の承認回付と業務委託料の照合", "E24 K077-K096 K115-K122"),
    ("evidence", "Demonstration evidence, measured results and limits", "実演の根拠・測定結果・適用範囲", "E35-E36 K160-K163 K177-K178 K180-K188"),
)

TEXT = {
    "en": {
        "title": "Judgment Transfer | Product Q&A",
        "intro": "Browse {count} questions about how JT works, what the finale demonstrated and what the tests measured. Each answer links to the supporting document, source code or case record.",
        "jury": "32 selected jury questions and printable PDF",
        "ask": "Ask JT in the workspace",
        "contents": "Contents",
        "sources": "Sources",
    },
    "ja": {
        "title": "Judgment Transfer｜製品Q&A",
        "intro": "JTの操作、決勝実演の内容、検証結果を{count}問にまとめました。各回答の末尾から、根拠となる資料・実装・案件記録を確認できます。",
        "jury": "決勝審査の32問・印刷用PDF",
        "ask": "作業画面でJTに質問する",
        "contents": "目次",
        "sources": "根拠",
    },
}


def section_ids(ranges):
    for token in ranges.split():
        first, separator, last = token.partition("-")
        if not separator:
            yield first
            continue
        if first[0] != last[0] or len(first) != len(last):
            raise ValueError(f"Invalid question range {token}")
        width = len(first) - 1
        for number in range(int(first[1:]), int(last[1:]) + 1):
            yield f"{first[0]}{number:0{width}d}"


def read_entries():
    entries = {}
    for fixture in FIXTURES:
        data = json.loads((ROOT / "app" / "fixtures" / f"{fixture}.json").read_text(encoding="utf-8"))
        for entry in data["entries"]:
            key = entry["id"]
            if key in entries:
                raise ValueError(f"Duplicate fixture ID {key}")
            entries[key] = entry
    ordered = [key for *_, ranges in SECTIONS for key in section_ids(ranges)]
    missing = set(entries) - set(ordered)
    extra = set(ordered) - set(entries)
    if missing or extra or len(ordered) != len(set(ordered)):
        raise ValueError(f"Check section assignments. Missing {sorted(missing)}, extra {sorted(extra)}, or duplicate ID.")
    return entries


def md_text(value):
    # The fixture contains plain text, including literal currencies and API names.
    for mark in ("\\", "`", "*", "_", "[", "]", "<", ">", "$"):
        value = value.replace(mark, "\\" + mark)
    return value


def render(entries, lang):
    ui = TEXT[lang]
    lines = [
        f"# {ui['title']}", "",
        "[English](product-qa-en.md) · [日本語](product-qa-ja.md)", "",
        ui["intro"].format(count=len(entries)), "",
        f"[{ui['jury']}](jury-qa-{lang}.md) · "
        f"[{ui['ask']}](https://judgment-transfer-unql76xapq-an.a.run.app/help/?lang={lang}#ask-jt)", "",
        f"## {ui['contents']}", "",
    ]
    sections = []
    for anchor, en_title, ja_title, ranges in SECTIONS:
        title = en_title if lang == "en" else ja_title
        keys = list(section_ids(ranges))
        lines.append(f"- [{title}](#{anchor}) ({len(keys)})")
        sections.append((anchor, title, keys))
    for anchor, title, keys in sections:
        lines.extend(["", f'<a id="{anchor}"></a>', "", f"## {title}"])
        for key in keys:
            item = entries[key][lang]
            sources = " · ".join(f"[{md_text(s['label'])}]({s['url']})" for s in item["sources"])
            if not sources:
                raise ValueError(f"Missing sources for {lang}/{key}")
            answer = "\n\n".join(md_text(line) for line in item["answer"].splitlines())
            lines.extend([
                "", f'<a id="{key.lower()}"></a>', "", f"### {key} · {md_text(item['question'])}",
                "", answer, "", f"**{ui['sources']}** {sources}",
            ])
    return "\n".join(lines) + "\n"


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--check", action="store_true", help="Check both guides without writing changes.")
    args = parser.parse_args()
    entries = read_entries()
    stale = []
    for lang in TEXT:
        path = ROOT / "docs" / "qa" / f"product-qa-{lang}.md"
        data = render(entries, lang).encode("utf-8")
        if args.check:
            if not path.is_file() or path.read_bytes() != data:
                stale.append(str(path.relative_to(ROOT)))
        else:
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_bytes(data)
    if stale:
        parser.exit(1, "Run tools/build_product_qa.py to update " + ", ".join(stale) + "\n")
    print(f"{len(entries)} questions in each guide (en, ja).")


if __name__ == "__main__":
    main()
