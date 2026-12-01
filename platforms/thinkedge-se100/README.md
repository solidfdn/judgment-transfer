# Judgment Transfer for Lenovo ThinkEdge SE100

[日本語](README_ja.md) · [Architecture](ARCHITECTURE.md) · [Verification results](VERIFICATION.md) · [Application source](app/)

**Release `1.0.98-se100.20`** · Lenovo ThinkEdge SE100 · Ubuntu Server 24.04 LTS (x86-64) · Python 3.12

Judgment Transfer helps an owner turn procedures, recordings and explanations into approved decision conditions. On ThinkEdge SE100, OpenVINO reads new evidence locally. The owner reviews the source citations and approves a version before the rule engine applies it to confirmed case facts. Before-and-after results, approvals and originals are available from the workspace.

- **Local evidence processing.** OpenVINO GenAI and Qwen2.5-7B-Instruct prepare text observations. Tesseract reads visible text in images and recordings. FFmpeg extracts video frames and audio, and Whisper transcribes speech locally.
- **Review across files.** A case can use up to five originals. Conflicting facts stay open for a person to resolve, with both sources available. In `.20`, the workspace saves the case title and unfinished review entries on the SE100, so the reviewer can reopen the same case.
- **Approved decisions and audit history.** The engine uses approved conditions and confirmed facts. Cases outside a started test retain their original files, and earlier results retain the material versions used at the time.

The service stores workspace data on the SE100. Systemd isolates its network interfaces and the application listens on a Unix socket. The Windows browser connects through an SSH tunnel bound to `127.0.0.1:8090`.

## Workspace in `.20`

**Approval before and after.** The recorded expense example shows the same claims before and after the owner approved the conditions. Sam’s claim moves from on hold to ready for the manager.

![The .20 workspace shows before-and-after decisions for four expense claims](screenshots/approved-comparison-ja.jpg)

**Resume a case review.** The case form reopens with the working title and review entries restored. Both originals remain available where the elapsed time differs.

![A resumed case in .20 shows saved entries and the conflicting original records](screenshots/case-review-resumed-ja.jpg)

Screens captured from the released `.20` application in a local development environment using example records. [Physical-device results](VERIFICATION.md#physical-device)

## Set up the SE100

Prepare a Python 3.12 environment with OpenVINO GenAI and the Qwen2.5-7B-Instruct INT4 OpenVINO model. The tested environment used `openvino-genai==2026.4.1.0` and `OpenVINO/Qwen2.5-7B-Instruct-int4-ov` at revision `51f38f02586876c08ca2a604224da20ea61685b8`. Set `JT_EDGE_PYTHON` and `JT_OV_MODEL_DIR` if the paths differ from `~/jt-se100-venv/bin/python` and `~/jt-se100-models/qwen25-7b`. For image and video support, [prepare-se100-media.sh](prepare-se100-media.sh) sets up Tesseract, FFmpeg and the OpenVINO media models on an approved connected system.

Obtain wheels for the pinned requirements on a connected Ubuntu 24.04 x86-64 system using Python 3.12. Transfer the wheel directory to the SE100 for offline use.

```bash
python3.12 -m pip download --only-binary=:all: -r requirements-se100-workspace.lock -d wheels
```

In this directory on the SE100, verify the source and install it to a new directory. Copy the prepared wheels into the installed directory before launch.

```bash
sha256sum --check --strict PACKAGE.sha256
bash install-se100-application.sh
installed="$HOME/jt-se100-workspace-$(<VERSION)"
install -d -m 700 "$installed/wheels"
cp -- wheels/*.whl "$installed/wheels/"
bash "$installed/install-se100-service.sh"
```

The service command installs and enables JT at boot. For an existing local `.18` or `.19` installation, set `JT_SE100_INSTALL_DIR` to the current application directory before running [apply-se100-update.sh](apply-se100-update.sh). The updater checks the source, target version and service health. See the [installation and recovery guide](README-SE100-Application-JA.md) for temporary services and backup procedures.

## Connect from Windows

In PowerShell, set the SE100 host and SSH user for your installation. Keep PowerShell open while using JT.

```powershell
$env:JT_SE100_HOST = 'se100-hostname-or-ip'
$env:JT_SE100_USER = 'your-ssh-user'
.\Open-SE100-JT.cmd
```

[Open JT on the Windows browser](http://localhost:8090/?lang=en) · [操作ガイド](README-SE100-Workspace-JA.md)

## Verify the edition

On the SE100, run `bash verify-se100.sh` from the installed directory. The script checks the running version and readiness, then exercises local processing, approval, comparison and original-file recovery using test data. Read the tested results and release identifiers in [VERIFICATION.md](VERIFICATION.md).
