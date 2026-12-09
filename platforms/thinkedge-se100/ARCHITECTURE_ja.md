# ThinkEdge SE100版のアーキテクチャ

[日本語ガイド](README_ja.md) · [English](ARCHITECTURE.md) · [検証結果](VERIFICATION_ja.md)

**Judgment Transfer `1.0.98-se100.33`**。SE100のCPUが原本を読み取り、根拠を添えて判断条件を提案します。担当者が確認した案件情報と、責任者が承認した条件の版を受け取ると、JTのルールエンジンが処理先または保留を決めます。

## 配置と通信

```mermaid
flowchart TB
    B["Windowsブラウザ"] -->|"127.0.0.1:8090"| C["Windows OpenSSH"]
    subgraph HOST["Lenovo ThinkEdge SE100"]
        H["ホストのSSHサーバー"]
        subgraph UNIT["JTサービス · systemdの専用ネットワーク名前空間"]
            W["Gunicorn / Flask"] -->|"原本を読む"| R["OpenVINO（CPU）・OCR・音声認識"]
            W -->|"承認済み条件・確定した案件情報"| E["ルールエンジン"]
        end
        D[("原本・業務の版・判定履歴")]
        H -->|"Unixソケット"| W
        W <-->|"保存と参照"| D
    end
    C -->|"ローカルネットワーク上のSSH"| H
    classDef client fill:#F8F9FB,color:#244E95,stroke:#244E95
    classDef service fill:#F8FAFC,color:#406783,stroke:#406783
    classDef data fill:#FBFAF8,color:#956B24,stroke:#956B24
    class B,C client
    class H,W,R,E service
    class D data
```

Windowsの接続先はSE100のSSHサーバーです。そこから `/run/jt-se100-workspace/jt.sock` を通じてJTに届きます。systemdはJTサービスに `PrivateNetwork=yes` を適用し、起動時にJTから見えるインターフェースが `lo` だけであることを確認します。モデルと依存パッケージを事前に用意すれば、運用時に必要な通信はWindowsとSE100の間で完結します。[Windows接続](Open-SE100-JT.cmd) · [サービス定義](install-se100-service.sh) · [起動処理](launch-workspace.sh)

## 原本をどう読むか

| 資料と取り込み上限（1ファイル） | SE100での処理 | 照合先 |
| --- | --- | --- |
| UTF-8のTXT、1 MiB | 原文を行に分ける | 原本の行 |
| 文字を選択できるPDF、1〜100ページ・5 MiB | pypdfでページの文字を抽出する。スキャンだけのページはPNG・JPEGとして取り込める | ページ |
| PNG・JPEG、2 MiB・1,600万画素 | Tesseractで日本語・英語の文字を認識する。視覚言語モデルを配置した場合はQwen2.5-VLが図や強調箇所の説明を補う | 原画像 |
| 映像付きMP4、60秒・10 MiB | FFmpegで画面と音声を取り出す。画面の文字はOCR、発話はWhisperで読み取る | 原動画の開始・終了秒 |

録画では3秒ごとの画面に加え、毎秒4回の変化検出から最大12画面を追加します。視覚言語モデルによる説明は最大3画面です。短い例外表示を拾える設計で、記録した時刻から原映像を再生して確かめられます。案件の読み取り1回の上限は根拠11,000文字・220箇所です。[入力形式](app/adapters/evidence.py) · [画面抽出・OCR・音声認識](app/adapters/local_media.py) · [推論と根拠の上限](app/adapters/local_ov.py)

## 承認から判定まで

1. **候補を作る。** 項目名と値を原文から直接取り出せる場合は、その記載を使います。言語モデルを使う処理では、OpenVINO GenAIのQwen2.5-7B-Instruct INT4がCPU上で構造化された候補を返します。JTは出力形式を検査し、原本の版と参照位置を照合します。視覚言語モデルが生成した説明は画像の解釈として扱います。[読み取り](app/adapters/local_ov.py) · [根拠の照合](app/adapters/source_locations.py)
2. **案件情報と条件を人が確定する。** 1案件で照合できる原本は10ファイルまでです。案件の値が食い違えば担当者が原本を照合します。手順書と録画で同じ条件への対応が食い違う場合は自動の条件案作成を止め、採用する条件を人が選びます。責任者の承認は対象の提案と資料の版に結び付きます。[案件の確定](app/case_intake.py) · [承認](app/responsible_approval.py) · [資料間の矛盾を扱う検証](verify-source-conflict.py)
3. **承認済みの版を適用する。** エンジンは確認済みの値と開始時点の状態を使い、承認済みの条件を優先順に評価します。評価中の優先度で必要な値が不明、または該当する処理先が競合すれば保留します。判定には適用したルールと根拠を記録します。この段階のモデル呼び出しは0回です。[承認済み条件の実行](app/approved_execution.py) · [条件評価](app/core/models.py)

## 保存と比較

既定の保存先は `~/.local/share/jt-se100-workspace/` です。原本は `blobs/` に、業務の版、入力途中の案件、承認・判定の記録は `state.json` に保存します。状態更新はファイルロックとアトミックな置換を使います。過去の判定は当時の原本を参照し、現行資料を差し替えた際は新しい版で再承認します。[保存処理](app/storage/repository.py) · [案件の保存・再開](app/case_read_jobs.py) · [資料差し替えの検証](verify-source-revision.py)

承認前後の比較では、案件、入力データ、実行条件、参照した資料の版の整合性を確認します。「Samの保留の理由は」「Samの申請額はいくらですか？」は保存記録から直接答えられます。実機での応答時間はそれぞれ94ミリ秒、91ミリ秒でした。これは比較画面へのサービス応答の実測値で、新しい原本をモデルが読むときの時間は別です。[比較条件](app/comparison.py) · [質問への応答](app/comparison_answer.py) · [検証結果](VERIFICATION_ja.md)
