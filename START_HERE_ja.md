# Judgment Transfer：操作・運用ガイド

[English setup and operation guide](START_HERE.md)

[公開アプリを開く](https://judgment-transfer-unql76xapq-an.a.run.app/?lang=ja) · [経費精算の実演](https://judgment-transfer-unql76xapq-an.a.run.app/assets/demo/index.html?lang=ja) · [決勝の収録画像](README_ja.md)

公開アプリは **v1.0.98** です。経費精算の実演では、担当者が社員本人宛ての領収書を受け付ける条件を承認し、Samの書類確認が完了します。領収書や上長の判断を待つ案件は、確認待ちに残ります。

## 画面での操作

1. **Job and intended result** に対象業務と目的を記入します。**Upload file** で資料を入れるか、**Explanation or comment** に説明を書いて **Add explanation** で保存します。
2. **Organize the work** で確認事項と根拠を読みます。**Prepare a practice test** から検証条件の案を作成します。
3. **Responsible person** に担当者名を記入し、条件を確認して承認します。案件ファイルを読み込むか手入力で例を追加し、各案件の事実と初期状態を確認・確定します。
4. **Try the original instructions** で試します。画面のステップ2に進み、**Find what needs explaining** の質問に回答して **Draft the guidance** を選びます。作成された補足条件を確認・承認します。
5. **Try the same cases with the guidance** で前後の結果と各案件の根拠を確認します。**Finalize this result** で確定すると、担当者名・日時・任意のメモとともに結果を記録できます。

資料はTXT、テキストPDF、PNG/JPEG、短いMP4に対応し、合計5ファイル・20 MiBまで追加できます。ファイル別の上限はアップロード欄に表示されます。読み取られた事実は確定前に確認し、不明な項目は不明のまま扱います。検証中の操作は、隔離された練習用の案件状態に反映されます。

**Continue saved work** は同じタブで以前開いた作業を再開します。**Saved tests** は過去の検証結果を開きます。**Decision history** では確定済みの記録と版の比較を確認できます。確定済みの記録は編集できず、選択した記録の削除や履歴のリセットには確認が必要です。

## ローカルで実行する

Python 3.12を使い、リポジトリのルートで以下を実行します。

```bash
python3.12 -m venv .venv
.venv/bin/python -m pip install -r requirements.lock
JT_MODE=MOCK .venv/bin/python app/main.py
```

`http://127.0.0.1:8080` を開きます。Geminiでの資料確認と条件案の作成は公開アプリで試せます。

```bash
PYTHONPATH=app .venv/bin/python -m unittest discover -s tests
```

## Google Cloudへの配備

`Dockerfile` は v1.0.98 のCloud Run用イメージを構築します。LIVE環境ではFirestore Native、非公開のCloud Storage、Vertex AI用のCloud Runサービスアカウント、Secret Managerのセッション・管理者用シークレットを使います。[技術構成](docs/architecture.md)

番号付きのCloud Shell手順は [v1.0.39の運用ガイド](https://github.com/solidfdn/judgment-transfer/blob/3f84e79f7c096f913b837f67bec7554e70051517/START_HERE_ja.md) で確認できます。既存環境は、導入済みの版に対応する更新手順を使い、`.jt/` の記録を保管してください。

[版と配布ファイルの確認](docs/distribution.md)
