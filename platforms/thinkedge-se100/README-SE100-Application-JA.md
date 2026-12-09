# SE100への導入と更新

[English](README-SE100-Application-EN.md) · [日本語トップ](README_ja.md) · [操作・バックアップ](README-SE100-Workspace-JA.md)

対象は `1.0.98-se100.40` です。新規導入では、下記の依存物を準備します。稼働中の `.39` は「既存環境の更新」から進めます。SE100のサービスを所有する一般ユーザーのBashで、ソースの `platforms/thinkedge-se100` ディレクトリから実行します。

## 新規導入の準備

SE100はUbuntu Server 24.04 LTS（x86-64）、Python 3.12と `python3.12-venv`、systemd、curl、OpenSSH Serverを使用します。検証スクリプトには `libseccomp.so.2` も必要です。外部回線のないSE100には、これらと下表のOSパッケージを事前に導入してください。

| 用途 | 準備するもの |
| --- | --- |
| テキスト推論 | OpenVINO GenAI `2026.4.1.0`、Qwen2.5-7B-Instruct INT4のOpenVINOモデル。CPUで実行 |
| 画像 | Tesseractと日本語・英語の言語データ（`tesseract-ocr`、`tesseract-ocr-jpn`、`tesseract-ocr-eng`） |
| MP4 | 画像用の一式、FFmpegとffprobe（`ffmpeg`）、OpenVINO版Whisper Small INT8 |
| 日本語・英語の音声入力 | Whisper BaseのモデルとPython 3.12用の音声処理ライブラリ |
| 画像・映像の補助説明 | 任意のQwen2.5-VL-7B-Instruct INT4。機内で画像の内容を説明する機能に使用 |

**外部回線を使える準備機**で、同じOS・CPUアーキテクチャ・Python版を使って次を実行します。ホイール（Pythonパッケージの配布ファイル）とモデルはGitHubのソースとは別に用意します。

```bash
prep="$(mktemp -d)"
python3.12 -m venv "$prep/venv"
"$prep/venv/bin/python" -m pip install huggingface_hub
"$prep/venv/bin/python" -m pip download --only-binary=:all: -d wheels \
  -r requirements-se100-workspace.lock 'openvino-genai==2026.4.1.0'
"$prep/venv/bin/hf" download OpenVINO/Qwen2.5-7B-Instruct-int4-ov \
  --revision 51f38f02586876c08ca2a604224da20ea61685b8 --local-dir models/qwen25-7b
"$prep/venv/bin/hf" download OpenVINO/whisper-small-int8-ov \
  --revision 5b831719e093f86e1970be663e524fe001489f9b --local-dir models/whisper-small-int8-ov
```

補助説明も使う場合は、同じ準備機で次を実行します。

```bash
"$prep/venv/bin/hf" download OpenVINO/Qwen2.5-VL-7B-Instruct-int4-ov \
  --revision 48494b1aceaf169fc276b912baa876aa0e43e535 --local-dir models/qwen25-vl-media
```

音声入力を使う場合は、同じ準備機でWhisper Baseと配布版のライブラリを用意します。準備スクリプトが `APP.sha256` に記録されたファイルを照合します。

```bash
"$prep/venv/bin/python" -m pip download --no-deps --only-binary=:all: --require-hashes \
  -r requirements-se100-voice.lock -d "$prep/voice-wheels"
"$prep/venv/bin/hf" download ggerganov/whisper.cpp ggml-base.bin --local-dir "$prep/whisper"
python3.12 prepare-se100-voice.py "$prep/whisper/ggml-base.bin" "$prep/voice-wheels"
```

ソースディレクトリを `wheels/`・`models/` と、準備した場合は `voice/` ごとSE100へ転送します。オンラインでSE100自体を準備する場合は、OpenVINO環境と `hf` の導入後、[メディア準備スクリプト](prepare-se100-media.sh)でOSのメディアツールとWhisper・視覚モデルを取得できます。

## 新規配置と初回起動

**SE100側**で、準備したソースディレクトリから実行します。下記は標準配置の新規環境用です。既設のモデルと仮想環境がある場合は、それらを利用できます。

```bash
(
  set -eu
  sha256sum --check --strict --status PACKAGE.sha256
  python3.12 -m venv "$HOME/jt-se100-venv"
  "$HOME/jt-se100-venv/bin/python" -m pip install --no-index --find-links wheels 'openvino-genai==2026.4.1.0'
  install -d -m 700 "$HOME/jt-se100-models"
  cp -a -- models/. "$HOME/jt-se100-models/"
  bash install-se100-application.sh
  app="$HOME/jt-se100-workspace-$(<VERSION)"
  install -d -m 700 "$app/wheels"
  cp -- wheels/*.whl "$app/wheels/"
  bash "$app/install-se100-service.sh"
)
```

`SE100_JT_AUTOSTART=PASS` は、サービスがOS起動時に有効で、稼働中の版とコード識別値が一致したことを示します。アプリの新規配置は同名ディレクトリが存在すると停止します。業務データは別の `~/.local/share/jt-se100-workspace` に保存します。

標準外の場所を使う場合は、systemdのサービス用ドロップインに `[Service]` と `Environment="JT_OV_MODEL_DIR=/絶対パス"` などを設定します。Pythonは `JT_EDGE_PYTHON`、業務データは `JT_DATA`、音声・視覚モデルは `JT_OV_WHISPER_DIR`・`JT_OV_VISION_DIR` です。初回起動前に用意し、設定変更後は `sudo systemctl daemon-reload` とサービスの再起動を行います。ログインシェルでの `export` はシステムサービスに引き継がれません。検証スクリプトを実行するシェルにも、対応するパスを設定します。

## 稼働と機能を確かめる

インストール先で実行します。最初のテストは起動中のサービスに、経費の保存済み比較について2つの質問を送ります。全体検証はメディアも準備してから実行します。稼働中のサービスの確認後、個別の検証には一時データを使います。

```bash
curl -fsS --unix-socket /run/jt-se100-workspace/jt.sock http://localhost/api/v1/readiness
python3 verify-serving-comparison.py
bash verify-se100.sh
```

それぞれの成功表示は `SE100_LIVE_COMPARISON=PASS` と `SE100_JT_VERIFY=PASS` です。起動に失敗した場合は `journalctl -u jt-se100-workspace -n 50 --no-pager` で、モデル、ホイール、保存先のどこで停止したかを確認できます。

## 既存環境の更新

稼働中の `.39` から更新できます。作業を保存し、[バックアップ](README-SE100-Workspace-JA.md#backup)を取ってサービスを再開します。SE100で `systemctl show jt-se100-workspace -p ExecStart --no-pager` を実行し、表示された `launch-workspace.sh` の親ディレクトリを控えます。

**新しく取得したソースディレクトリ**に移動し、下記の `existing` を上で調べた実際の配置先に置き換えます。更新前のディレクトリ名は、現在の版番号と異なることがあります。

```bash
(
  set -eu
  existing="/absolute/path/to/existing-installation"
  test -f "$existing/launch-workspace.sh"
  JT_SE100_INSTALL_DIR="$existing" bash apply-se100-update.sh
)
```

更新処理は配布ファイルと稼働中の版を照合し、差し替え後にサービスを再起動します。機内AI、音声入力、ヘルプ、4件の判定が通ると `SE100_JT_UPDATE=PASS` を表示します。検証に失敗した場合は更新前のファイルとサービスを復元します。再実行時は配置済みの版を検証します。

## 既存サービスと並べて試験する

下記は、自動起動を設定せず**新しい場所へ配置した**アプリを、別のソケットと一時データで検証する例です。新規配置の手順で `install-se100-service.sh` を実行する直前まで準備します。

```bash
app="$HOME/jt-se100-workspace-1.0.98-se100.40"
data="$(mktemp -d "$HOME/.jt-se100-acceptance.XXXXXX")"
sock=/run/jt-se100-acceptance/jt.sock
sudo systemd-run --unit=jt-se100-acceptance --collect --uid="$(id -un)" \
  --property=PrivateNetwork=yes --property=RuntimeDirectory=jt-se100-acceptance \
  --property=RuntimeDirectoryMode=0700 --setenv=JT_DATA="$data" \
  /usr/bin/bash "$app/launch-workspace.sh" "$sock"
curl --retry 30 --retry-all-errors --retry-delay 1 --max-time 2 -fsS \
  --unix-socket "$sock" http://localhost/api/v1/readiness &&
  JT_SE100_VERIFY_SOCKET="$sock" bash "$app/verify-se100.sh"
sudo systemctl stop jt-se100-acceptance
```

一時サービスと標準サービスは標準配置のPython環境とモデルを共用します。推論を並行するとCPUとメモリも共用します。Windows接続、バックアップ、交換機への復元は[操作ガイド](README-SE100-Workspace-JA.md)にあります。
