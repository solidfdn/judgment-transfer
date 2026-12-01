# Judgment Transfer Lenovo ThinkEdge SE100版

[English](README.md) · [アーキテクチャ図](ARCHITECTURE.md) · [実機・配布前の検証結果](VERIFICATION.md) · [アプリケーションソース](app/)

**`1.0.98-se100.20`** · Lenovo ThinkEdge SE100 · Ubuntu Server 24.04 LTS（x86-64） · Python 3.12

Judgment Transfer（JT）は、手順書、録画、担当者の説明から判断条件を整理し、責任者が承認した条件を案件に適用する仕組みです。ThinkEdge SE100版ではOpenVINOが資料を機内で読み取ります。担当者が原本を照合し、承認した条件で同じ案件を比較すると、どの判断が変わったかを確認できます。

- **資料の機内処理**　OpenVINO GenAIとQwen2.5-7B-Instructで文書を読み取ります。画像と録画中の文字はTesseract、録画の映像と音声の取り出しはFFmpeg、音声の文字起こしはWhisperを使います。
- **複数原本の照合と再開**　1案件に原本を5点まで登録できます。記載が食い違う場合は双方の原本を示します。`.20` では、案件名と照合中の入力をSE100に保存し、ブラウザを開き直して作業を続けられます。
- **承認と判定履歴**　承認済みの条件を確認済みの案件情報に適用します。検証に含めなかった案件の原本も取得でき、過去の判定からは当時の版の原本を参照できます。

作業データはSE100に保存します。JTのサービスはsystemdでネットワークを分離し、Unixソケットで待ち受けます。Windowsからは `127.0.0.1:8090` に限定したSSHトンネル経由で接続します。

## `.20` の操作画面

**承認前後の比較**　同じ経費申請4件を比べると、担当者の説明を承認した後にサムさんの申請が書類確認を終え、上長の確認へ進みます。

![経費申請4件で、承認前後の判定を並べた.20の画面](screenshots/approved-comparison-ja.jpg)

**原本の照合と入力再開**　保存した案件名と確認中の値が復元されます。受付までの時間が食い違う項目は、記載が異なる両方の原本を参照できます。

![.20の案件画面で保存済みの入力を再開し、値が食い違う原本を確認](screenshots/case-review-resumed-ja.jpg)

画像は、配布版 `.20` をローカルの開発環境で起動し、検証用データで撮影しました。[SE100実機の確認結果](VERIFICATION.md#physical-device)

## 導入する

Python 3.12、OpenVINO GenAI、Qwen2.5-7B-InstructのINT4 OpenVINOモデルを用意します。検証で使用した版と、依存パッケージをオフライン導入する手順は[英語の導入ガイド](README.md#set-up-the-se100)にあります。新規配置、既存の `.18`・`.19` からの更新、起動と復旧は[インストールガイド](README-SE100-Application-JA.md)を参照してください。

Windows PowerShellで接続先とSSHユーザーを設定し、`Open-SE100-JT.cmd` を実行します。利用中は接続ウィンドウを開いておきます。

```powershell
$env:JT_SE100_HOST = 'se100-hostname-or-ip'
$env:JT_SE100_USER = 'your-ssh-user'
.\Open-SE100-JT.cmd
```

[WindowsでJTを開く](http://localhost:8090/?lang=ja) · [業務登録・判定・バックアップの操作ガイド](README-SE100-Workspace-JA.md)

## 検証する

SE100の配置先で `bash verify-se100.sh` を実行します。稼働中の版と資料の読み取り機能を確認し、検証専用データで原本照合、承認、比較、原本参照を確かめます。[実機・配布前の検証結果と識別値](VERIFICATION.md)
