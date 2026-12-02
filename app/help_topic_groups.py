"""Published topic groups shared by the online help and printable reference."""

# A topic can bring together records from more than one fixture.
SECTIONS = (
    ("basics", "What JT does and where to use it", "JTでできることと活用例", "Q02 Q04 Q21-Q22 Q24"),
    ("workspace", "Start or resume work", "業務を始める・保存した作業を再開する", "G01-G02 G08 Q03 K097-K114"),
    ("materials", "Upload files and check cited evidence", "資料を登録して根拠を確かめる", "Q05 Q08 Q23 G07 E32-E34 K123-K142 K179"),
    ("rules", "Write and test decision rules", "判断条件を作って試す", "Q01 Q07 Q12 Q29 E06-E14 E38-E39"),
    ("approvals", "Approve and apply rules", "判断条件を承認して適用する", "Q14-Q15 Q27 E01-E05 E26 E37 K143-K152"),
    ("handover", "Hand over decisions and compare case histories", "判断を引き継ぐ・過去の案件を比較する", "Q19 Q25-Q26 E15-E18 E40-E42 E44 K153-K159"),
    ("expense-rules", "Check receipts against expense claims", "領収書と申請内容を照合する", "Q06 Q09 Q30 E19-E23 E25"),
    ("expense-four", "Compare decisions on four expense claims", "経費申請4件の判断を比較する", "Q10 Q31 K001-K036"),
    ("expense-holdout", "Try the expense rules on two more claims", "追加の経費申請2件で条件を試す", "Q11 K037-K056"),
    ("keys", "Check a key return", "鍵の返却手順と記録を確認する", "K057-K076"),
    ("invoices", "Route invoices and check contractor fees", "請求書を回付する・業務委託料を照合する", "Q28 E24 K077-K096 K115-K122"),
    ("evidence", "Check test results, time and cost", "検証結果・所要時間・費用を確かめる", "Q17-Q18 Q20 E35-E36 K160-K163 K177-K178 K180-K188"),
    ("deployment", "Set up JT and manage data and budgets", "JTの稼働環境・データ・予算を管理する", "Q13 Q16 Q32 G03-G06 G09 E27-E31 E43"),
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
