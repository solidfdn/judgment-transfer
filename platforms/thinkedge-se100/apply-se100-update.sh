#!/usr/bin/env bash
set -euo pipefail
umask 077
cd "$(dirname "$0")"
sha256sum --check --strict --status PACKAGE.sha256
exec python3 install-demo-update.py
