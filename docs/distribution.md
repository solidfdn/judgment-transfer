# Verify the repository and public release

| What you are checking | Version or location |
|---|---|
| Application source in this checkout | **1.0.98** |
| Repository documentation and tools | **1.0.98+docs.4** |
| Application SHA-256 | `61ef0f1ab993bfec4e59483aebe7506a87323e26b9cf469e8449cd6b258e0b01` |
| Running public service | [Cloud Run health and version](https://judgment-transfer-unql76xapq-an.a.run.app/api/v1/health) |

## Verify a checkout

From the repository root, run the following command with Bash and Python 3. It checks the bytes of each file listed in the distribution manifest, detects extra application files and prints the application version and SHA-256. It runs offline and does not access Google Cloud.

```bash
bash jt verify
```

Compare the printed digest with `code_hash` in the public health response. On 29 November 2026, the public service reported the version and digest above. The running service reports the hash supplied at deployment. A local simulation started without that setting reports `local-unpackaged`.

To reproduce the digest independently, take the SHA-256 of each file under `app/` (excluding Python bytecode caches), encode the mapping of repository-relative paths to lowercase hexadecimal hashes as UTF-8 JSON with sorted keys and comma/colon separators without spaces, then take its SHA-256. The [distribution manifest](../package-manifest.json) lists the file hashes. It excludes itself and the self-contained installers in `releases/`.

## Reproduce a workflow

| Goal | Where to start |
|---|---|
| Upload new material and see what Gemini found | [Live workspace](https://judgment-transfer-unql76xapq-an.a.run.app/?lang=en#workbench) |
| Inspect the four matched claims, two additional cases and original evidence | [Published expense walkthrough](https://judgment-transfer-unql76xapq-an.a.run.app/assets/demo/index.html?lang=en) · [Saved comparison JSON](https://judgment-transfer-unql76xapq-an.a.run.app/api/v1/demo/expense) |
| Run the interface and test approvals or input handling offline | [Local setup and tests](../START_HERE.md) |
| Inspect contractor invoice matching from the Grand Finale | [Local recording frames and captions](screenshots/README.md) |

A fresh local database starts without the published expense record. The public walkthrough reads the saved comparison from the running service. For implementation details, including the live material-review queue, see the [architecture guide](architecture.md).

## Lenovo ThinkEdge SE100

The on-device edition has its own version, source manifest and verification record. See the [Japanese guide](../platforms/thinkedge-se100/README_ja.md) or [English guide](../platforms/thinkedge-se100/README_en.md) for local processing, offline provisioning, and the measurements taken on the device.

## Earlier installations

The numbered Cloud Shell runbook and installers in `releases/` belong to earlier editions. An installation based on v1.0.39 has its own [version-matched guide and tools](https://github.com/solidfdn/judgment-transfer/tree/3f84e79f7c096f913b837f67bec7554e70051517). Keep that installation’s `.jt/` checkpoint with its checkout. The current checkout reports its edition with `bash jt status`.

[Change history](../CHANGELOG.md) · [English guide](../START_HERE.md) · [日本語の操作ガイド](../START_HERE_ja.md)
