# Repository distribution

| Item | Current edition |
|---|---|
| Public application and repository application code | **1.0.98** |
| Repository distribution | **1.0.98+docs.1** |
| Application code SHA-256 | `61ef0f1ab993bfec4e59483aebe7506a87323e26b9cf469e8449cd6b258e0b01` |

The application files match the release manifest for the public Cloud Run deployment. The application code hash is calculated from the SHA-256 entries for the `app/` files, sorted by path.

[Cloud Run health and version](https://judgment-transfer-unql76xapq-an.a.run.app/api/v1/health) · [Operating guide](../START_HERE.md)

## Repository verification

`package-manifest.json` records the application hash and the individual hashes of the application, build and test files, documentation, runbook and evidence. `SPEC_LOCK.json` records the application and distribution versions.

The package manifest excludes itself and the historical, self-contained installers in `releases/`. The installers retain the payloads and checks for their respective editions.

## Demonstration materials

The public walkthrough displays recorded expense cases and their approved conditions. The Grand Finale screenshots also include the contractor invoice workflow recorded locally. [Screenshot details](screenshots/README.md)

The original repository distribution and its runbook are available at the [v1.0.39 documentation release](https://github.com/solidfdn/judgment-transfer/tree/3f84e79f7c096f913b837f67bec7554e70051517). For an existing Cloud Shell installation, use the updater built for its installed version and preserve its `.jt` checkpoint.

[Change history](../CHANGELOG.md) · [README](../README.md)
