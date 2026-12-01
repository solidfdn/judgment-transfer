#!/usr/bin/env bash
# From a feature checkout: bash tools/preview_help_cloud_shell.sh [--check]
# A temporary local JT instance, accessible through Cloud Shell Web Preview.
set -euo pipefail
umask 077

case "${1:-}" in
  ""|--check) ;;
  *) echo 'Usage: bash tools/preview_help_cloud_shell.sh [--check]' >&2; exit 2 ;;
esac
if (( $# > 1 )); then exit 2; fi
repo=$(git -C "$(dirname "$0")" rev-parse --show-toplevel)
commit=$(git -C "$repo" rev-parse --verify 'HEAD^{commit}')
preview=$(mktemp -d)
trap 'rm -rf -- "$preview"' EXIT
mkdir "$preview/source" "$preview/data" "$preview/home"
git -C "$repo" archive "$commit" | tar -x -C "$preview/source"
cd "$preview/source"
echo "Checking JT checkout $commit"
bash jt verify

python="$repo/.venv/bin/python"
if [[ ! -x "$python" ]]; then
  bootstrap=$(command -v python3.12 || command -v python3)
  "$bootstrap" -c 'import sys; sys.exit(0 if sys.version_info[:2] == (3, 12) else "Install Python 3.12 to run the JT preview.")'
  "$bootstrap" -m venv "$preview/venv"
  python="$preview/venv/bin/python"
  "$python" -m pip --disable-pip-version-check install -r requirements.lock
fi

# Only the preview URL and local paths enter the server process. In particular
# a Cloud Shell user's LIVE settings, session secrets and ADC stay outside.
cd app
env -i PATH="$PATH" HOME="$preview/home" LANG=C.UTF-8 PYTHONDONTWRITEBYTECODE=1 \
  JT_MODE=MOCK JT_STORE=local JT_DATA="$preview/data" WEB_HOST="${WEB_HOST:-}" \
  "$python" -u - "${1:-}" <<'PY'
import json
import os
import sys
from pathlib import Path
from threading import Thread
from urllib.parse import urlencode
from urllib.request import urlopen

from werkzeug.serving import make_server

manifest = json.loads(Path("../package-manifest.json").read_text())
os.environ["JT_CODE_HASH"] = manifest["code_hash"]
from main import app

check_only = sys.argv[1] == "--check"
web_host = os.environ.get("WEB_HOST")
bind_host = "0.0.0.0" if web_host and not check_only else "127.0.0.1"
with make_server(bind_host, 0 if check_only else 8080, app, threaded=True) as server:
    base = f"http://127.0.0.1:{server.server_port}"
    runner = Thread(target=server.serve_forever, daemon=True)
    runner.start()

    def fetch(path):
        with urlopen(base + path, timeout=10) as response:
            return response.read().decode("utf-8")

    try:
        health = json.loads(fetch("/api/v1/health"))
        if (health["package_version"], health["code_hash"], health["mode"]) != (
            manifest["app_version"], manifest["code_hash"], "MOCK"
        ):
            raise RuntimeError("Preview health differs from the verified checkout")
        catalog = json.loads(Path("fixtures/help_catalog.json").read_text())
        entry = next(item for item in catalog["entries"] if item["id"] == "Q01")
        support_case = {"family": "support", "verified": "yes", "interrupted": "yes",
                        "affected_users": "19", "time_critical": "yes",
                        "hours_to_deadline": "120m", "workaround": "no"}
        for lang in ("en", "ja"):
            page = fetch("/help/?lang=" + lang)
            params = urlencode({"lang": lang, "q": entry[lang]["question"]})
            result = json.loads(fetch("/api/v1/help/answer?" + params))
            if (f'lang="{lang}"' not in page or 'id="ask-form"' not in page or
                result["status"] != "answered" or result["revision"] != catalog["revision"] or
                len(result["matches"]) != 1):
                raise RuntimeError(f"{lang}: help page or Q01 verification failed")
            match = result["matches"][0]
            if (match["id"] != entry["id"] or match["answer"] != entry[lang]["answer"] or
                match["source_url"] != entry[lang]["source_url"]):
                raise RuntimeError(f"{lang}: answer or source differs from packaged Q01")
            scenarios = json.loads(fetch("/api/v1/help/scenarios?lang=" + lang))
            if (not any(f["id"] == "support" for f in scenarios["families"]) or
                scenarios["count"] != sum(f["count"] for f in scenarios["families"])):
                raise RuntimeError(f"{lang}: scenario catalog is incomplete")
            query = urlencode({**support_case, "lang": lang})
            simulation = json.loads(fetch("/api/v1/help/scenarios?" + query))
            if (simulation["mode"] != "fixture_simulation" or not simulation["sources"] or
                simulation["before"]["action_id"] != "hold_case" or
                simulation["decision"]["action_id"] != "route_high"):
                raise RuntimeError(f"{lang}: two-hour support scenario differs from its policy")
        print(f'JT {health["package_version"]}: English and Japanese help and scenario checks passed.')
        if not check_only:
            origin = f"https://8080-{web_host}" if web_host else base
            print("Cloud Shell: Web Preview → Preview on port 8080.")
            print(f"日本語 {origin}/help/?lang=ja#ask-jt\nEnglish {origin}/help/?lang=en#ask-jt")
            print("Press Ctrl+C to stop the preview and remove its temporary data.")
            runner.join()
    except KeyboardInterrupt:
        pass
    finally:
        server.shutdown()
PY
