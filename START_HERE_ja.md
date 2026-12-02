# Judgment Transfer 操作ガイド

[English](START_HERE.md) · [製品概要](README_ja.md) · [公開アプリ](https://judgment-transfer-unql76xapq-an.a.run.app/?lang=ja)

| 試したいこと | 開く場所 |
|---|---|
| 経費規程を読み、判断が変わった理由を追う | [経費精算の検証記録](https://judgment-transfer-unql76xapq-an.a.run.app/assets/demo/index.html?lang=ja#1)で、根拠となった条文、同じ4件の比較、追加2件の順に進みます。 |
| 承認の進め方や、案件が保留になった理由を調べる | [テーマから質問を選ぶ](https://judgment-transfer-unql76xapq-an.a.run.app/help/questions?lang=ja)か、[JTに質問する](https://judgment-transfer-unql76xapq-an.a.run.app/help/?lang=ja#ask-jt)と、回答と根拠を確認できます。 |
| 新しい資料をGeminiに読み取らせる | [自分の作業画面](https://judgment-transfer-unql76xapq-an.a.run.app/?lang=ja#workbench)を開き、下の手順で資料を登録します。 |
| 用意された資料で別の業務を試す | [スターターキット](https://judgment-transfer-unql76xapq-an.a.run.app/help/starter-kits?lang=ja)から「請求書の承認回付」または「会議室の鍵返却」を選びます。手順書、案件、担当者の説明がそろっています。 |

キーボードで根拠を読むには、ヘルプを開いてTabキーを押し、**「本文へ移動」** を選びます。**「テーマから質問を探す」** でテーマと質問を選び、回答にある出典を開くと、**「回答に戻る」** で同じ質問に戻れます。

## 自分の資料で試す

1. **「チームで何を判断する必要がありますか。」** に、対象業務と判断したいことを書きます。**「ファイルを追加する」** で手順書を登録します。文章で補うときは **「業務担当者はどう判断していますか。」** に記入し、**「説明を追加する」** を選びます。
2. **「業務を整理する」** を選ぶと受付記録が表示されます。処理が終わったら、Geminiが示した根拠箇所と質問を読み、**「案件を試す準備をする」** を選びます。
3. **「条件案を確認して記録する」** を選び、確認した担当者と承認する業務責任者の氏名を入力します。根拠資料を確認して承認リンクを作成し、責任者は別のブラウザセッションでリンクを開いて承認します。元のタブで **「承認状況を確認する」** を選びます。[判断条件の承認手順](https://judgment-transfer-unql76xapq-an.a.run.app/help/approval?lang=ja)
4. 案件をファイルか手入力で追加し、事実と初期状態を確認して **「元の手順で試す」** を選びます。**「説明が必要な箇所を探す」** で表示された質問に担当者が回答し、**「説明から条件案を作る」** を選びます。補足後の版も、内容を確認して責任者の承認を受けます。
5. **「補足した条件で同じ案件を試す」** を選び、前後の判断と次の担当を見比べます。**「この結果を確定する」** を選ぶと、責任者名・日時・根拠・任意のメモを記録できます。別の案件を試すときは **「新しい案件で確かめる」** を選び、先に自分の判断を書いてからJTの結果と照合します。

**手順書などの登録上限**　合計5ファイル・20 MiBまで。1ファイルあたり、TXTは1 MiB、文字情報を含むPDFは5 MiB・10ページ、PNG/JPEGは2 MiB、MP4は10 MiB・60秒までです。文章で追加した担当者の説明も1ファイルとして数えます。個別の案件資料は案件欄から登録します。検証結果は作業スペース内に記録されます。

**作業を再開するには**　処理中の資料整理は受付時のリンクから開けます。同じブラウザで **「保存した作業を再開する」** を選ぶと、再開可能な作業が開きます。個々の検証は **「保存した検証」** から、確定した記録と根拠は **「判断の履歴」** から確認できます。[資料の登録方法](https://judgment-transfer-unql76xapq-an.a.run.app/help/materials?lang=ja) · [前後比較と新しい案件の試し方](https://judgment-transfer-unql76xapq-an.a.run.app/help/compare?lang=ja)

## ローカルで実行する

Python 3.12を使用します。MP4を扱う場合はFFmpegをインストールし、`ffprobe` を実行できる状態にします。リポジトリのルートで、以下をPOSIXシェルから実行します。

```bash
python3.12 -m venv .venv
.venv/bin/python -m pip install -r requirements.lock
bash jt local
```

`http://127.0.0.1:8080/?lang=ja` を開きます。**「すべての事例を見る」** から事例を選ぶと、Google Cloudの認証情報を使わずに付属の手順と説明を試せます。実行モードの表示は **「シミュレーション」** です。新しい資料のGeminiによる読み取りと公開済みの比較記録の閲覧は公開アプリで行えます。

この版の単体テストを実行するには、次のコマンドを使います。

```bash
PYTHONPATH=app .venv/bin/python -m unittest discover -s tests
```

## Google Cloudへの配備

`Dockerfile` はこのブランチのアプリケーションをビルドします。LIVE環境では `JT_MODE=LIVE` を指定し、サービスアカウントによるVertex AIへのアクセス、Firestore Native、非公開のCloud Storage、セッション・管理者用シークレット、およびワーカーURLを設定したCloud Tasksの資料整理キューを用意します。[技術構成と実装箇所](docs/architecture.md) · [公開版とソースの照合](docs/distribution.md)

番号付きのCloud Shell手順は、対象版の [v1.0.39の運用ガイド](https://github.com/solidfdn/judgment-transfer/blob/3f84e79f7c096f913b837f67bec7554e70051517/START_HERE_ja.md) にあります。既存環境を更新するときは導入済みの版に対応する手順を使い、`.jt/` の記録を保管してください。
