#!/usr/bin/env bash
set -euo pipefail
umask 077
package="$(cd "$(dirname "$0")" && pwd)"
install="${JT_SE100_INSTALL_DIR:-}"
if [[ -z "$install" ]]; then
    if [[ -f "$package/launch-workspace.sh" && -f "$package/app/main.py" && -f "$package/app/comparison_questions.py" ]]; then
        install="$package"
    else
        install="$HOME/jt-se100-workspace-1.0.98-se100.1"
    fi
fi
python="${JT_EDGE_PYTHON:-$HOME/jt-se100-venv/bin/python}"
model="${JT_OV_MODEL_DIR:-$HOME/jt-se100-models/qwen25-7b}"
sock="${JT_SE100_VERIFY_SOCKET:-/run/jt-se100-workspace/jt.sock}"
version="$(<"$package/VERSION")"
expected_hash="$(<"$package/CODE_HASH")"

if [[ ! -r "$install/app/comparison_questions.py" ]]; then
    printf 'FAIL JT application modules are missing from %s/app. Set JT_SE100_INSTALL_DIR to the installation directory.\n' "$install" >&2
    exit 1
fi
install="$(cd "$install" && pwd -P)"
[[ -r "$install/CODE_HASH" && "$(<"$install/CODE_HASH")" == "$expected_hash" ]] || { printf '%s\n' 'FAIL Installed code fingerprint.' >&2; exit 1; }
curl --fail --silent --show-error --max-time 10 --unix-socket "$sock" http://localhost/api/v1/health |
    "$python" -c 'import json,sys; d=json.load(sys.stdin); status=(d.get("status"),d.get("mode"),d.get("package_version"),d.get("code_hash")); wanted=("ok","LOCAL_OV",sys.argv[1],sys.argv[2]); sys.exit(0 if status==wanted else "FAIL Unexpected service health: "+repr(status[:3]))' "$version" "$expected_hash"
printf 'PASS Running service: %s (LOCAL_OV)\n' "$version"
curl --fail --silent --show-error --max-time 10 --unix-socket "$sock" http://localhost/api/v1/readiness |
    "$python" -c 'import json,sys; d=json.load(sys.stdin); caps=d.get("capabilities",{}); sys.exit(0 if d.get("status")=="ready" and all(caps.get(name) is True for name in ("text","image","video")) else "FAIL Readiness checks: "+repr(d))'
printf '%s\n' 'PASS Storage and local media readiness'
JT_SE100_VERIFY_SOCKET="$sock" "$python" "$package/verify-serving-comparison.py"

work="$(mktemp -d "${TMPDIR:-/tmp}/jt-se100-verify.XXXXXX")"
trap 'rm -rf -- "$work"' EXIT
cd "$work"
export JT_MODE=LOCAL_OV JT_STORE=local JT_BUCKET='' JT_OV_MODEL_DIR="$model"
export PYTHONOPTIMIZE=0 JT_CODE_HASH="$expected_hash" PYTHONPATH="$install/app"
JT_DATA="$work/comparison-reasons" "$python" "$package/deny-network.py" "$python" "$package/verify-comparison-reasons.py"
JT_DATA="$work/comparison-fields" "$python" "$package/deny-network.py" "$python" "$package/verify-comparison-fields.py"
JT_DATA="$work/comparison-retry" "$python" "$package/deny-network.py" "$python" "$package/verify-comparison-retry.py"
JT_DATA="$work/case-read-recovery" "$python" "$package/deny-network.py" "$python" "$package/verify-case-read-recovery.py"
JT_DATA="$work/case-reads" "$python" "$package/deny-network.py" "$python" "$package/verify-case-reads.py"
JT_DATA="$work/exhibition" "$python" "$package/deny-network.py" "$python" "$package/verify-exhibition.py"
JT_DATA="$work/starter" "$python" "$package/deny-network.py" "$python" "$package/verify-starter-decisions.py"
JT_DATA="$work/narrative-fields" "$python" "$package/deny-network.py" "$python" "$package/verify-narrative-fields.py"
JT_DATA="$work/starter-workflow" "$python" "$package/deny-network.py" "$python" "$package/verify-starter-workflow.py"
JT_DATA="$work/receiving" "$python" "$package/deny-network.py" "$python" "$package/verify-receiving.py"
JT_DATA="$work/equipment" "$python" "$package/deny-network.py" "$python" "$package/verify-equipment-workflow.py"
JT_DATA="$work/conflict" "$python" "$package/deny-network.py" "$python" "$package/verify-source-conflict.py"
JT_DATA="$work/revision" "$python" "$package/deny-network.py" "$python" "$package/verify-source-revision.py"
printf '%s\n' 'SE100_JT_VERIFY=PASS'
