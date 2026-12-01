"""Published topic groups shared by the online help and printable reference."""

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
