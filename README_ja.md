# Judgment Transfer — by SOLIFAN

[English](README.md)

**次の担当者も、同じ根拠で判断できるでしょうか。** 宿泊費の手順書に会社宛ての領収書の扱いしか書かれていないとき、社員本人宛ての領収書が来たらどうするか。Judgment Transfer（JT）では、Geminiが手順書と実際の書類を読み合わせ、判断が分かれる箇所を担当者に尋ねます。担当者が条件を補って承認すると、どの案件を先に進められるようになったかを、同じ原票で確かめられます。

[英語の実演動画を見る（3分59秒）](https://drive.google.com/file/d/1z53xQyP8T3pYBsWoVjkbaXM0YK1THop2/view?usp=sharing) · [日本語のJTで試す](https://judgment-transfer-unql76xapq-an.a.run.app/?lang=ja) · [原票と検証結果を見る](#原票と検証結果)

## 原票と検証結果

| 確かめたこと | 入力と結果 | 根拠 |
|---|---|---|
| Geminiは手順書にない条件を見つけられるか | ローワンさんの宿泊費について「上長に回す前に書類を確認する」とだけ依頼しました。会社宛てを定めた手順書3行目と、本人宛ての領収書2ページ目を根拠に、Geminiが本人宛ての扱いを質問。別の作業画面で、同じ原票と本人宛ての条件を1文加えた手順書を読ませると、質問は1件から0件になりました。 | [元の手順書](docs/qa/rowan-travel-procedure-original.txt) · [1文追加後](docs/qa/rowan-travel-procedure-clarified.txt) · [原票PDF](docs/qa/AQ-4176.pdf) · [2回の読解記録](docs/qa/rowan-review.json) |
| 人が承認した条件で誰の判断が変わるか | 同じ4件を元の条件と承認後の条件で比較。サムさんの1件だけが保留から書類確認完了に変わり、上長に回せるようになりました。条件を決めた後に追加した2件では、1件が書類確認完了、1件が金額訂正になりました。 | [4件の前後比較](https://judgment-transfer-unql76xapq-an.a.run.app/assets/demo/index.html?lang=ja#2) · [追加2件の原票と判定](evaluation/finale-recheck.md) |
| 原票の金額が変わったら気づけるか | 別の読解検証で、申請額を348ドルに保ったまま領収書の本人支払額だけを349ドルに変更。Geminiは1ドルの差を指摘し、訂正が必要な根拠として規程8行目を示しました。 | [元の申請書・領収書](app/web/samples/receipts/USD-261002.pdf) · [変更後の読解画面](docs/screenshots/06-changed-amount.jpg) |

## 経費精算の判断を引き継ぐ

### 領収書を読み、担当者に何を確かめたか

実演では新しい作業画面を開き、経費規程のテキストファイルと、申請書・領収書をまとめたPDFを登録して「業務を整理する」を選びます。

![新しい作業画面に経費規程と申請書・領収書の2ファイルを登録した直後](docs/screenshots/00-uploaded-documents.jpg)

サムさんの宿泊費は **348ドル**。領収書には本人が全額を支払ったとありますが、宛名も本人です。この実演の経費規程には、本人宛ての領収書を受け付ける条件を担当者に確認するよう、10行目に明記されています。Geminiはその箇所を示し、具体的に何を確認すればよいかを尋ねました。[経費規程の10行目](app/web/samples/expense_policy.txt#L10) · [申請書と領収書の原本（PDF）](app/web/samples/receipts/USD-261002.pdf)

![Geminiが本人宛て領収書の扱いを質問し、その根拠となる規程と担当者の説明が並ぶ画面](docs/screenshots/01-missing-rule.jpg)

担当者の説明では、宛名と宿泊者名が申請者に一致し、宿泊日が承認済みの日程と一致し、本人の支払額と支払済みであることが明記されていれば受け付けます。JTはこの条件を承認した人・日時・版を記録します。[承認時の画面](docs/screenshots/02-approved-guidance.jpg)

### 条件を加えると、同じ4件の判断はどう変わるか

変わったのはサムさんの申請だけです。書類確認を終えた案件は**1件から2件**になりました。ここで上長に引き継ぎ、経費として認めるかどうかは上長が判断します。

![同じ4件の承認前後を比較し、サムさんの書類確認が完了したことを示す画面](docs/screenshots/02-verify-change.jpg)

| 申請者 | 元の手順 | 条件を加えた後 |
|---|---|---|
| アレックス | 書類確認が完了 | 書類確認が完了 |
| サム | 確認を保留 | 書類確認が完了し、上長の承認へ |
| ジョーダン | 領収書の提出待ち | 領収書の提出待ち |
| テイラー | 宿泊日程の変更について上長の判断待ち | 引き続き上長の判断待ち |

ジョーダンさんは予約確認書のみを提出しました。添付資料をこの予約確認書に差し替え、元の条件と補足後の条件で改めて検証した結果です。条件を作る際に使わなかった2件では、ケイシーさんの276ドルは書類確認が完了。ジェイミーさんの424ドルには会社の前払い160ドルが含まれ、領収書上の本人支払額は264ドルだったため、金額の訂正に戻りました。[4件の比較を開く](https://judgment-transfer-unql76xapq-an.a.run.app/assets/demo/index.html?lang=ja#2) · [追加の2件を試す](https://judgment-transfer-unql76xapq-an.a.run.app/assets/demo/index.html?lang=ja#3)

v1.0.98で承認済みの説明と確認済みの案件情報を使って再検証したところ、**延べ10件**（同じ4件の前後と追加2件）の判定が公開例と一致しました。公開例では保存した記録を読めます。新しい資料をGeminiに読み取らせるときは、自分の作業画面からファイルを登録します。[10件の照合方法と結果](evaluation/finale-recheck.md) · [自分の資料で始める](https://judgment-transfer-unql76xapq-an.a.run.app/?lang=ja#workbench)

### 業務委託の請求照合

月の途中から業務を始めた委託先の請求書を、契約書と突き合わせます。契約書には月額が記載されていますが、初月の日割り方法は決まっていません。ローカル環境で収録したこの例では、担当者が暦日での日割りを承認しました。1件目は **90,000円 × 15日 ÷ 30日 ＝ 45,000円** が請求額と一致し、仕訳案の確認へ進みます。2件目は計算額33,333円に対して請求額34,000円。**667円の差**があるため、担当者の確認を待ちます。[2件目の請求照合画面](docs/screenshots/07-invoice-on-hold-ja.jpg)

![契約条件から算出した45,000円と請求額が一致し、仕訳案を確認できる状態になった画面](docs/screenshots/04-contractor-invoice-ja.jpg)

公開アプリでは「この請求書を経理の承認に回してよいか」という別の業務も試せます。資料一式に手順書、案件、担当者の説明が入っています。[請求書の承認回付を試す](https://judgment-transfer-unql76xapq-an.a.run.app/help/starter-kits/invoice-routing?lang=ja) · [経費精算と請求照合の画面を見る](docs/screenshots/README_ja.md)

## 技術構成

| 処理 | 担当と記録 |
|---|---|
| 資料を読む | Cloud Runが資料を受け付けて非公開のCloud Storageに保存。資料確認をCloud Tasksで受け付け、Geminiが根拠箇所を示して条件案を作成します。 |
| 条件を承認する | 担当者が根拠を読んで承認すると、承認者・日時・条件の版が記録されます。 |
| 案件を検証する | Cloud Run上の共通ルールエンジンが、承認済みの版と確認済みの案件情報を使って判定します。案件の状態と実行記録はFirestoreで同時に確定します。 |

作業画面の[「JTについて質問する」](https://judgment-transfer-unql76xapq-an.a.run.app/help/?lang=ja#ask-jt)から、「条件案は誰が承認するのか」「なぜこの案件は保留になったのか」などを調べられます。回答の出典を開くと、参照した版の記載を確認できます。練習用の案件では、条件を変えて判断の違いを試せます。検証で扱う書類確認、差し戻し、保留は作業スペース内に記録されます。[テーマからヘルプを探す](https://judgment-transfer-unql76xapq-an.a.run.app/help/questions?lang=ja) · [製品Q&A](docs/qa/product-qa-ja.md) · [構成図](README.md#architecture) · [技術構成と実装箇所](docs/architecture.md) · [公開版とソースの照合](docs/distribution.md) · [ソリファンの開発記録](https://www.solid-fdn.co.jp/readinessops/judgment-transfer-development.html)

業務ごとに、確認する項目、適用する条件、次の対応を定義し、同じルールエンジンで検証できます。一つの業務で条件を固め、追加案件でも結果を確かめてから、次の担当者に引き継げます。[業務定義の形式](app/contracts/jt_contracts.schema.json)

[実演についての質問と回答（日本語PDF）](docs/qa/JT_Singapore_Jury_QA_JA.pdf) · [質問別に根拠を読む](docs/qa/jury-qa-ja.md)

## 処理能力と現場での試し方

**資料確認を同時に依頼した場合。** v1.0.84で50件を同時に依頼した検証では、50件すべてで読解が完了し、示された出典の照合も通りました。読解の完了時間の95パーセンタイルは約68秒でした。[測定条件と結果](https://judgment-transfer-unql76xapq-an.a.run.app/help/?lang=ja&answer=Q23#ask-jt)

**現場で引継ぎの効果を確かめる方法。** 同じ例外が起きるたびに経験者への確認が必要な業務を一つ選びます。担当者間で判断が分かれた過去案件を集め、一部で条件を整え、残りを後任に任せます。事前に合意した判定と照合し、誤って先に進めた件数、不要な照会の件数、後任の確認時間、経験者の説明時間を測ります。[導入時の評価方法](https://judgment-transfer-unql76xapq-an.a.run.app/help/?lang=ja&answer=Q24#ask-jt)

## オンプレミスで使う場合

Lenovo ThinkEdge SE100版では、OpenVINOを使ってCPUで新しい資料を読み取り、原本・承認・判定を機器内に保存します。[日本語ガイドと画面例](platforms/thinkedge-se100/README_ja.md) · [構成図](platforms/thinkedge-se100/ARCHITECTURE_ja.md) · [実機の検証結果](platforms/thinkedge-se100/VERIFICATION_ja.md)

[操作・ローカル起動ガイド](START_HERE_ja.md) · [アプリケーションソース](app/) · [テスト](tests/) · [初期の評価結果](evaluation/EVALUATION_REPORT.md) · [ソリファン](https://www.solid-fdn.co.jp/)
