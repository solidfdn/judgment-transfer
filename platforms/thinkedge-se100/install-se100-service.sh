#!/usr/bin/env bash
set -euo pipefail
umask 077

unit=jt-se100-workspace.service
socket=/run/jt-se100-workspace/jt.sock
location="/etc/systemd/system/$unit"
directory="$(cd "$(dirname "$0")" && pwd -P)"
account="$(id -un)"
[[ "$account" != root && "$account" =~ ^[a-z_][a-z0-9_-]*$ ]]
[[ "$directory" =~ ^/[a-zA-Z0-9/._-]+$ && -f "$directory/launch-workspace.sh" ]]
version="$(<"$directory/VERSION")"
code_hash="$(<"$directory/CODE_HASH")"

healthy() {
    curl --silent --fail --max-time 2 --unix-socket "$socket" http://localhost/api/v1/health |
        python3 -c 'import json,sys; d=json.load(sys.stdin); sys.exit(0 if (d.get("mode"),d.get("package_version"),d.get("code_hash"))==("LOCAL_OV",sys.argv[1],sys.argv[2]) else 1)' "$version" "$code_hash" 2>/dev/null
}

active=0
installed=0
changed=0
if systemctl is-active --quiet "$unit"; then
    healthy || { printf '%s\n' '現在のJTと、この配置先のバージョンが一致しません。' >&2; exit 1; }
    active=1
fi
work="$(mktemp -d)"

finish() {
    local status="$?"
    trap - EXIT
    if (( status != 0 && changed )); then
        set +e
        sudo systemctl stop "$unit"
        if (( installed )); then
            sudo systemctl disable "$unit" >/dev/null
            sudo rm -- "$location"
        fi
        sudo systemctl daemon-reload
        if (( active )) && ! systemctl is-active --quiet "$unit"; then
            sudo systemd-run --unit=jt-se100-workspace --collect --uid="$account" \
                --property=PrivateNetwork=yes --property=RuntimeDirectory=jt-se100-workspace \
                --property=RuntimeDirectoryMode=0700 /usr/bin/bash "$directory/launch-workspace.sh"
        fi
        printf '%s\n' '自動起動の設定を確認できませんでした。サービスの状態を確認してください。' >&2
    fi
    rm -rf -- "$work"
    exit "$status"
}
trap finish EXIT
trap 'exit 130' INT
trap 'exit 143' TERM

cat > "$work/$unit" <<EOF
[Unit]
Description=Judgment Transfer (SE100)
After=local-fs.target

[Service]
Type=simple
User=$account
ExecStart=/usr/bin/bash $directory/launch-workspace.sh
PrivateNetwork=yes
RuntimeDirectory=jt-se100-workspace
RuntimeDirectoryMode=0700
UMask=0077
Restart=on-failure
RestartSec=3
TimeoutStopSec=60

[Install]
WantedBy=multi-user.target
EOF

if [[ -e "$location" ]]; then
    if ! cmp -s -- "$location" "$work/$unit"; then
        printf '%s\n' '既存の自動起動設定が見つかりました。現在の設定を確認してください。' >&2
        exit 1
    fi
    sudo systemctl enable --now "$unit"
else
    systemd-analyze verify "$work/$unit"
    sudo -v
    changed=1
    if (( active )); then sudo systemctl stop "$unit"; fi
    sudo install -m 0644 "$work/$unit" "$location"
    installed=1
    sudo systemctl daemon-reload
    sudo systemctl enable --now "$unit"
fi

for attempt in {1..35}; do
    if healthy && systemctl is-enabled --quiet "$unit"; then
        printf '%s\n' 'SE100_JT_AUTOSTART=PASS'
        exit 0
    fi
    if (( attempt < 35 )); then sleep 1; fi
done
exit 1
