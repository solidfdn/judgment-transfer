# Judgment Transfer SE100版 1.0.98-se100.20 のアプリ一式

OpenVINOを準備済みのSE100に、現行版のアプリを新しいディレクトリへ一度で配置できます。GitHubにはアプリ、起動用スクリプト、検証用の合成資料があります。依存パッケージのホイールは準備環境で取得します。

## 事前に確認する

Ubuntu 24.04の x86_64 版、Python 3.12、OpenVINO GenAI 対応のPython環境、Qwen2.5-7Bの機内モデルを用意します。起動スクリプトは既定で `~/jt-se100-venv` と `~/jt-se100-models/qwen25-7b` を参照します。画像・録画には日本語・英語のTesseract、FFmpeg、録画音声用のWhisperモデルを使います。画像内容を補助する視覚モデルは任意です。

既にこれらを配置したSE100では、アプリの配置・起動・機内推論は外部通信なしで行えます。初回に画像・録画の依存関係を準備する場合は、管理された接続環境で同梱の `prepare-se100-media.sh` を明示的に実行します。このスクリプトは必要に応じてUbuntuのパッケージ取得とモデルのダウンロードを行います。OpenVINO本体、モデル、OSパッケージの配布物は別途用意します。

## 新しい場所へアプリを配置する

インターネットに接続できるUbuntu 24.04 x86-64の準備環境で、Python 3.12を使ってホイールを用意します。ソースとホイールをSE100に転送します。

```bash
python3.12 -m pip download --only-binary=:all: -r requirements-se100-workspace.lock -d wheels
```

SE100で、このソースディレクトリから次を実行します。

```bash
sha256sum --check --strict PACKAGE.sha256
bash install-se100-application.sh
installed="$HOME/jt-se100-workspace-$(<VERSION)"
install -d -m 700 "$installed/wheels"
cp -- wheels/*.whl "$installed/wheels/"
```

配置先は `~/jt-se100-workspace-1.0.98-se100.20` です。同じ場所が既に存在する場合は処理を中止します。起動サービスと業務データは配置操作の対象外です。稼働中の `.18`・`.19` を更新するときは、このソースディレクトリで `JT_SE100_INSTALL_DIR=/実際の配置先 bash apply-se100-update.sh` を実行します。更新の前に作業を終え、バックアップを取ってください。

## 交換機で起動する

以下は、標準の業務サービスが存在しない交換機で、導入時のLinuxユーザーで実行する場合の手順です。既存サービスが稼働中のSE100では、次節の別ソケットで試験します。

```bash
app="$HOME/jt-se100-workspace-1.0.98-se100.20"
sudo systemd-run --unit=jt-se100-workspace --collect \
  --property=PrivateNetwork=yes --property=RuntimeDirectory=jt-se100-workspace \
  --property=RuntimeDirectoryMode=0700 --uid="$(id -un)" \
  /usr/bin/bash "$app/launch-workspace.sh"
curl -fsS --unix-socket /run/jt-se100-workspace/jt.sock http://localhost/api/v1/health
curl -fsS --unix-socket /run/jt-se100-workspace/jt.sock http://localhost/api/v1/readiness
bash "$app/verify-se100.sh"
```

起動直後は依存関係の確認が終わってから検証を実行します。Windowsでは [接続設定](README_ja.md#導入する)を済ませて `Open-SE100-JT.cmd` を実行し、PowerShellを開いたまま [JT](http://localhost:8090/?lang=ja) を開きます。IPとユーザー名は実機に合わせます。SE100を再起動したら同じ起動コマンドを実行します。

## 既存環境と別に動作確認する

```bash
app="$HOME/jt-se100-workspace-1.0.98-se100.20"
data="$(mktemp -d "$HOME/.jt-se100-acceptance.XXXXXX")"
sudo systemd-run --unit=jt-se100-acceptance --collect \
  --property=PrivateNetwork=yes --property=RuntimeDirectory=jt-se100-acceptance \
  --property=RuntimeDirectoryMode=0700 --uid="$(id -un)" --setenv=JT_DATA="$data" \
  /usr/bin/bash "$app/launch-workspace.sh" /run/jt-se100-acceptance/jt.sock
JT_SE100_VERIFY_SOCKET=/run/jt-se100-acceptance/jt.sock bash "$app/verify-se100.sh"
```

検証中に入力したデータは `$data` に保存されます。終了時は `sudo systemctl stop jt-se100-acceptance` を実行します。標準のサービスと業務データは引き続き利用できます。

本番データを交換機に移す場合は、現機の `~/.local/share/jt-se100-workspace` 全体を、サービス停止中にバックアップしてください。同梱の `README-SE100-Workspace-JA.md` にバックアップとハッシュ確認の手順があります。交換機では停止中に別ディレクトリへ復元し、既存データを退避してから保存先を切り替えます。復元後は同じブラウザで業務一覧、承認履歴、新規案件の判定、原本を照合します。

## 自動起動とWindowsの接続

SE100の再起動に合わせてJTを起動する場合は、現在利用しているJTの配置先で `bash install-se100-service.sh` を実行します。処理中にサービスが一度再起動します。画面を開くときは、Windowsで `Open-SE100-JT.cmd` を実行し、接続ウィンドウを開いたままにします。

SE100のIPが変わった場合は、WindowsのPowerShellで `$env:JT_SE100_HOST = "新しいIPアドレス"` を設定し、同じPowerShellから `.\Open-SE100-JT.cmd` を実行します。Windows側のURLは常に `http://localhost:8090` です。
