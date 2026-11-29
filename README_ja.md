# Judgment Transfer — by SOLIFAN

**担当者の判断を、次の人が使い、結果を確かめられる条件にする。**

手順書や証拠資料を登録すると、Geminiが判断に足りない条件を探し、該当箇所を示して担当者への質問を作ります。担当者が説明を加えて承認すると、同じ案件に条件を適用し、判断の変化と次に対応する人を確認できます。

[JTを開く](https://judgment-transfer-unql76xapq-an.a.run.app/?lang=ja) · [経費精算の実演を開く](https://judgment-transfer-unql76xapq-an.a.run.app/assets/demo/index.html?lang=ja) · [English](README.md)

公開アプリとこのリポジトリのアプリケーションソースは **v1.0.98** です。決勝では、ローカル環境で収録した業務委託の請求照合も紹介しています。[版とソースの照合](docs/distribution.md)

## 経費精算の書類確認

経費規程の10行目には、社員本人宛ての領収書を受け付ける条件が記載されていません。Geminiが不足を指摘し、担当者が確認条件を承認します。承認者・承認日時・版が記録されます。

[![Geminiが経費規程の10行目を示し、社員本人宛て領収書の受入条件を質問する画面](docs/screenshots/01-missing-rule.jpg)](https://judgment-transfer-unql76xapq-an.a.run.app/assets/demo/index.html?lang=ja#1)

承認した条件で同じ4件を比較すると、書類確認が済んだ案件は**1件から2件**になりました。判断が変わったのはSamの**348ドル**の申請です。Jordanは領収書の提出待ち、Taylorは宿泊日程の変更について上長の判断待ちです。追加の2件を含む**延べ10件**の判定は、公開済みの結果と一致しました。

[![4件を同じ事実と初期状態で再確認した結果。Samの案件が上長承認待ちに進んでいる](docs/screenshots/02-verify-change.jpg)](https://judgment-transfer-unql76xapq-an.a.run.app/assets/demo/index.html?lang=ja#2)

資料の読み取りは、本人支払額だけを348ドルから349ドルに変えた領収書でも確認しました。Geminiは、申請額との差が**1ドル**あることを根拠付きで示しました。

[公開済みの比較結果](https://judgment-transfer-unql76xapq-an.a.run.app/api/v1/demo/expense) · [決勝の収録画像](docs/screenshots/README.md)

## 業務委託の請求照合

契約書と請求書を照合し、初月の日割り方法が資料にない場合は担当者の確認を待ちます。担当者が暦日での日割りを承認すると、**90,000円 × 15日 ÷ 30日 = 45,000円**と計算され、請求額が一致する案件は仕訳案の確認へ進みます。別の請求書は計算額より**667円**高いため、確認待ちに残ります。

![業務委託の請求照合で、45,000円の一致と仕訳案の確認待ちを表示した実画面](docs/screenshots/04-contractor-invoice-ja.jpg)

## 技術構成と操作

Geminiが資料を読み取り、根拠と条件案を提示します。担当者が承認した版をCloud Run上のルールエンジンが適用します。Firestoreに判断・承認・実行の履歴を、非公開のCloud Storageに資料を保存します。

[操作ガイド](START_HERE_ja.md) · [技術構成](docs/architecture.md) · [更新履歴](CHANGELOG.md) · [SOLIFAN](https://www.solid-fdn.co.jp/)
