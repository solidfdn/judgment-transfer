"""Read only the frozen public passages included in the help release."""
import hashlib
import json
import re
from functools import lru_cache
from pathlib import Path
from urllib.parse import urlencode

ROOT = Path(__file__).resolve().parent
STORE = ROOT / "fixtures" / "help_sources"
CATALOG = STORE / "index.json"
REVISION = "235425cad2a3669573c23bae12e4ce6b784effdc"
PREFIX = f"https://github.com/solidfdn/judgment-transfer/blob/{REVISION}/"

# Original files that readers can inspect alongside a question.
ADDITIONAL_SOURCES = {
    "Q01": [
        ("docs/qa/rowan-review.json#L11-L15", "Original travel procedure, line 3", "元の出張旅費規程（3行目）"),
        ("docs/qa/AQ-4176.pdf", "Rowan’s original receipt, page 2", "ローワンさんの領収書（2ページ目）"),
    ],
    "Q06": [
        ("app/web/samples/receipts/USD-261002.pdf", "Sam’s original receipt, page 2", "サムさんの元の領収書（2ページ目）"),
        ("docs/screenshots/06-changed-amount-en.jpg", "Document review of the changed amount", "金額変更後の読解結果"),
    ],
    "Q31": [
        ("app/web/samples/receipts/USD-261002.pdf", "Sam’s original receipt, page 2", "サムさんの元の領収書（2ページ目）"),
    ],
}

def identifier(url):
    return hashlib.sha256(url.encode()).hexdigest()[:32]


@lru_cache(maxsize=1)
def passages():
    return json.loads(CATALOG.read_text(encoding="utf-8"))


def reading_url(url, lang, *, answer_id=None, case_id=None, label=""):
    key = identifier(url)
    if key not in passages():
        raise ValueError("The cited public passage is missing from this release.")
    query = {"lang": lang}
    if answer_id:
        query["answer"] = answer_id
    elif case_id:
        query["case"] = case_id
    fragment = ""
    if url.endswith(".pdf"):
        page = re.search(r"(?:page\s+(\d+)|(\d+)\s*ページ)", label, re.I)
        if page:
            fragment = "#page=" + (page[1] or page[2])
    return "/help/sources/" + key + "?" + urlencode(query) + fragment


def attach_case_sources(case, lang):
    for section in (case, case.get("before")):
        if section:
            for source in section["sources"]:
                source["read_url"] = reading_url(source["url"], lang, case_id=case["id"])
    return case


def render_passage(source, language):
    """Format quoted documentation for reading; never evaluate HTML in archived material."""
    path, text = source["path"], source["text"]
    labels = source["labels"]
    label = labels.get(language) or labels.get("en") or labels.get("ja")
    title = label or ("根拠資料" if language == "ja" else "Source passage")
    result = {"title": title, "blocks": [], "start": source["start"]}
    blocks = result["blocks"]

    if path.endswith("rowan-review.json") and source["anchor"] == "L1-L75":
        before, after = json.loads(text)["reviews"]
        question = before["questions"][0]
        ja = language == "ja"
        blocks.extend([
            ("heading", "元の規程と領収書" if ja else "Original procedure and receipt"),
            ("line", ("規程3行目" if ja else "Procedure, line 3") + " · " + before["policy_lines"][2]),
            ("line", ("領収書2ページ目" if ja else "Receipt, page 2") + " · AQ-4176.pdf · Rowan Ellis"),
            ("heading", "Geminiが確認したこと" if ja else "Gemini’s question"),
            ("line", question["question"]),
            ("line", question["why_needed"]),
            ("heading", "規程を補足した後" if ja else "After the procedure was clarified"),
            ("line", ("追加した6行目" if ja else "New line 6") + " · " + after["policy_lines"][5]),
            ("line", ("確認質問の件数　" if ja else "Questions raised: ") +
                     f"{len(before['questions'])} → {len(after['questions'])}"),
            ("original", text),
        ])
    elif path.endswith("rowan-review.json") and source["anchor"] == "L11-L15":
        for index, line in enumerate(text.splitlines(), 1):
            blocks.append(("line", f"{index}. " + json.loads(line.strip().rstrip(","))))
    elif path.endswith("help_content.json"):
        for line in text.splitlines():
            line = line.strip().rstrip(",")
            try:
                value = json.loads(line)
            except ValueError:
                try:
                    value = next(iter(json.loads("{" + line + "}").values()))
                except (ValueError, StopIteration):
                    value = None
            if isinstance(value, str):
                blocks.append(("line", value))
        if not blocks:
            blocks.append(("code", text))
    elif path.endswith(".md"):
        table = []
        for raw in text.splitlines():
            line = re.sub(r"\[([^\]]+)\]\([^)]+\)", r"\1", raw).replace("**", "").replace("`", "").strip()
            if line.startswith("|"):
                cells = [cell.strip() for cell in line.strip("|").split("|")]
                if all(re.fullmatch(r"[: -]+", cell) for cell in cells):
                    continue
                if not table:
                    blocks.append(("table", table))
                table.append(cells)
            else:
                table = []
                if line and not line.startswith("<a "):
                    blocks.append(("heading", line.lstrip("# ")) if line.startswith("#") else ("line", line))
    else:
        blocks.append(("code", text))
    return result
