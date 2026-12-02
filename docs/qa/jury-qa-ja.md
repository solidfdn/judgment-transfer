# Judgment Transfer｜使い方と判断の根拠

[English](jury-qa-en.md) · [日本語](jury-qa-ja.md)

資料の読み取り、条件の承認、案件の前後比較、判断の根拠を32の質問から調べられます。各回答のリンクを開くと、JTで元の資料や記録を確認できます。

[全260問をテーマから探す](https://judgment-transfer-unql76xapq-an.a.run.app/help/questions?lang=ja)

- [業務の引き継ぎ](#q01)
- [原資料をどう読み取るか](#q05)
- [4件のうち、判断が変わったのは1件](#q09)
- [Google Cloud上の承認と実行](#q13)
- [検証で確かめたこと](#q17)
- [別の業務に適用するには](#q21)
- [似た2件で対応が分かれるとき](#q25)
- [どこまでの判断を任せられるか](#q29)

## 業務の引き継ぎ

<a id="q01"></a>

### Q01. Geminiは手順書に書かれていない判断条件をどう見つけますか。

**Geminiは、規程だけでは扱いを決められない領収書を見つけて、担当者に判断を求めました。** 依頼は「上長に回す前に宿泊費申請の書類を確認する」ことでした。規程3行目は会社宛ての領収書を扱っていますが、ローワンさんの286ドルの申請では、領収書2ページ目の宛名がご本人でした。Geminiは両方を引用して、本人宛てならどうするかを質問しました。別の作業画面で同じ申請書を使い、規程に条件を1文加えると、Geminiは追加した行を引用し、質問は0件になりました。

[元の規程](rowan-travel-procedure-original.txt) · [1文を加えた規程](rowan-travel-procedure-clarified.txt) · [ローワンさんの申請書と領収書](AQ-4176.pdf) · [2回の読解記録](rowan-review.json)

[回答と根拠をJTで開く](https://judgment-transfer-unql76xapq-an.a.run.app/help/?lang=ja&answer=Q01#ask-jt)

<a id="q02"></a>

### Q02. JTは、誰のどんな判断を引き継ぐための仕組みですか。

**後任が、そのつど経験者に聞いていた判断を引き継ぐための仕組みです。** たとえば、経費の確認を引き継いだ人が、本人宛ての領収書を上長に回してよいか迷うことがあります。経験者が受け付ける条件を説明し、指定された承認者がその版を承認します。後任は次の申請で、条件とその根拠を確認できます。支出を承認するのは上長です。

[回答と根拠をJTで開く](https://judgment-transfer-unql76xapq-an.a.run.app/help/?lang=ja&answer=Q02#ask-jt)

<a id="q03"></a>

### Q03. Geminiがその場で資料を読む操作と、保存済みの結果を確認する操作はどれですか。

**作業画面で規程と申請・領収書のPDFを登録し、「業務を整理する」を選ぶと、Geminiが新たに資料を読み、質問とその根拠を示します。**「経費4件の判断を比較する」では、保存済みの判定とその元になった資料を確認できます。業務委託の請求照合の動画は、別のローカル環境での操作を収録したものです。

[回答と根拠をJTで開く](https://judgment-transfer-unql76xapq-an.a.run.app/help/?lang=ja&answer=Q03#ask-jt)

<a id="q04"></a>

### Q04. 文書に答えるAIや既存のルールエンジンに、JTは何を加えますか。

**経験者の説明を加えたことで、どの案件の判断が変わったかを確かめられます。** Geminiは規程と案件資料の該当箇所を示し、判断に足りない条件を担当者に尋ねます。説明が承認されたら、同じ案件に変更前後の条件を適用できます。経費4件では、上長の確認に進めるようになったのはサムさんだけです。ジョーダンさんは領収書の提出待ち、テイラーさんの日程変更は引き続き上長の判断待ちです。

[経費4件の判断を比較する](https://judgment-transfer-unql76xapq-an.a.run.app/assets/demo/index.html?lang=ja#2)

[回答と根拠をJTで開く](https://judgment-transfer-unql76xapq-an.a.run.app/help/?lang=ja&answer=Q04#ask-jt)

[JTの公開画面](https://judgment-transfer-unql76xapq-an.a.run.app/?lang=ja) · [公開実装](../../README_ja.md)

## 原資料をどう読み取るか

<a id="q05"></a>

### Q05. どのような資料を登録できますか。

**テキスト、文字を選択できるPDF、画像、短い動画を登録できます。**業務資料は最大5ファイル、合計20 MiBです。PDFは10ページまで、MP4動画は60秒までです。画像だけのスキャンPDFは、該当ページをPNGまたはJPEGにして登録します。

[回答と根拠をJTで開く](https://judgment-transfer-unql76xapq-an.a.run.app/help/?lang=ja&answer=Q05#ask-jt)

<a id="q06"></a>

### Q06. サムさんの領収書は正しく読めましたか。1ドルの変更にも気づきますか。

**申請額は348ドルです。PDFの2ページ目には、宛名と宿泊者がサムさんで、本人が348ドルを支払ったことが記載されています。**サムさんの実演用規程では、10行目に「本人宛なら担当者に確認する」と明記されています。別の読解検証で、申請額を348ドルのまま、領収書の本人支払額だけを349ドルに変えると、Geminiは1ドルの差を指摘し、訂正の根拠として規程8行目を示しました。

[回答と根拠をJTで開く](https://judgment-transfer-unql76xapq-an.a.run.app/help/?lang=ja&answer=Q06#ask-jt)

<a id="q07"></a>

### Q07. 領収書の宛名に注目するよう、あらかじめ指示したのですか。

**宛名には触れず、「上長に回す前に宿泊費申請の書類を確認してください」とだけ依頼しました。**同じ申請書と依頼文を使い、各版を新規画面で1回ずつ実行しました。元の規程での質問は「会社宛ではなく従業員個人宛の領収書を、出張担当者はどう扱えばよいですか」です（日本語訳）。もう一方の規程には本人宛の条件を一文加えました。

[回答と根拠をJTで開く](https://judgment-transfer-unql76xapq-an.a.run.app/help/?lang=ja&answer=Q07#ask-jt)

| 規程にある条件 | 質問数 | Geminiが示した根拠 |
| --- | --- | --- |
| 会社宛の条件のみ | 1件 | 規程3行目と、ローワン・エリスさんの申請PDFの2ページ目 |
| 本人宛の条件を追記 | 0件 | 規程3行目と、本人宛も受理できると追記した6行目 |

<a id="q08"></a>

### Q08. 引用先が正しくても、読み取りを誤ることはありますか。

**あります。引用は、担当者が読み取りの正しさを原本で確かめる手掛かりです。**JTは資料の版と引用箇所を照合します。担当者はPDFの該当ページや動画の該当場面で「誰が支払ったか」などを確かめ、案件情報を確定します。

[回答と根拠をJTで開く](https://judgment-transfer-unql76xapq-an.a.run.app/help/?lang=ja&answer=Q08#ask-jt)

[ローワンさんの読解記録](rowan-review.json) · [元の規程・10行目](../../app/web/samples/expense_policy.txt#L10) · [サムさんの領収書・2ページ目](https://judgment-transfer-unql76xapq-an.a.run.app/assets/samples/receipts/USD-261002.pdf#page=2) · [1ドル差の読解結果](../../docs/screenshots/06-changed-amount.jpg) · [対応形式と上限](https://judgment-transfer-unql76xapq-an.a.run.app/help/materials?lang=ja) · [申請書・領収書の原本](AQ-4176.pdf)

286ドルの比較は、2026年12月2日の初回読解の出力とVertex AIの呼び出し記録に基づきます。

## 4件のうち、判断が変わったのは1件

<a id="q09"></a>

### Q09. 担当者は、どのような条件を補いましたか。

**領収書の宛名と宿泊者がどちらも申請者本人であれば、本人宛でも受け付けられると説明しました。**そのうえで、宿泊日程が承認済みの日程と一致し、領収書に本人の支払額と支払済みであることが明記され、申請額と一致する必要があります。日程変更の可否は上長が判断します。

[回答と根拠をJTで開く](https://judgment-transfer-unql76xapq-an.a.run.app/help/?lang=ja&answer=Q09#ask-jt)

<a id="q10"></a>

### Q10. 同じ案件に補足後の条件を適用すると、何が変わりましたか。

**新たに進んだのはサムさんだけです。書類確認を終え、上長の承認に回せる申請は4件中1件から2件になりました。**

[回答と根拠をJTで開く](https://judgment-transfer-unql76xapq-an.a.run.app/help/?lang=ja&answer=Q10#ask-jt)

| 申請者 | 条件を補う前 | 条件を補った後 |
| --- | --- | --- |
| アレックス・モーガン | 書類確認が完了 | 引き続き上長の承認へ |
| サム・リベラ | 本人宛を受理できるか保留 | 書類確認が完了し、上長の承認へ |
| ジョーダン・チェン | 予約確認書のみで、領収書待ち | 引き続き領収書の提出待ち |
| テイラー・ブルックス | 宿泊日程の変更について判断待ち | 引き続き上長の日程変更判断待ち |

<a id="q11"></a>

### Q11. 条件を作る際に使わなかった案件にも適用できましたか。

**ケイシーさんの276ドルは書類確認が完了し、ジェイミーさんの424ドルは金額の訂正に戻りました。**ジェイミーさんの本人支払額は264ドルで、会社の前払いが160ドルありました。宿泊代の総額は申請額と一致しても、本人が支払った額とは一致しません。

[回答と根拠をJTで開く](https://judgment-transfer-unql76xapq-an.a.run.app/help/?lang=ja&answer=Q11#ask-jt)

<a id="q12"></a>

### Q12. 必要な根拠が足りない場合や、承認済みの条件が矛盾する場合はどうなりますか。

**承認済みの条件を適用するために必要な案件情報が欠けていれば、保留して人の確認に戻します。**同じ優先順位の条件が異なる処理を求める場合も保留します。一方、金額の不一致が確認でき、訂正に戻す条件が承認済みなら、その条件を適用します。理由は判定記録で確認できます。

[回答と根拠をJTで開く](https://judgment-transfer-unql76xapq-an.a.run.app/help/?lang=ja&answer=Q12#ask-jt)

[4件の前後比較](https://judgment-transfer-unql76xapq-an.a.run.app/assets/demo/index.html?lang=ja#2) · [追加2件の判定](https://judgment-transfer-unql76xapq-an.a.run.app/assets/demo/index.html?lang=ja#3) · [6件の再検証記録](../../evaluation/finale-recheck.md)

## Google Cloud上の承認と実行

<a id="q13"></a>

### Q13. Google Cloudの各サービスは、何を担当していますか。

**1件の申請を、元の領収書から判断記録までたどれます。** Cloud Runが資料の登録を受け付け、原本を非公開のCloud Storageに保存します。Cloud Tasksが読解依頼を受け付けると、Cloud RunのワーカーがVertex AI上のGemini 3.5 Flashに資料を渡し、返された引用箇所を照合します。人が条件を承認し、案件の事実を確定すると、ルールエンジンがその版を適用します。Firestore Nativeは、更新した案件の状態と実行記録を同時に保存します。

[資料の確認から判定までの構成](../architecture.md) · [読解処理の実装](../../app/review_jobs.py) · [承認済み条件の実行処理](../../app/approved_execution.py)

[回答と根拠をJTで開く](https://judgment-transfer-unql76xapq-an.a.run.app/help/?lang=ja&answer=Q13#ask-jt)

<a id="q14"></a>

### Q14. 条件案は誰が承認しますか。根拠資料が改訂されたらどうなりますか。

**承認者は、どの版の条件案を承認するのかを確認します。**業務担当者が根拠を確認し、指定した承認者に専用リンクを渡せます。JTは承認者・日時・版を記録し、案件の処理を確定する前に資料を識別するハッシュ値と版を照合します。根拠が変われば改めて確認します。承認済みの旧版を指定して比較することもできます。

[回答と根拠をJTで開く](https://judgment-transfer-unql76xapq-an.a.run.app/help/?lang=ja&answer=Q14#ask-jt)

<a id="q15"></a>

### Q15. 同じ依頼を再送したとき、記録の重複や食い違いをどう防ぎますか。

**同じ識別キーで同じ資料の登録を再送した場合、最初の受付記録を返せます。**承認済みの処理を確定する前には、案件の現在の状態も照合します。新しい状態と実行記録はFirestoreの一つのトランザクションで保存します。後から結果を開けば、適用した条件と根拠資料の版までたどれます。

[回答と根拠をJTで開く](https://judgment-transfer-unql76xapq-an.a.run.app/help/?lang=ja&answer=Q15#ask-jt)

<a id="q16"></a>

### Q16. 資料の閲覧範囲はどう決まりますか。顧客の本番環境で何を確認しますか。

**原本は非公開で、作業画面へのアクセスは作成時のブラウザーセッションにひも付きます。**承認用リンクの対象は特定の条件案です。Google Cloud版では、Vertex AIのモデルの利用先をグローバルに設定しています。顧客の実データを扱う前に、本人確認と権限、保存期間、処理を許可する地域を顧客と定めます。

[回答と根拠をJTで開く](https://judgment-transfer-unql76xapq-an.a.run.app/help/?lang=ja&answer=Q16#ask-jt)

[技術構成](../../docs/architecture.md) · [承認の手順](https://judgment-transfer-unql76xapq-an.a.run.app/help/approval?lang=ja) · [承認済み条件の実装](../../app/approved_execution.py)

## 検証で確かめたこと

<a id="q17"></a>

### Q17. 「10件中10件が一致」とは、何を測定した数字ですか。

**経費申請6件に対してルールを延べ10回適用し、すべて参照用の判定結果と一致したという意味です。**v1.0.98で、同じ4件の補足前・補足後と、追加2件を再検証しました。記録済みの担当者説明と人が確認した案件情報を使い、検証用に承認しました。この10回の条件適用でモデルの呼び出しは0回です。

[回答と根拠をJTで開く](https://judgment-transfer-unql76xapq-an.a.run.app/help/?lang=ja&answer=Q17#ask-jt)

<a id="q18"></a>

### Q18. 同じ担当者説明をGeminiに渡す場合より、構造化した条件の成績はよかったですか。

**初期の比較試験では、人手を要さず正しく完了した割合は両方式で同じでした。**v1.0.15で異なる24案件を各方式につき3回ずつ実行しました。資料のみは33.3％、担当者の説明文を加えると66.7％、JTの構造化条件でも66.7％でした。失敗も分母に含めています。承認済み条件では、どの根拠で判定したかをたどり、同じ条件で再実行できます。

[回答と根拠をJTで開く](https://judgment-transfer-unql76xapq-an.a.run.app/help/?lang=ja&answer=Q18#ask-jt)

<a id="q19"></a>

### Q19. 後任に判断のポイントが伝わったか、どう確かめられますか。

**後任に初めて見る案件を渡し、JTの判定を見る前に、次の対応とその理由を答えてもらいます。** 引き継ぎ元は案件ファイルと回答ページのリンクを渡します。後任は案件の事実、承認済み条件、引用箇所を読んで回答し、回答ファイルを返します。JTが選ばれた対応と承認済み条件による判定を照合します。引き継ぎ元は、後任がどこに着目したかを理由から確認できます。

[引き継ぎ依頼と回答を照合する実装](../../app/web/handoff/owner.js)

[回答と根拠をJTで開く](https://judgment-transfer-unql76xapq-an.a.run.app/help/?lang=ja&answer=Q19#ask-jt)

<a id="q20"></a>

### Q20. 原資料を読ませた検証では、費用と時間はどれくらいでしたか。

**286ドルの申請を使った2回の読解で、モデル利用料の推計は合計0.0482米ドルでした。**読解を依頼して完了を確認するまでの時間は、それぞれ9.58秒と9.60秒です。金額はこの2回の入出力トークンから算出し、サーバーや保存などの費用は別です。確認済みの案件情報に承認済みの条件を適用する際、モデルは呼び出しません。

[回答と根拠をJTで開く](https://judgment-transfer-unql76xapq-an.a.run.app/help/?lang=ja&answer=Q20#ask-jt)

[6件の再検証記録](../../evaluation/finale-recheck.md) · [3方式の比較試験](../../evaluation/EVALUATION_REPORT.md) · [後任の回答と照合](../../app/web/handoff/owner.js)

処理時間とモデル利用料の推計は、2026年12月2日にソリファンが実施した読解の記録に基づきます。

## 別の業務に適用するには

<a id="q21"></a>

### Q21. 経費精算以外では、どのような仕事に使えますか。

**業務委託者の請求書を契約書の報酬額と突き合わせ、月の途中で開始した初月分を確認しました。**担当者が暦日による日割りを承認すると、一致した請求は仕訳案の確認に進みました。もう1件は計算額33,333円に対して請求額34,000円で、差額667円があるため担当者の確認待ちになりました。

[回答と根拠をJTで開く](https://judgment-transfer-unql76xapq-an.a.run.app/help/?lang=ja&answer=Q21#ask-jt)

90,000円 × 15日 ÷ 30日 ＝ 45,000円

<a id="q22"></a>

### Q22. 別の部署が、自分たちの業務で試すには何が必要ですか。

**繰り返し発生する判断を一つ選び、原資料、数件の案件、条件を説明できる業務担当者をそろえます。**業務ごとの確認項目と許される処理を定め、共通のルールエンジンで試します。公開版には、請求書を経理の承認に回せるかを試す資料一式があります。

[回答と根拠をJTで開く](https://judgment-transfer-unql76xapq-an.a.run.app/help/?lang=ja&answer=Q22#ask-jt)

<a id="q23"></a>

### Q23. 複数の担当者が一斉に資料を登録するとどうなりますか。

**Cloud Tasksが読解依頼を受け付け、担当者は同じブラウザーから受付記録を開いて結果を確認できます。**v1.0.84で資料の読解を50件同時に依頼した検証では、全件が完了し、すべての出典照合が通りました。完了時間の95パーセンタイルは約68秒です。この数値は当該負荷での資料読解を測ったものです。

[回答と根拠をJTで開く](https://judgment-transfer-unql76xapq-an.a.run.app/help/?lang=ja&answer=Q23#ask-jt)

<a id="q24"></a>

### Q24. どのような現場で試し、導入効果を何で測りますか。

**似た案件で判断が分かれた現場や、同じ例外のたびに一人の経験者に確認している現場から始めます。** 業務担当者と各案件の扱いと理由を決め、一部は条件を作る前に取り分けます。まず現在の引き継ぎ方法で後任に案件を任せ、次に同程度の難しさの未使用案件をJTで引き継いで比べます。誤って先に進めた件数と、不要な照会の件数は分けて数えます。後任の確認時間と経験者の対応時間も記録すれば、時間を短縮しながら必要な判断を保てたかを確かめられます。

[回答と根拠をJTで開く](https://judgment-transfer-unql76xapq-an.a.run.app/help/?lang=ja&answer=Q24#ask-jt)

[請求書と契約書の照合画面](../../docs/screenshots/07-invoice-on-hold-ja.jpg) · [請求書の承認回付用資料](https://judgment-transfer-unql76xapq-an.a.run.app/help/starter-kits/invoice-routing?lang=ja) · [50件の同時読解記録](https://www.solid-fdn.co.jp/readinessops/judgment-transfer-development.html)

## 似た2件で対応が分かれるとき

<a id="q25"></a>

### Q25. 似た2件を、ある担当者が「進める」「保留」に分けた理由を聞けますか。

**はい。JTが当初同じ判断をした2件を選び、同じ担当者が実際には対応を分けたことを記録します。**Geminiが案件情報から確認すべき違いを選び、JTがその点について質問を表示します。たとえば同じ請求書番号でも、前回と別の納品を確認できたかが違えば、その違いが判断に影響したかを担当者に聞けます。

[回答と根拠をJTで開く](https://judgment-transfer-unql76xapq-an.a.run.app/help/?lang=ja&answer=Q25#ask-jt)

<a id="q26"></a>

### Q26. 記録されている項目がすべて同じなら、何を質問しますか。

**「ほかにどの資料や情報を見て判断しましたか」と尋ねます。**担当者が納品書や連絡事項を別途確認していた可能性があります。まず、実際に何を見て対応を分けたかを確かめ、その根拠を条件案に使えます。

[回答と根拠をJTで開く](https://judgment-transfer-unql76xapq-an.a.run.app/help/?lang=ja&answer=Q26#ask-jt)

<a id="q27"></a>

### Q27. 担当者の回答を下書き保存しただけで、案件の扱いは変わりますか。

**下書きの段階では、それまでに承認された条件が有効です。**v1.0.99の通常APIを使ったローカル検証で、請求書番号が重複した2件を再処理しました。説明を保存する前も、下書き保存後も、両方が保留でした。その後、検証用に条件を承認し、同じ2件をもう一度処理しました。

[回答と根拠をJTで開く](https://judgment-transfer-unql76xapq-an.a.run.app/help/?lang=ja&answer=Q27#ask-jt)

<a id="q28"></a>

### Q28. 承認後、どちらの請求書が経理に回りましたか。

**以前の請求とは別の納品を確認できた1件だけが、承認待ちに進みました。**どちらも取引先と納品は確認済みで、分割請求の契約があり、請求書番号は重複していました。前回と同じ納品を指すもう1件は保留のままです。支払うかどうかは経理が決めます。

[回答と根拠をJTで開く](https://judgment-transfer-unql76xapq-an.a.run.app/help/?lang=ja&answer=Q28#ask-jt)

[2件を比べる実装](../../app/contrast_question.py) · [請求書の承認テスト](../../tests/test_contrast_question.py) · [承認済み条件の実装](../../app/approved_execution.py)

## どこまでの判断を任せられるか

<a id="q29"></a>

### Q29. AIの確信度がどれくらいなら案件を先に進めますか。

**先に進めるかは、確認済みの案件情報が承認された条件を満たすかで決まります。**サムさんの名前がはっきり読めても、それだけで書類確認は完了しません。宿泊日程、宿泊者、支払状況、本人支払額も照合します。適用する版・案件情報・開始時の状態が同じなら、次の対応も同じです。

[回答と根拠をJTで開く](https://judgment-transfer-unql76xapq-an.a.run.app/help/?lang=ja&answer=Q29#ask-jt)

<a id="q30"></a>

### Q30. 申請額が本人支払額と一致しても、保留すべき例はありますか。

**あります。本人支払184.75ドルと会社前払75.25ドルの合計は260ドルです。**最終領収書の総額が220ドルなら、申請額と本人支払額が一致していても40ドルの差が残ります。この入力では公開版の経費ルールは書類確認を完了しました。ローカルの改善候補では、原資料で支払者が2者だけで調整額もないと確認できた場合に保留できました。

[回答と根拠をJTで開く](https://judgment-transfer-unql76xapq-an.a.run.app/help/?lang=ja&answer=Q30#ask-jt)

<a id="q31"></a>

### Q31. サムさんの判定と根拠を確認し、自分でも資料の読解を試すには？

**記録済みの判断は、経費4件の比較画面でサムさんを選ぶと確認できます。新たに読み取るには、作業画面を開いて規程と申請・領収書のPDFを登録します。** 「業務を整理する」を選び、表示された規程の行と領収書のページを原本に照らして確認してください。ローワンさんの例も試す場合は、Q01の原資料を使います。2つの新しい作業画面で、依頼文と申請書を同じにして、規程だけを入れ替えます。

[サムさんを含む4件の判定](https://judgment-transfer-unql76xapq-an.a.run.app/assets/demo/index.html?lang=ja#2) · [サムさんの規程](../../app/web/samples/expense_policy.txt) · [申請書と領収書](../../app/web/samples/receipts/USD-261002.pdf) · [新しい作業を始める](https://judgment-transfer-unql76xapq-an.a.run.app/?lang=ja#workbench) · [ローワンさんの原資料](#q01)

[回答と根拠をJTで開く](https://judgment-transfer-unql76xapq-an.a.run.app/help/?lang=ja&answer=Q31#ask-jt)

<a id="q32"></a>

### Q32. 原資料を社内に置く運用はできますか。

**Lenovo ThinkEdge SE100版では、導入後、OpenVINOを使って端末のCPU上で新しい資料を読み取れます。**原本・承認済みの条件・判断記録は端末内に保存されます。Google Cloud版では、Vertex AI上のGeminiが資料を読み取ります。

[回答と根拠をJTで開く](https://judgment-transfer-unql76xapq-an.a.run.app/help/?lang=ja&answer=Q32#ask-jt)

[技術構成](../../docs/architecture.md) · [4件の前後比較](https://judgment-transfer-unql76xapq-an.a.run.app/assets/demo/index.html?lang=ja#2) · [機器内で動くJT](../../platforms/thinkedge-se100/README_ja.md)
