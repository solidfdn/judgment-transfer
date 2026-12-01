"""Look up file-admission examples replayed with Service.add_source in a local workspace."""
import json
import re
from pathlib import Path

DATA = json.loads((Path(__file__).with_name("fixtures") / "help_file_checks.json").read_text(encoding="utf-8"))
REVISION = DATA["revision"]
BASE = f"https://github.com/solidfdn/judgment-transfer/blob/{REVISION}/app/"
FAMILY = "file-upload"

# IDs keep their meaning when additional profiles are appended.
PROFILES = {
    "valid-txt": ("UTF-8 instructions", "UTF-8の手順書"),
    "blank-txt": ("TXT containing only spaces", "空白だけのTXT"),
    "bad-encoding": ("UTF-16 text saved as TXT", "UTF-16で保存したTXT"),
    "empty-txt": ("A zero-byte TXT", "0バイトのTXT"),
    "oversized-txt": ("TXT one byte over 1 MiB", "1 MiBを1バイト超えるTXT"),
    "valid-pdf": ("A PDF with selectable text", "文字を選択できるPDF"),
    "scanned-pdf": ("A PDF without extractable text", "抽出できる文字がないPDF"),
    "locked-pdf": ("A password-protected PDF", "パスワードで保護されたPDF"),
    "eleven-pages": ("An 11-page PDF", "11ページのPDF"),
    "valid-png": ("A readable PNG", "正常に開けるPNG"),
    "corrupt-png": ("JPEG content saved with a PNG suffix", "中身がJPEGの.pngファイル"),
    "corrupt-jpeg": ("A truncated JPEG", "末尾が欠けたJPEG"),
    "valid-video": ("A 15-second MP4 walkthrough", "15秒のMP4操作動画"),
    "wrong-mime": ("A TXT declared as PDF by the uploader", "送信時の形式がPDFになっているTXT"),
    "unsupported-xlsx": ("An Excel workbook (.xlsx)", "Excelブック（.xlsx）"),
}

STATES = {
    "empty": ("a new workspace", "新規の作業スペース"),
    "four-files": ("a workspace holding four small files", "小さな資料が4件ある作業スペース"),
    "five-files": ("a workspace holding five small files", "小さな資料が5件ある作業スペース"),
    "approved": ("a workspace with an active workflow version", "適用中の判断条件がある作業スペース"),
    "frozen": ("a frozen evaluation workspace", "評価用に固定した作業スペース"),
}

# Issue codes come from the first guard that actually handled each recorded attempt.
REASONS = {
    "accepted": ("The file passed the format, content and workspace capacity checks.", "ファイルの形式・内容と作業スペースの上限を確認し、登録できました。", "service.py#L71-L101"),
    "stale": ("The new source was registered. Adding it marked the existing workflow STALE so that the changed evidence can be reviewed.", "新しい資料を登録できました。判断条件を確認し直せるよう、作業スペースの状態はSTALEに変わりました。", "service.py#L84-L102"),
    "FROZEN": ("The workspace is frozen. Create a new workspace to review different material.", "評価用に固定されているため、資料を追加できません。別の資料で試すには新しい作業スペースを開きます。", "service.py#L71-L75"),
    "INPUT_TOO_LARGE": ("The new upload would be the sixth source. A workspace accepts up to five source files.", "追加すると資料が6件になります。登録できる資料は1作業スペースにつき5件までです。", "service.py#L78-L85"),
    "format": ("Export the relevant content as TXT, text PDF, PNG, JPEG or MP4.", "必要な箇所をTXT、文字を選択できるPDF、PNG、JPEG、MP4のいずれかに書き出して登録します。", "adapters/evidence.py#L12-L24"),
    "empty": ("The file contains zero bytes. Save a copy containing the material.", "ファイルは0バイトです。内容を保存したファイルを選んでください。", "adapters/evidence.py#L21-L29"),
    "size": ("The TXT exceeds the per-file limit of 1 MiB. Shorten or split the material within the workspace limits.", "TXTは1件につき1 MiBまでです。必要箇所を抜き出すか、資料全体の上限内で分割してください。", "adapters/evidence.py#L12-L27"),
    "format_mismatch": ("The declared media type conflicts with the file extension. Export a copy in its actual format and select it again.", "送信されたメディア形式と拡張子が一致しません。実際の形式で書き出し直してください。", "adapters/evidence.py#L21-L29"),
    "text_encoding": ("Save the document as UTF-8 text and upload the new copy.", "テキストをUTF-8で保存し直してください。", "adapters/evidence.py#L30-L38"),
    "blank_text": ("The text contains only whitespace. Add the instructions before uploading.", "テキストには空白しかありません。手順を記載してから登録します。", "adapters/evidence.py#L31-L38"),
    "pdf_text": ("Choose a PDF with selectable text, or supply the relevant page as a PNG or JPEG.", "文字を選択できるPDFか、該当ページを保存したPNGまたはJPEGを選びます。", "adapters/evidence.py#L39-L46"),
    "pdf_locked": ("Use a PDF that opens without a password.", "パスワードなしで開けるPDFを選びます。", "adapters/evidence.py#L39-L46"),
    "pdf_pages": ("Choose the relevant pages, up to ten per PDF.", "必要なページを選び、1ファイル10ページ以内のPDFにします。", "adapters/evidence.py#L39-L46"),
    "unreadable": ("Open the original image, export it again in the correct format and select that copy.", "元の画像を開き、正しい画像形式で書き出し直してください。", "adapters/evidence.py#L47-L66"),
}


def file_catalog(lang):
    ix = int(lang == "ja")
    fields = []
    for field, labels, items in [
            ("file_profile", ("File to add", "追加する資料"), PROFILES),
            ("workspace_state", ("Workspace before the upload", "登録前の作業スペース"), STATES)]:
        fields.append({"id": field, "label": labels[ix],
                       "options": [{"value": key, "label": label[ix]} for key, label in items.items()]})
    return {"id": FAMILY, "label": ("Adding a source file", "資料を登録できるか")[ix],
            "count": len(PROFILES) * len(STATES), "fields": fields}


def file_scenario(choices, lang):
    if set(choices) != {"file_profile", "workspace_state"}:
        raise ValueError("Choose a file and workspace state.")
    profile, state = choices["file_profile"], choices["workspace_state"]
    if profile not in PROFILES or state not in STATES:
        raise ValueError("Unknown file or workspace state.")
    ix = int(lang == "ja")
    number = list(PROFILES).index(profile) * len(STATES) + list(STATES).index(state) + 1
    issue = DATA["results"][profile][state]
    accepted = issue in ("accepted", "stale")
    outcome = "ACCEPT" if accepted else "REJECT"
    summary = (("The file is registered.", "資料を登録できます。") if accepted
               else ("The upload is declined.", "この条件では資料を登録できません。"))
    details = REASONS[issue]
    label, workspace = PROFILES[profile][ix], STATES[state][ix]
    question = (f"Can I add this file to {workspace}? File: {label}." if not ix
                else f"{workspace}に「{label}」を追加できますか。")
    return {"id": f"FIL-{number:03}", "family": FAMILY, "question": question, "answer": summary[ix],
            "reason": details[ix], "choices": choices, "revision": REVISION, "mode": "fixture_simulation",
            "decision": {"action_id": issue, "rule_ids": [], "outcome": outcome},
            "before": None, "changed": None,
            "sources": [{"label": ("File registration check", "資料登録の判定箇所")[ix], "url": BASE + details[2]}]}


def file_by_id(identifier, lang):
    if not re.fullmatch(r"FIL-\d{3}", identifier):
        raise ValueError("Invalid file example ID.")
    index = int(identifier[4:]) - 1
    if not 0 <= index < len(PROFILES) * len(STATES):
        raise ValueError("Unknown file example.")
    profile, state = divmod(index, len(STATES))
    return file_scenario({"file_profile": list(PROFILES)[profile], "workspace_state": list(STATES)[state]}, lang)
