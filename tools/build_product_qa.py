#!/usr/bin/env python3
"""Publish the bilingual Ask JT reference from the canonical question and source records."""
import argparse
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "app"))
from help_answers import answer as help_answer
from help_topic_groups import SECTIONS, section_ids

FIXTURES = ("help_catalog", "help_edge_topics", "help_supplement")
HELP_BASE = "https://judgment-transfer-unql76xapq-an.a.run.app/help/"


TEXT = {
    "en": {
        "title": "Judgment Transfer | Product Q&A",
        "intro": "Explore {count} questions about using JT, applying approved rules and checking the results. Select a question to see its answer and supporting material in JT.",
        "browse": "Browse questions by topic in JT",
        "ask": "Ask JT a question",
        "contents": "Contents",
        "sources": "Sources",
    },
    "ja": {
        "title": "Judgment Transfer｜製品Q&A",
        "intro": "JTの操作、承認した条件の使い方、判断結果の確かめ方を{count}問にまとめました。質問を選ぶと、JTで回答と根拠を確認できます。",
        "browse": "JTで質問をテーマから探す",
        "ask": "JTに質問する",
        "contents": "目次",
        "sources": "根拠",
    },
}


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
        f"[{ui['browse']}]({HELP_BASE}questions?lang={lang}) · "
        f"[{ui['ask']}]({HELP_BASE}?lang={lang}#ask-jt)", "",
        f"## {ui['contents']}", "",
    ]
    sections = []
    for anchor, en_title, ja_title, ranges in SECTIONS:
        title = en_title if lang == "en" else ja_title
        keys = list(section_ids(ranges))
        lines.append(f"- [{title}](#{anchor}) ({len(keys)})")
        sections.append((anchor, title, keys))
    for anchor, title, keys in sections:
        if anchor == "basics":
            lines.append('<a id="jury"></a>')  # Preserve incoming links to the original section.
        lines.extend(["", f'<a id="{anchor}"></a>', "", f"## {title}"])
        for key in keys:
            item = entries[key][lang]
            published = help_answer(key, lang)["matches"][0]["sources"]
            primary = [source for source in published if not source["is_qa_guide"]]
            # The repository guide also works before or between Cloud Run releases.
            # Cite original evidence here; headings open the corresponding answer in JT.
            sources = " · ".join(
                f"[{md_text(source['label'])}]({source['url']})" for source in primary
            )
            if not primary and published:
                ref = published[0]
                document_and_anchor = ref["url"].rsplit("/", 1)[-1]
                sources = f"[{md_text(ref['label'])}]({document_and_anchor})"
            if not sources:
                raise ValueError(f"Missing sources for {lang}/{key}")
            answer = "\n\n".join(md_text(line) for line in item["answer"].splitlines())
            lines.extend([
                "", f'<a id="{key.lower()}"></a>', "", f"### [{key} · {md_text(item['question'])}]({HELP_BASE}?lang={lang}&answer={key}#ask-jt)",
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
