"""Build or check the offline help catalog using the committed GitHub evidence.

Run `python tools/build_help_catalog.py [--check]` in a clone that contains
SOURCE_REVISION. All reads, including validation of citation anchors, use the
pinned Git tree. Uncommitted or newer documents cannot change these answers.
"""

import argparse
from functools import lru_cache
import json
from pathlib import Path
import re
import subprocess

ROOT = Path(__file__).resolve().parents[1]
OUTPUT = ROOT / "app/fixtures/help_catalog.json"
SOURCE_REVISION = "235425cad2a3669573c23bae12e4ce6b784effdc"
BLOB_BASE = f"https://github.com/solidfdn/judgment-transfer/blob/{SOURCE_REVISION}/"
LANGUAGES = ("en", "ja")
QA_IDS = [f"Q{number:02d}" for number in range(1, 33)]


@lru_cache(maxsize=None)
def source_text(path):
    return subprocess.check_output(
        ["git", "show", f"{SOURCE_REVISION}:{path}"], cwd=ROOT
    ).decode("utf-8")


def source_url(reference):
    path, anchor = reference.split("#", 1)
    lines = source_text(path).splitlines()
    line_range = re.fullmatch(r"L(\d+)(?:-L(\d+))?", anchor)
    if line_range:
        start = int(line_range[1])
        end = int(line_range[2] or start)
        if not 1 <= start <= end <= len(lines):
            raise ValueError(f"Citation is outside the source: {reference}")
    elif f'<a id="{anchor}"></a>' not in lines:
        raise ValueError(f"Missing citation anchor: {reference}")
    return BLOB_BASE + reference


# These extra references identify source evidence behind individual answers.
# The question's own specific section is always the primary citation.
QA_EVIDENCE = [
    (("Q01", "Q07", "Q20"), "docs/qa/rowan-review.json#L1-L75",
     "Rowan’s two review records", "ローワンさんの2件の読解記録"),
    (("Q03", "Q31"), "docs/distribution.md#L22-L31", "Where to inspect each demonstration", "各実演の確認方法"),
    (("Q05", "Q08"), "docs/architecture.md#L9-L19", "Evidence by file type", "ファイル形式別の根拠"),
    (("Q06",), "evaluation/finale-recheck.md#L5-L9", "Sam’s receipt and the $1 test", "サムさんの領収書と1ドル差の検証"),
    (("Q02", "Q04", "Q12", "Q14", "Q15", "Q29"), "docs/architecture.md#L21-L27",
     "How an approved version is applied", "承認された版を案件に適用する仕組み"),
    (("Q09", "Q10", "Q11", "Q17"), "evaluation/finale-recheck.md#L11-L26",
     "Case-by-case results and test conditions", "案件別の結果と検証条件"),
    (("Q13", "Q16"), "docs/architecture.md#L29-L39", "Cloud components and service configuration", "クラウド構成と設定"),
    (("Q18",), "evaluation/EVALUATION_REPORT.md#L5-L21", "Original three-way evaluation", "3方式の評価結果"),
    (("Q21",), "docs/screenshots/README.md#L32-L38", "Contractor invoice demonstration", "業務委託の請求照合の実演"),
    (("Q25", "Q27", "Q28"), "tests/test_contrast_question.py#L61-L84",
     "Two invoices before and after approval", "請求書2件で承認の前後を確認するテスト"),
    (("Q26",), "tests/test_contrast_question.py#L85-L92",
     "Test with identical recorded facts", "記録された事実が同じ場合のテスト"),
]


# The historical source also addresses an event audience. Use product wording in
# help, keeping the original questions searchable and their citations unchanged.
PRODUCT_WORDING = {
    "Q01": {
        "en": (None, "In a live test, Gemini spotted a case the written rule did not cover. The policy covered receipts billed to the company. Rowan Ellis’s $286 hotel receipt was billed to Rowan. Gemini cited policy line 3 and receipt page 2 and asked how the travel desk should handle an employee’s receipt. After the missing condition was added, Gemini cited the new line and asked no questions."),
        "ja": ("Geminiは手順書に書かれていない判断条件をどう見つけますか。", None),
    },
    "Q03": {
        "en": ("When does Gemini read the files, and when am I viewing saved results?",
               "Upload the policy and claim PDF, then select “Organize the work” to start a new Gemini review. The questions and citations come from that request. In the four-claim comparison you can inspect the saved decisions and their original evidence. The contractor-invoice video shows a separate workflow recorded locally."),
        "ja": ("Geminiがその場で資料を読む操作と、保存済みの結果を確認する操作はどれですか。",
               "作業画面で規程と申請・領収書のPDFを登録し、「業務を整理する」を選ぶと、Geminiが新たに資料を読み、質問とその根拠を示します。「経費4件の判断を比較する」では、保存済みの判定とその元になった資料を確認できます。業務委託の請求照合の動画は、別のローカル環境での操作を収録したものです。"),
    },
    "Q07": {
        "en": ("Was Gemini prompted to look at the name on the receipt?",
               "The request was simply to check the claim before it went to the expense manager. Two fresh workspaces used the same claim and request. Gemini’s question on the original policy was “How should the Travel Desk handle a receipt made out to the individual employee rather than 'Alder Quay Operations'?” The second policy added one sentence covering employee receipts."),
    },
    "Q10": {
        "en": ("What changed when the clarified rule was applied to the same claims?", None),
    },
    "Q15": {
        "en": ("How does JT prevent conflicting records when a request is retried?", None),
    },
    "Q16": {
        "en": (None, "The original files are private. Access to a workspace is tied to the browser session that created it. An approval link covers a specific proposal. The Google Cloud edition uses Vertex AI’s global model location. Before using customer records, agree on identity and access controls, retention periods and permitted processing locations with the customer."),
    },
    "Q18": {
        "en": (None, "In the v1.0.15 benchmark, each method was tested three times on 24 cases. The model correctly completed 33.3% of cases autonomously using the source material alone. Adding the expert’s text raised that rate to 66.7%. Applying JT’s structured rules reached the same 66.7%. All attempts counted. The rules also make it possible to trace and replay a decision using the approved version."),
    },
    "Q21": {
        "en": ("How can JT be used outside employee expenses?",
               "In one example, a team checked a contractor’s invoice against the fee in the contract. The owner approved calendar-day proration for a mid-month start. The matching invoice moved to draft journal review. A second invoice requested ¥34,000 against a calculated ¥33,333. That ¥667 difference kept it on hold for review."),
    },
    "Q24": {
        "en": ("What workflow is a good pilot, and how can a team measure the benefit?",
               "Start with a workflow where colleagues keep asking one experienced person about the same exception. Set aside cases while preparing the rule, then compare the next reviewer’s decisions on those cases with the agreed outcomes. Track unnecessary escalations, cases passed in error, the reviewer’s time and the time the experienced colleague spends explaining the rule."),
    },
    "Q27": {
        "en": (None, "Saving a draft leaves the approved rule in force. A local v1.0.99 test used the normal API to replay two invoices with repeated numbers. Both stayed on hold before and after the explanation was saved as a draft. The same two cases were replayed again after the draft was approved for testing."),
    },
    "Q31": {
        "en": ("How can I check Sam’s result and try a fresh reading?", None),
        "ja": ("サムさんの判定と根拠を確認し、自分でも資料の読解を試すには？", None),
    },
    "Q32": {
        "en": (None, "The Lenovo ThinkEdge SE100 edition can read new material locally with OpenVINO on its CPU after setup. The source documents, approved rules and decision records stay on the device. The Google Cloud edition reads documents with Gemini on Vertex AI."),
        "ja": (None, "Lenovo ThinkEdge SE100版では、導入後、OpenVINOを使って端末のCPU上で新しい資料を読み取れます。原本・承認済みの条件・判断記録は端末内に保存されます。Google Cloud版では、Vertex AI上のGeminiが資料を読み取ります。"),
    },
}


def qa_answers(language):
    path = f"docs/qa/jury-qa-{language}.md"
    document = source_text(path)
    sections = re.split(r'^<a id="(q\d{2})"></a>\s*$', document, flags=re.MULTILINE)
    result = {}
    for anchor, section in zip(sections[1::2], sections[2::2]):
        identifier = anchor.upper()
        heading, _, body = section.strip().partition("\n")
        prefix = f"### {identifier}. "
        if not heading.startswith(prefix) or not body.strip().startswith("**"):
            raise ValueError(f"Invalid Q&A section: {path}#{anchor}")
        # A section ends with its own answer, optional table or worked example.
        # Link lists and group notes below the answer belong to the whole group.
        answer_lines = []
        table_headers = []
        for line in body.splitlines():
            if line.startswith(("[", "##", "<a ")):
                break
            if not line.strip():
                continue
            if line.startswith("|"):
                cells = [cell.strip() for cell in line.strip("|").split("|")]
                if not table_headers:
                    table_headers = cells
                elif not all(re.fullmatch(r"[-: ]+", cell) for cell in cells):
                    if len(cells) != len(table_headers):
                        raise ValueError(f"Malformed Q&A table: {path}#{anchor}")
                    separator = "、" if language == "ja" else ", "
                    colon = "：" if language == "ja" else ": "
                    detail = separator.join(
                        f"{label}{colon}{value}" for label, value in zip(table_headers[1:], cells[1:])
                    )
                    answer_lines.append(f"{cells[0]}{colon}{detail}")
            else:
                answer_lines.append(line.replace("**", ""))
        # A visitor can ask the published question with reversed polarity.
        # Standalone wording keeps the cited facts true in either phrasing.
        first = answer_lines[0]
        if language == "en":
            first = re.sub(r"^(?:Yes|No)\. ", "", first)
            if identifier == "Q08":
                first = "The meaning can still be misread. " + first
        else:
            first = re.sub(r"^(?:はい|いいえ|あります)。", "", first)
            if identifier == "Q08":
                first = "正しい箇所を引用していても、意味を取り違えることがあります。" + first
        answer_lines[0] = first
        primary = source_url(f"{path}#{anchor}")
        primary_label = f"Question and answer · {identifier}" if language == "en" else f"質問と回答 · {identifier}"
        sources = [{"label": primary_label, "url": primary}]
        for identifiers, reference, en_label, ja_label in QA_EVIDENCE:
            if identifier in identifiers:
                label = en_label if language == "en" else ja_label
                sources.append({"label": label, "url": source_url(reference)})
        if identifier in result:
            raise ValueError(f"Repeated question: {path}#{anchor}")
        original_question = heading.removeprefix(prefix)
        question, answer = PRODUCT_WORDING.get(identifier, {}).get(language, (None, None))
        result[identifier] = {
            "question": question or original_question,
            "answer": "\n".join([answer or answer_lines[0], *answer_lines[1:]]),
            "source_url": primary,
            "sources": sources,
            "aliases": [original_question] if question else [],
        }
    if list(result) != QA_IDS:
        raise ValueError(f"Expected Q01 through Q32 in order in {path}")
    return result


# For each guide entry, answer and aliases are local to its language. Line
# citations point to the precise instructions from which the answer is drawn.
GUIDE_ENTRIES = [
    ("G01", {
        "en": ("How do I start a workflow with my own files?",
               "Describe the decision in the workspace, select “Upload file” to add the procedure, and select “Organize the work.” Open the cited passages and check the questions before selecting “Prepare a practice test.” Review the proposed conditions and send the approval link to the designated approver before trying a case.",
               ["get started", "start my first workflow", "upload a procedure", "use my own documents"],
               "START_HERE.md#L11-L17", "Start a workflow"),
        "ja": ("自分の資料で新しい業務を試すには、どこから始めますか。",
               "作業画面に判断したいことを書き、「ファイルを追加する」で手順書を登録し、「業務を整理する」を選びます。根拠と質問を確認して「案件を試す準備をする」に進みます。条件案を確認し、指定した業務責任者へ承認リンクを送ってから案件を試します。",
               ["初めて使う", "自分の資料で始めたい", "手順書をアップロード", "使い方を教えて"],
               "START_HERE_ja.md#L11-L17", "自分の資料で試す"),
    }),
    ("G02", {
        "en": ("How do I resume a saved review or find its final record?",
               "While the review is processing, reopen the link on its receipt. In the same browser, “Continue saved work” opens available work and “Saved tests” opens earlier runs. Open “Decision history” for finalized records and their evidence.",
               ["closed my tab", "resume a review", "where is my decision history", "reopen a previous test"],
               "START_HERE.md#L19-L21", "Return to a review"),
        "ja": ("作業画面を閉じた後、処理中の依頼や確定済みの記録を開くには？",
               "資料整理の処理中は受付時のリンクを開きます。同じブラウザで「保存した作業を再開する」を選ぶと続きを開けます。過去の個々の検証は「保存した検証」、確定した記録と根拠は「判断の履歴」で確認できます。",
               ["タブを閉じた", "作業再開", "保存したレビュー", "判断の履歴はどこ"],
               "START_HERE_ja.md#L19-L21", "作業を再開する"),
    }),
    ("G03", {
        "en": ("How do I run the local simulation?",
               "From the repository root, create a Python 3.12 virtual environment, install requirements.lock into it, then run bash jt local. Open http://127.0.0.1:8080/?lang=en and choose a supplied example. The “Simulation” label identifies this mode. Install FFmpeg with ffprobe on the command path to validate MP4 files.",
               ["offline simulation", "run on my laptop", "local setup", "localhost"],
               "START_HERE.md#L23-L33", "Local setup commands"),
        "ja": ("ローカルでシミュレーションを起動するには？",
               "リポジトリのルートでPython 3.12の仮想環境を作り、requirements.lockの依存関係を入れ、bash jt local を実行します。http://127.0.0.1:8080/?lang=ja を開き、「すべての事例を見る」から事例を選びます。画面の表示は「シミュレーション」です。MP4の検証にはFFmpegのffprobeを使います。",
               ["オフラインで試す", "PC上で動かす", "ローカル起動", "localhost"],
               "START_HERE_ja.md#L23-L33", "ローカルの起動コマンド"),
    }),
    ("G04", {
        "en": ("What does a live Google Cloud deployment need?",
               "Deploy the container on Cloud Run in LIVE mode with a service identity that can call Vertex AI. Configure Firestore Native, a private Cloud Storage bucket, the review queue and worker, session and admin secrets, and a code digest. The architecture guide lists the exact runtime variables, model location and budget settings.",
               ["deploy JT on Google Cloud", "live environment requirements", "Cloud Run deployment"],
               "docs/architecture.md#L29-L39", "Live service configuration"),
        "ja": ("Google CloudにLIVE版を配備するには、何を用意しますか。",
               "Cloud RunでコンテナをLIVEモードで起動し、サービスアカウントにVertex AIへのアクセスを設定します。Firestore Native、非公開のCloud Storage、資料整理キューとワーカー、セッション・管理者用のシークレット、コードのハッシュ値を設定します。構成資料には環境変数、モデルの処理場所、予算の設定項目があります。",
               ["クラウドにデプロイ", "本番環境の構成", "Cloud Runへの配備"],
               "docs/architecture.md#L29-L39", "LIVE環境の設定項目"),
    }),
    ("G05", {
        "en": ("How is the Cloud Tasks review queue connected to its worker?",
               "Cloud Tasks queues each new material review and dispatches it to a worker on Cloud Run. Configure JT_REVIEW_QUEUE, JT_REVIEW_QUEUE_LOCATION and JT_REVIEW_WORKER_URL. The worker URL uses HTTPS on Cloud Run and ends in /internal/review-jobs/dispatch. The service identity enqueues material reviews and the queue calls the worker with a signed request bound to the job and code version.",
               ["Cloud Tasks worker URL", "queue location", "dispatch endpoint", "review worker configuration"],
               "docs/architecture.md#L33-L38", "Queue and worker settings"),
        "ja": ("Cloud Tasksの資料整理キューをワーカーに接続する設定は？",
               "Cloud Tasksが資料の読解依頼をキューに登録し、Cloud Runのワーカーに渡します。JT_REVIEW_QUEUE、JT_REVIEW_QUEUE_LOCATION、JT_REVIEW_WORKER_URLを設定します。ワーカーURLはCloud RunのHTTPSアドレスで、末尾は /internal/review-jobs/dispatch です。サービスアカウントが資料整理をキューに登録し、キューがジョブとコードの版に結び付いた署名付きリクエストでワーカーを呼び出します。",
               ["キューのリージョン", "ワーカーURL", "非同期実行の設定", "資料整理キュー"],
               "docs/architecture.md#L33-L38", "キューとワーカーの設定"),
    }),
    ("G06", {
        "en": ("How do I verify my checkout against the public deployment?",
               "Run bash jt verify from the repository root. It checks files against the distribution manifest and prints the application SHA-256. Compare it with code_hash from the public health response. That response reports the hash supplied at deployment. Local verification runs offline.",
               ["verify release", "source checksum", "manifest verification", "verify GitHub against Cloud Run", "code hash"],
               "docs/distribution.md#L10-L20", "Verify the checkout and compare the digest"),
        "ja": ("手元のGitHub版と公開サービスのコードのハッシュ値を照合するには？",
               "リポジトリのルートで bash jt verify を実行します。配布マニフェストとファイルを照合し、アプリのSHA-256を表示します。公開サービスのヘルス情報にある code_hash と比較できます。ヘルス情報が示す値は配備時に設定されたもので、手元の照合はオフラインで実行できます。",
               ["リリース検証", "チェックサム", "マニフェスト照合", "公開版とソースは同じ", "ハッシュを確認"],
               "docs/distribution.md#L10-L20", "配布版のハッシュを照合する手順"),
    }),
    ("G07", {
        "en": ("Where can I check a citation for text, a PDF, an image or a video?",
               "Open the cited line or passage for text, the original page and passage for a selectable-text PDF, the source image for a PNG or JPEG, or the referenced time range for an MP4. The reviewer checks how that evidence supports the question.",
               ["check a video timestamp", "inspect PDF citation", "locate source evidence", "image citation"],
               "docs/architecture.md#L7-L19", "Evidence a reviewer can inspect"),
        "ja": ("文章・PDF・画像・動画で、引用された根拠のどこを確認できますか。",
               "文章は引用行や抜粋、文字を選択できるPDFは元のページと該当箇所、PNG・JPEGは元画像、MP4は指定された時間帯を開けます。担当者は元の内容を見て、質問の根拠になるかを確かめます。",
               ["動画のタイムスタンプ", "PDFの引用ページ", "元画像の根拠", "引用元を確認する"],
               "docs/architecture.md#L7-L19", "形式別に確認できる根拠"),
    }),
    ("G08", {
        "en": ("Which starter kits can I try with supplied documents?",
               "Choose a starter kit for invoice routing or meeting-room key return. Each includes the procedure, sample cases and the task owner’s explanation. Follow the starter-kit link in the guide to open the examples.",
               ["sample workflows", "meeting-room key return", "invoice routing starter kit", "try with sample files"],
               "START_HERE.md#L5-L9", "Choose a starter kit"),
        "ja": ("手元に資料がなくても試せるスターターキットはありますか。",
               "「請求書の承認回付」と「会議室の鍵返却」があります。それぞれ手順書、案件、担当者の説明がそろっています。操作ガイドの「スターターキット」から選べます。",
               ["会議室の鍵返却", "サンプル資料で試す", "用意された事例", "請求書のスターターキット"],
               "START_HERE_ja.md#L5-L9", "スターターキットの案内"),
    }),
    ("G09", {
        "en": ("How do I run the local unit tests?",
               "After setting up the Python 3.12 virtual environment with requirements.lock, run PYTHONPATH=app .venv/bin/python -m unittest discover -s tests from the repository root on a POSIX shell.",
               ["unit test command", "test suite", "unittest discover", "run automated tests"],
               "START_HERE.md#L23-L39", "Set up Python and run the unit tests"),
        "ja": ("ローカルで単体テストを実行するコマンドは？",
               "Python 3.12の仮想環境にrequirements.lockの依存関係を入れてから、リポジトリのルートでPOSIXシェルを使い、PYTHONPATH=app .venv/bin/python -m unittest discover -s tests を実行します。",
               ["単体テストの実行", "テストスイート", "自動テストのコマンド", "unittest discover"],
               "START_HERE_ja.md#L23-L39", "Python環境と単体テストの手順"),
    }),
]


def build_catalog():
    answers = {language: qa_answers(language) for language in LANGUAGES}
    entries = [{"id": identifier, **{lang: answers[lang][identifier] for lang in LANGUAGES}}
               for identifier in QA_IDS]
    for identifier, translations in GUIDE_ENTRIES:
        entry = {"id": identifier}
        for language in LANGUAGES:
            question, answer, aliases, reference, label = translations[language]
            url = source_url(reference)
            sources = [{"label": label, "url": url}]
            if identifier == "G05":
                label = "Signed review request" if language == "en" else "署名付きの資料整理依頼"
                sources.append({"label": label, "url": source_url("docs/architecture.md#L7-L9")})
            entry[language] = {"question": question, "answer": answer, "source_url": url,
                               "sources": sources, "aliases": aliases}
        entries.append(entry)
    return {"revision": SOURCE_REVISION, "entries": entries}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--check", action="store_true", help="fail if the catalog differs from the pinned sources")
    options = parser.parse_args()
    data = (json.dumps(build_catalog(), ensure_ascii=False, indent=2) + "\n").encode("utf-8")
    if options.check:
        if not OUTPUT.exists() or OUTPUT.read_bytes() != data:
            parser.exit(1, "Help catalog differs from its pinned sources. Rebuild it.\n")
    else:
        OUTPUT.write_bytes(data)


if __name__ == "__main__":
    main()
