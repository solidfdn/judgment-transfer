# Verify the repository and deployed release

| What you are checking | Version or location |
|---|---|
| Application source in this checkout | **1.0.107** |
| Repository distribution | **1.0.107+se100.40** |
| Application SHA-256 | `783cffde009d99338828a6c9abd53a8ade264ef41d3ab4df7cbf7dc45fecab9a` |
| Hosted demonstrations | [Arrange access with SOLIFAN](https://www.solid-fdn.co.jp/en/#contact) |

## Verify a checkout

From the repository root, run the following command with Bash and Python 3. It checks the bytes of each file listed in the distribution manifest, detects extra application files and prints the application version and SHA-256. It runs offline and does not access Google Cloud.

```bash
bash jt verify
```

With authorized access, compare the hash above with `code_hash` and `package_version` at `/api/v1/health`. The running service reports the hash supplied at deployment. A local simulation started without that setting reports `local-unpackaged`.

To reproduce the digest independently, take the SHA-256 of each file under `app/` (excluding Python bytecode caches), encode the mapping of repository-relative paths to lowercase hexadecimal hashes as UTF-8 JSON with sorted keys and comma/colon separators without spaces, then take its SHA-256. The [distribution manifest](../package-manifest.json) lists the file hashes. It excludes itself and the self-contained installers in `releases/`.

## Updating the hosted installation

For a release, keep the IAP-protected workspace and IAM-protected review worker on matching immutable images, application hashes and versions. Coordinate the signed worker target in both services with the queue’s destination host override and OIDC audience. Allow already queued tasks signed for the previous configuration to finish before changing their delivery target. [Hosted architecture](architecture.md#live-service-configuration)

Verify the version and hash through an authorized session. Submit a material review from that session and check that its receipt reaches completion through Cloud Tasks. The voice-release procedure below documents the event configuration. Its anonymous health and candidate checks predate the hosted access controls.

## Event release of Ask JT voice input

The Cloud Run release uses the runtime service account to call Speech-to-Text V2. Enable the Speech-to-Text API for the deployment project and give the runtime identity the Speech Client role. The application uses the selected regional endpoint for both English and Japanese.

For the event release, the team staged the reviewed commit with `JT_DEPLOY_PHASE=stage JT_SPEECH_LOCATION=REGION bash tools/deploy_help.sh 1.0.107 COMMIT SHA256`. The script added the speech region to the candidate tag and kept service traffic on the current revision. Each candidate used its own queue-worker URL. The release checks covered Japanese and English recordings, editable transcripts and question submission. The promotion command used `JT_DEPLOY_PHASE=promote` with the same region, commit and hash.

## Reproduce a workflow

| Goal | Where to start |
|---|---|
| Upload new material and see what Gemini found | [Arrange a live walkthrough](https://www.solid-fdn.co.jp/en/#contact) |
| Inspect the four matched claims, two additional cases and original evidence | [Expense walkthrough](../README.md#how-jt-handles-an-expense-claim) · [Case-by-case comparison JSON](../evaluation/finale-recheck.json) |
| Run the interface and test approvals or input handling offline | [Local setup and tests](../START_HERE.md) |
| Inspect the recorded contractor invoice comparison | [Local recording frames and captions](screenshots/README.md) |

A fresh local database starts without the published expense record. The hosted walkthrough reads the saved comparison from the running service. For implementation details, including the live material-review queue, see the [architecture guide](architecture.md).

## Lenovo ThinkEdge SE100

The on-device edition is `1.0.98-se100.40`. In `platforms/thinkedge-se100`, run `sha256sum --check --strict PACKAGE.sha256` to verify its GitHub source. [APP.sha256](../platforms/thinkedge-se100/APP.sha256) covers the full device application and the separately prepared dictation files. The SHA-256 of that manifest is the [device code identifier](../platforms/thinkedge-se100/CODE_HASH). See the [Japanese guide](../platforms/thinkedge-se100/README_ja.md) or [English guide](../platforms/thinkedge-se100/README_en.md) for provisioning and version-specific verification.

## Earlier installations

The numbered Cloud Shell runbook and installers in `releases/` belong to earlier editions. An installation based on v1.0.39 has its own [version-matched guide and tools](https://github.com/solidfdn/judgment-transfer/tree/3f84e79f7c096f913b837f67bec7554e70051517). Keep that installation’s `.jt/` checkpoint with its checkout. The current checkout reports its edition with `bash jt status`.

[Change history](../CHANGELOG.md) · [English guide](../START_HERE.md) · [日本語の操作ガイド](../START_HERE_ja.md)
