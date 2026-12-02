#!/usr/bin/env bash
# Preserve the original v1.0.105 invocation.
set -euo pipefail
exec bash "$(dirname -- "${BASH_SOURCE[0]}")/deploy_help.sh" 1.0.105 "$@"
