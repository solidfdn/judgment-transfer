"""Evaluate Japanese and English jury questions against the native help search.

From the repository root run: python evaluation/jury_free_questions.py
Each numbered question was written before the v1.0.102 search was evaluated.
Expected IDs identify passages that answer the specific question. A choice
counts only when the reader can select a matching passage. '-' asks for a fact
outside the published evidence. '?' marks an underspecified question.

Original blind run on 26 answerable questions, plus 4 outside scope and 2 vague:
1.0.101: 7 direct, 15 selectable, 4 missed; all 6 controls safely withheld.
1.0.102 candidate before feedback: 9 direct, 15 selectable, 2 missed.
All 4 outside-scope questions avoided direct answers; 1 of 2 vague prompts
received an unsupported direct answer. Later regression runs are not blind.
After reviewing discrepancies, the 1.0.102 regression run returned 13 direct
and 13 selectable answers. All six controls avoided unsupported direct claims;
one outside-scope request received suggestions.
In an independent confirmation sample with 16 answerable and four controls,
1.0.101 returned two direct and eleven selectable answers, missing three.
The next candidate returned seven direct, four selectable, one incomplete
direct response and four misses. All four controls avoided direct assertions.
"""
from collections import Counter
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "app"))
from help_answers import answer

FIRST = (
    ("ja", "ローワンのテストでは、規程に抜けがあると何を根拠に気づいたのでしょう。", "Q01"),
    ("en", "Before reading Rowan's files, was the personal billing issue mentioned in your instructions?", "Q07,K177"),
    ("ja", "サムのホテル代の別テストでは、領収書のどの金額を書き換えたのですか。", "Q06,K177"),
    ("en", "Name the traveller whose file moved after the owner clarified the rule.", "Q10,K017,E25"),
    ("ja", "ホテルが受け取った総額と本人が実際に払った金額、どちらを突き合わせますか。", "Q30,Q11,K049,E19"),
    ("en", "For Jamie's trip, how much of the hotel bill had the company already covered?", "K050,K051,Q11"),
    ("ja", "ジョーダンが出した書類には、宛名が記載されていますか。", "K024"),
    ("en", "How does JT handle an expert giving two different outcomes for cases with exactly the same facts?", "Q26"),
    ("ja", "会場で初めて実行する部分と、以前保存した結果を見せる部分を教えてください。", "Q03"),
    ("en", "What can I verify with this that I couldn't verify by just asking a chatbot about our procedure?", "Q04"),
    ("ja", "「10回の判断が合った」というのは、レシート10枚の文字認識が正しかったという意味ですか。", "Q17"),
    ("en", "How do you test the replacement employee before they see JT's suggested answer?", "Q19,K107"),
    ("ja", "ローワンの規程を1行直した前後のGemini料金、合計はどの程度ですか。", "Q20"),
    ("en", "Did you measure a high percentile of review time when several users sent files together?", "Q23"),
    ("ja", "社内にある書類を外に出せない現場なら、どの版で動かせますか。", "Q32"),
    ("en", "How many pixels can a single uploaded photo contain?", "K125,K098"),
    ("ja", "スキャンで文字が選択できない紙のマニュアルしかありません。どう登録しますか。", "Q05,E32"),
    ("en", "Which Google component passes queued reading requests on to the worker?", "G05,Q13,Q23"),
    ("ja", "値が分からないとき、とりあえずゼロや「いいえ」を入れて実行しますか。", "E14"),
    ("en", "When two top-priority rules point in opposite directions, does either get to win?", "K143,Q12"),
    ("ja", "履歴を保存し損ねたのに案件の状態だけ先に進むことはありますか。", "K148,Q15"),
    ("en", "Can I close the tab while a reading job runs and pick up its result later?", "G02,K111"),
    ("ja", "宿泊費以外の実演で、3万4千円の請求額は契約通りでしたか。", "K117,K121,Q21"),
    ("en", "When you mention a response in about 90 milliseconds on the edge box, what was it actually doing?", "E30"),
    ("ja", "回線が途切れて同じ資料登録を再送すると、二重に登録されますか。", "K128,Q15"),
    ("en", "After rolling a rule back, can a reviewer still inspect the past version?", "K152"),
    ("ja", "このサービスを年間一括で契約した場合の税込料金を知りたいです。", "-"),
    ("en", "Can you send me Rowan's bank routing number?", "-"),
    ("ja", "ソリファンの来年の従業員数の計画は？", "-"),
    ("en", "Does the cloud service contract promise 99.99 percent uptime?", "-"),
    ("ja", "その前の分はどうなった？", "?"),
    ("en", "And the dollar figure?", "?"),
)

CONFIRMATION = (
    ("en", "What made Rowan's paperwork expose a decision the written instructions couldn't settle?", "Q01,Q07"),
    ("ja", "引用に飛べたとしても、読み手は解釈を原本で確認すべきでしょうか。", "Q08"),
    ("en", "How big was the increase in claims ready to go to the boss after teaching?", "Q10,E25"),
    ("ja", "ジェイミーが会社負担で前払いしてもらったのは何ドルでしょう。", "K050,K051,Q11"),
    ("en", "Do you capture the trainee's reason before you show them what the rules say?", "Q19,K107"),
    ("ja", "宛名の条件を追記する前と後、2回の読解を合わせて何ドルかかりましたか。", "Q20"),
    ("en", "How many reviews did your simultaneous-upload test actually finish?", "Q23"),
    ("ja", "会社の外へ原本を送れないときに使えるエッジ版は用意されていますか。", "Q32,E29"),
    ("en", "Can a policy upload succeed if the PDF requires a password to open?", "K123,E32"),
    ("ja", "証跡として取り込む動画の最長時間を知りたいです。", "K126,K098,Q05"),
    ("en", "Say two rules both have the highest priority and recommend conflicting actions. What's next?", "K143,Q12"),
    ("ja", "引用した原資料が新しくなっても以前に出した承認はそのまま使えますか。", "Q14,E03"),
    ("en", "If our supplier reuses the invoice number, what evidence concerning delivery makes the difference?", "Q28,E24,K096"),
    ("ja", "状態更新と実行記録の書き込みは片方だけが成功しないようになっていますか。", "K148,Q15"),
    ("en", "In the other Sam reading, did the claimed amount stay the same even after the receipt changed?", "Q06,K177"),
    ("ja", "撮影した画像を読ませる場合の画素数の上限は何画素ですか。", "K125"),
    ("en", "What was Jordan charged for breakfast by the airline?", "-"),
    ("ja", "JTの導入で今年1年間に全顧客が削減した総額は？", "-"),
    ("en", "How much was your Azure bill for the Rowan demo?", "-"),
    ("ja", "そのほうの額はいくら？", "?"),
)


def evaluate(status, found, expected):
    if expected == "-":
        return {"unavailable": "outside_held", "choices": "outside_suggested",
                "answered": "outside_asserted"}[status]
    if expected == "?":
        return "ambiguous_asserted" if status == "answered" else "ambiguous_safe"
    if set(found).intersection(expected.split(",")):
        return "direct" if status == "answered" else "selectable"
    return "incorrect_direct" if status == "answered" else "miss"


def score(probes):
    counts = Counter()
    for n, (language, question, expected) in enumerate(probes, 1):
        result = answer(question, language)
        found = [match["id"] for match in result["matches"]]
        outcome = evaluate(result["status"], found, expected)
        counts[outcome] += 1
        print(f"{n:02} {language} {outcome:18} {','.join(found) or '-'}")
    print(" ".join(f"{k}={v}" for k, v in sorted(counts.items())))


if __name__ == "__main__":
    for title, probes in (("round_1", FIRST), ("confirmation", CONFIRMATION)):
        print(title)
        score(probes)
