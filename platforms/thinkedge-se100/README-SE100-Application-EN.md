# Install and update JT on the SE100

[日本語](README-SE100-Application-JA.md) · [English overview](README_en.md) · [Workspace and backup](README-SE100-Workspace-EN.md)

These instructions cover `1.0.98-se100.40`. Prepare the dependencies below for a new installation. For a running `.39` installation, start at “Update an existing installation”. Run the commands in Bash as the account that owns the service, from the source directory `platforms/thinkedge-se100`.

## Prepare a new installation

The SE100 uses Ubuntu Server 24.04 LTS (x86-64), Python 3.12 with `python3.12-venv`, systemd, curl and OpenSSH Server. The acceptance suite also needs `libseccomp.so.2`. For an offline SE100, provision these and the system packages in the table before disconnecting.

| Capability | Dependencies |
| --- | --- |
| Text inference | OpenVINO GenAI `2026.4.1.0` and the Qwen2.5-7B-Instruct INT4 OpenVINO model, running on CPU |
| Images | Tesseract with Japanese and English language data (`tesseract-ocr`, `tesseract-ocr-jpn`, `tesseract-ocr-eng`) |
| MP4 | Image dependencies, FFmpeg and ffprobe (`ffmpeg`), and the Whisper Small INT8 OpenVINO model |
| Japanese and English dictation | Whisper Base and the Python 3.12 voice runtime |
| Optional visual descriptions | Qwen2.5-VL-7B-Instruct INT4 for local descriptions of images and selected video frames |

**On a connected staging machine**, use the same OS, CPU architecture and Python version as the target. Prepare the Python wheels and model directories separately from the GitHub source.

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

For optional visual descriptions, also run the following on the staging machine.

```bash
"$prep/venv/bin/hf" download OpenVINO/Qwen2.5-VL-7B-Instruct-int4-ov \
  --revision 48494b1aceaf169fc276b912baa876aa0e43e535 --local-dir models/qwen25-vl-media
```

For dictation, prepare the Whisper Base model and the pinned voice wheels on the same staging machine. The preparation script checks each required file against `APP.sha256`.

```bash
"$prep/venv/bin/python" -m pip download --no-deps --only-binary=:all: --require-hashes \
  -r requirements-se100-voice.lock -d "$prep/voice-wheels"
"$prep/venv/bin/hf" download ggerganov/whisper.cpp ggml-base.bin --local-dir "$prep/whisper"
python3.12 prepare-se100-voice.py "$prep/whisper/ggml-base.bin" "$prep/voice-wheels"
```

Transfer the source directory, including `wheels/`, `models/` and any prepared `voice/` files, to the SE100. On a connected SE100, the [media preparation script](prepare-se100-media.sh) can install the system media tools and download the OpenVINO Whisper and visual models once the OpenVINO environment and `hf` are available.

## Install and start the service

**On the SE100**, run this in the transferred source directory. The example assumes a new installation using the default paths. An SE100 already provisioned with the matching virtual environment and models can reuse them.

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

`SE100_JT_AUTOSTART=PASS` means systemd has enabled the service at boot and the running version and code identifier match. Application installation stops if its destination already exists. Workspace data is stored separately in `~/.local/share/jt-se100-workspace`.

For custom paths, set values such as `Environment="JT_OV_MODEL_DIR=/absolute/path"` in the `[Service]` section of a systemd service drop-in. The other settings are `JT_EDGE_PYTHON` for Python, `JT_DATA` for workspace data, and `JT_OV_WHISPER_DIR` and `JT_OV_VISION_DIR` for the speech and visual models. Prepare the drop-in before the first start. After subsequent changes, run `sudo systemctl daemon-reload` and restart the service. An interactive shell's exports do not configure a system service. Also set matching paths in the shell when running verification scripts.

## Check the running edition

Run these commands in the installed directory. The first test sends two questions about the saved expense comparison to the running service. Run the full suite after provisioning the media tools and models. It checks the running service, then runs individual acceptance scenarios with temporary data.

```bash
curl -fsS --unix-socket /run/jt-se100-workspace/jt.sock http://localhost/api/v1/readiness
python3 verify-serving-comparison.py
bash verify-se100.sh
```

The two success markers are `SE100_LIVE_COMPARISON=PASS` and `SE100_JT_VERIFY=PASS`. On startup failure, use `journalctl -u jt-se100-workspace -n 50 --no-pager` to see whether the launcher stopped at the model files, wheel installation or storage.

## Update an existing installation

A running `.39` installation can update directly. Save open work, take a [backup](README-SE100-Workspace-EN.md#backup), and bring the service back up. On the SE100, run `systemctl show jt-se100-workspace -p ExecStart --no-pager` and identify the directory containing the displayed `launch-workspace.sh`.

Change to the **newly downloaded source directory**. Replace `existing` with the installed directory you just identified. Its name may still refer to the original installation version.

```bash
(
  set -eu
  existing="/absolute/path/to/existing-installation"
  test -f "$existing/launch-workspace.sh"
  JT_SE100_INSTALL_DIR="$existing" bash apply-se100-update.sh
)
```

The updater checks the source and running version, replaces the listed files and restarts the service. `SE100_JT_UPDATE=PASS` follows the checks for local inference, dictation, Help and four travel decisions. A failed check restores the previous files and restarts the previous service. Running the updater again verifies the installed version.

## Test alongside an existing service

Install the new application in a separate directory and stop before the `install-se100-service.sh` step. The following procedure runs a separate test service with its own socket and temporary workspace data.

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

The test service and the standard service use the same default Python environment and model files. If inference runs concurrently, they share CPU and memory. The [workspace guide](README-SE100-Workspace-EN.md) covers Windows access, backups and recovery on a replacement device.
