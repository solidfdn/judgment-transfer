#!/usr/bin/env bash
set -euo pipefail
umask 077
cd "$(dirname "$0")"

target="${JT_SE100_INSTALL_DIR:-$HOME/jt-se100-workspace-1.0.98-se100.1}"
unit=jt-se100-workspace.service
socket=/run/jt-se100-workspace/jt.sock
previous_version=1.0.98-se100.18
previous_hash=c3c48bd45204bde18ee9fa80311da0e2b03127470b699282fbd61c51269e16ca
intermediate_version=1.0.98-se100.19
intermediate_hash=2ee9bcd8edde805df09cd94e210f26f67621da1996496e79195791a405845526
new_version=1.0.98-se100.20
files=(CODE_HASH Open-SE100-JT.cmd README-SE100-Application-JA.md README-SE100-Workspace-JA.md VERSION app/adapters/local_ov.py app/adapters/narrative_fields.py app/case_intake.py app/case_read_jobs.py app/config.py app/main.py app/review_grounding.py app/templates/jt_workspace.html app/web/app.js install-se100-service.sh verify-case-read-recovery.py verify-case-reads.py verify-equipment-workflow.py verify-narrative-fields.py verify-receiving.py verify-se100.sh verify-serving-comparison.py verify-source-conflict.py verify-starter-workflow.py)

if [[ ! -d "$target" ]]; then
    printf 'SE100版のインストール先が見つかりません。%s\n' "$target" >&2
    exit 1
fi
target="$(realpath -- "$target")"

exec 9>>"$target/.jt-update.lock"
if ! flock -n 9; then
    printf '%s\n' '別のJT更新が実行中です。終了後に再実行してください。' >&2
    exit 1
fi

if ! sha256sum --check --status PACKAGE.sha256; then
    printf '%s\n' '更新パッケージの整合性を確認できませんでした。' >&2
    exit 1
fi
new_hash="$(<CODE_HASH)"
if [[ ! -f "$target/CODE_HASH" ]]; then
    printf '%s\n' 'インストール先のバージョンを確認できませんでした。' >&2
    exit 1
fi
current_hash="$(<"$target/CODE_HASH")"
if [[ "$current_hash" != "$previous_hash" && "$current_hash" != "$intermediate_hash" && "$current_hash" != "$new_hash" ]]; then
    printf '%s\n' '更新対象はSE100版 1.0.98-se100.18 または 1.0.98-se100.19 です。' >&2
    exit 1
fi

request() {
    curl --max-time 2 --fail --silent --unix-socket "$socket" "http://localhost/api/v1/$1"
}

check_release() {
    if ! request health |
        python3 -c 'import json,sys; d=json.load(sys.stdin); sys.exit(0 if (d.get("status"),d.get("mode"),d.get("package_version"),d.get("code_hash"))==("ok","LOCAL_OV",sys.argv[1],sys.argv[2]) else 1)' "$1" "$2" 2>/dev/null; then
        return 1
    fi
    if [[ "$1" == "$new_version" ]]; then
        request readiness |
            python3 -c 'import json,sys; d=json.load(sys.stdin); sys.exit(0 if d.get("status")=="ready" and d.get("capabilities",{}).get("text") is True else 1)' 2>/dev/null &&
        request demo/expense |
            python3 -c 'import json,sys; d=json.load(sys.stdin); sys.exit(0 if d.get("archive_origin")=="GOOGLE_CLOUD" else 1)' 2>/dev/null
    else
        request workspaces |
            python3 -c 'import json,sys; sys.exit(0 if isinstance(json.load(sys.stdin).get("workspaces"),list) else 1)' 2>/dev/null
    fi
}

wait_for_release() {
    local attempt
    for attempt in {1..25}; do
        if check_release "$1" "$2"; then
            return 0
        fi
        if (( attempt < 25 )); then
            sleep 1
        fi
    done
    return 1
}

original_version="$previous_version"
if [[ "$current_hash" == "$intermediate_hash" ]]; then
    original_version="$intermediate_version"
fi
if [[ "$current_hash" == "$new_hash" ]]; then
    original_version="$new_version"
    same_files=1
    for file in "${files[@]}"; do
        if ! cmp -s -- "$file" "$target/$file"; then
            same_files=0
            break
        fi
    done
    if (( same_files )) && check_release "$new_version" "$new_hash"; then
        printf 'SE100版 JT %s の起動を確認しました。\n' "$new_version"
        exit 0
    fi
fi

if ! systemctl is-active --quiet "$unit"; then
    printf '%s\n' 'SE100版のサービスを起動してから更新してください。' >&2
    exit 1
fi
sudo -v

backup=
stage=
modified=0
finish() {
    local result="$?"
    local restored=1
    local file
    trap - EXIT
    trap '' INT TERM
    set +e
    if (( result != 0 && modified )); then
        printf '%s\n' '更新を確認できなかったため、更新前のファイルに戻します。' >&2
        for file in "${files[@]}"; do
            if [[ -f "$backup/$file" ]]; then
                if ! mkdir -p -- "$stage/restore/$(dirname "$file")" ||
                   ! cp -p -- "$backup/$file" "$stage/restore/$file" ||
                   ! mv -fT -- "$stage/restore/$file" "$target/$file"; then
                    printf '復元できなかったファイル %s\n' "$file" >&2
                    restored=0
                fi
            elif ! rm -f -- "$target/$file"; then
                printf '削除できなかったファイル %s\n' "$file" >&2
                restored=0
            fi
        done
        if (( restored )) && sudo systemctl restart "$unit" && wait_for_release "$original_version" "$current_hash"; then
            printf '更新前のSE100版 JT %s の起動を確認しました。\n' "$original_version" >&2
        else
            printf '更新前の起動を確認できませんでした。バックアップを保存しました。%s\n' "$backup" >&2
            backup=
        fi
    fi
    if [[ -n "$stage" ]]; then
        rm -rf -- "$stage"
    fi
    if [[ -n "$backup" ]]; then
        rm -rf -- "$backup"
    fi
    exit "$result"
}
trap finish EXIT
trap 'exit 130' INT
trap 'exit 143' TERM

backup="$(mktemp -d "$target/.jt-update-backup.XXXXXX")"
stage="$(mktemp -d "$target/.jt-update-stage.XXXXXX")"
for file in "${files[@]}"; do
    if [[ -L "$target/$file" || ( -e "$target/$file" && ! -f "$target/$file" ) ]]; then
        printf 'インストール先のファイルを更新できません。%s\n' "$file" >&2
        exit 1
    fi
    if [[ -f "$target/$file" ]]; then
        (cd "$target" && cp -p --parents -- "$file" "$backup")
    fi
    cp -p --parents -- "$file" "$stage"
done

modified=1
for file in "${files[@]}"; do
    mkdir -p -- "$target/$(dirname "$file")"
    mv -fT -- "$stage/$file" "$target/$file"
done
sudo systemctl restart "$unit"
if ! wait_for_release "$new_version" "$new_hash"; then
    exit 1
fi
printf 'SE100版 JT %s の起動を確認しました。\n' "$new_version"
