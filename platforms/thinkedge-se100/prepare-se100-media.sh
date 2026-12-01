#!/usr/bin/env bash
set -euo pipefail
python="${JT_EDGE_PYTHON:-$HOME/jt-se100-venv/bin/python}"
hf="$(dirname "$python")/hf"
whisper="${JT_OV_WHISPER_DIR:-$HOME/jt-se100-models/whisper-small-int8-ov}"
vision="${JT_OV_VISION_DIR:-$HOME/jt-se100-models/qwen25-vl-media}"
here="$(cd "$(dirname "$0")" && pwd)"
cd "$here"
sha256sum --check --status PACKAGE.sha256
if [[ ! -x "$hf" || ! -x "$python" ]]; then
    printf '%s\n' '使用中のSE100用PythonとHugging Faceのダウンロードコマンドを確認してください。' >&2
    exit 1
fi
if ! command -v ffmpeg >/dev/null || ! command -v ffprobe >/dev/null || ! command -v tesseract >/dev/null ||
    ! tesseract --list-langs 2>/dev/null | grep -qx jpn || ! tesseract --list-langs 2>/dev/null | grep -qx eng; then
    sudo apt-get update
    sudo apt-get install -y --no-install-recommends ffmpeg tesseract-ocr tesseract-ocr-jpn tesseract-ocr-eng
fi
"$hf" download OpenVINO/whisper-small-int8-ov --revision 5b831719e093f86e1970be663e524fe001489f9b --local-dir "$whisper"
"$hf" download OpenVINO/Qwen2.5-VL-7B-Instruct-int4-ov --revision 48494b1aceaf169fc276b912baa876aa0e43e535 --local-dir "$vision"
"$python" -c 'import numpy, openvino, openvino_genai; assert hasattr(openvino_genai,"WhisperPipeline") and hasattr(openvino_genai,"VLMPipeline")'
