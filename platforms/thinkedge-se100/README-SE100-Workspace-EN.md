# Use the SE100 workspace

[日本語](README-SE100-Workspace-JA.md) · [English overview](README_en.md) · [Installation and updates](README-SE100-Application-EN.md)

## Open JT from Windows

Start the SE100 and connect Windows to a LAN that can reach its SSH service. Windows can use Wi-Fi on that LAN. The service works without internet access. Install the Windows OpenSSH Client and open PowerShell in the folder containing the supplied `Open-SE100-JT.cmd`. Replace the two values with the device’s address and SSH username.

```powershell
$env:JT_SE100_HOST = 'se100-hostname-or-ip'
$env:JT_SE100_USER = 'your-ssh-user'
.\Open-SE100-JT.cmd
```

After SSH connects, the launcher opens JT in Japanese. Choose the English link below to switch. Keep the PowerShell window that owns the tunnel open. If it closes, run the three lines again from the same folder. To reopen saved work, use the same browser profile and original address. [Open in English](http://localhost:8090/?lang=en) · [日本語で開く](http://localhost:8090/?lang=ja)

## Use the practice materials and recorded examples

“Try with sample files” offers “Meeting-room key return” and “Invoice routing for approval”. Each includes a procedure, an expert explanation and cases to test. The starting page in each Japanese or English practice ZIP contains a link back to the JT instance that supplied the download. If you switch instances, download the pack from the new instance. Help covers adding materials, approving conditions, comparing results and reopening saved work.

The four-claim expense comparison opens a record originally saved on Google Cloud and bundled on the SE100. Ask why Sam’s claim was held or how much Sam claimed to see the saved decision or amount and its source. Questions about the number of changed cases can also be answered from the saved comparison. Reading new material uses a separate inference path. You can stop waiting for a local inference response and resend a question after a connection failure. “Explore all examples” also opens invoice routing, inquiry routing and the expense handover walkthrough.

## Help and dictation

**Ask JT** answers questions about procedures and decisions and opens the sources it cites. **Try a case** lets you change a fact and inspect the resulting action.

Select **Voice input** in the task owner's explanation field or the Help question field. Choose Japanese or English and record for up to 45 seconds. The SE100 transcribes the recording. You can edit the text before adding the explanation or sending the question. [Prepare the voice model and libraries](README-SE100-Application-EN.md#prepare-a-new-installation)

## Run your own workflow

1. Describe the decision you want to support. Add procedures, recordings and the task owner’s explanation. Select “Organize the work”.
2. Check the proposed conditions and exceptions against cited text, pages or recording timestamps. When written and recorded instructions differ, the reviewer selects which condition to use.
3. The reviewer checks the conditions and the designated approver approves that version. JT applies the approved version to new cases.
4. Add up to ten original files for one new case. Reopen the same workspace to follow a queued or running read. Select “Review this case” and check the suggestions against the originals. If values conflict, open both sources. Leave any value you cannot confirm blank. A required value that remains unknown leads to a hold.
5. JT saves the case title and unfinished review entries on the SE100. After the saved confirmation appears, reopen the case in the same browser to resume. Tests use confirmed cases. Originals for unfinished cases remain accessible after a test has started.
6. Compare the expected outcome with JT’s decision, cited evidence and reason for any hold. When an explanation is added and approved, compare the same cases again. When an authoritative source is replaced, review and reapprove the revised conditions. History links each earlier decision to the version and originals used at the time.

| Material | Per-file limits |
| --- | --- |
| TXT | UTF-8, up to 1 MiB |
| PDF | Unencrypted PDF with extractable text, 1–100 pages, up to 5 MiB |
| PNG or JPEG | Up to 2 MiB and 16 million pixels |
| MP4 | Video track required, up to 60 seconds and 10 MiB |

For a scanned PDF with no extractable text, upload the relevant page as PNG or JPEG. Workflow materials allow 30 files and 100 MiB combined. Case evidence allows ten files per case and 20 MiB per submission, with up to 100 cases and 100 MiB per workspace. Long procedures are reviewed and drafted in sections. A case read accepts up to 11,000 characters and 220 passages. OCR reads text in images. Recordings use on-screen text and time-aligned speech. Compare extracted observations with the original material before confirming them.

## Check service status

Run these on the SE100. The health endpoint reports the running version, mode and code identifier. Readiness checks storage and model files, and reports separate text, image and video capabilities. The [installation guide](README-SE100-Application-EN.md) covers functional tests that also exercise inference.

```bash
systemctl status jt-se100-workspace --no-pager
curl -fsS --unix-socket /run/jt-se100-workspace/jt.sock http://localhost/api/v1/health
curl -fsS --unix-socket /run/jt-se100-workspace/jt.sock http://localhost/api/v1/readiness
```

A service enabled at boot starts when the SE100 restarts. If you previously used a temporary service, change to the **actual installed application directory**, run the following, then reconnect from Windows. An installation updated in place may still be named after its first version.

```bash
test -f ./launch-workspace.sh &&
  { systemctl is-active --quiet jt-se100-workspace || sudo systemd-run \
      --unit=jt-se100-workspace --collect --property=PrivateNetwork=yes \
      --property=RuntimeDirectory=jt-se100-workspace --property=RuntimeDirectoryMode=0700 \
      --uid="$(id -un)" /usr/bin/bash "$PWD/launch-workspace.sh"; }
```

<a id="backup"></a>

## Back up and restore workspace data

The default data directory is `~/.local/share/jt-se100-workspace`. It holds originals, approvals, decision history and the key used to verify signed browser cookies. The cookies themselves reside in the browser. Store backups under the same access controls as the originals. If the service has a custom `JT_DATA`, use that actual directory in the commands below.

After users finish their work, identify the directory of the **running standard service** with `systemctl show jt-se100-workspace -p ExecStart --no-pager`. The following block stops the service and creates a backup on the SE100.

```bash
(
  set -eu
  umask 077
  data="${JT_DATA:-$HOME/.local/share/jt-se100-workspace}"
  backup_dir="$HOME/jt-se100-backups"
  test -d "$data"
  sudo systemctl stop jt-se100-workspace
  mkdir -p -m 700 "$backup_dir"
  cd "$backup_dir"
  archive="$(mktemp jt-workspace-$(date +%Y%m%d-%H%M%S)-XXXXXX.tar.gz)"
  tar -C "$data" -czf "$archive" .
  sha256sum "$archive" > "$archive.sha256"
  sha256sum -c "$archive.sha256"
)
```

Bring the service back up. For a persistent service, run `sudo systemctl start jt-se100-workspace`. For a temporary service, use the start command in “Check service status” from the original installation directory. Copy both the archive and its matching `.sha256` file to another protected location.

On a replacement device, provision the same application version and model files. Restore as the service user. In the archive directory, run `sha256sum -c ARCHIVE.tar.gz.sha256` with the actual filename. With JT stopped, extract into a new empty directory. Move aside any existing data directory before putting the restored directory at the service’s data path. After startup, use the original Windows browser profile and URL to check the workspace list, approval history, decisions and their original evidence.
