# ThinkEdge SE100 verification

**Judgment Transfer `1.0.98-se100.20` · 1 December 2026 (JST)**

## Physical device

The Lenovo ThinkEdge SE100 reported `1.0.98-se100.20` in `LOCAL_OV` after the update from `.18`. The running-service test printed `SE100_LIVE_COMPARISON=PASS`. Reopening the Windows browser through the SSH tunnel showed the same edition.

| Saved comparison question | Result | Service response |
| --- | --- | ---: |
| Why was Sam’s claim held? | Pass | 94 ms |
| What amount did Sam claim? | Pass | 91 ms |

The timings are single observations for the two questions above. They measure responses from the service for the saved comparison.

## Pre-distribution acceptance

The release suite ran in a development environment using the release’s OpenVINO model and media pipeline. It finished with `SE100_JT_VERIFY=PASS`.

| Check | Result | Reproduce |
| --- | --- | --- |
| Japanese and English starter evidence | 16 originals. For the 74 documented fields, 4 were prefilled and 70 were presented with cited suggestions available for review. Six fields without supporting evidence stayed empty. | [Starter workflow](verify-starter-workflow.py) |
| Materials and unfinished cases | Multi-file originals, conflicting values, recovery after reconnect, saved review entries and original-file access after a test started | [Case-read tests](verify-case-reads.py) |
| Applying approved rules to new work | Nine receiving cases and five cases in an equipment-return workflow | [Receiving](verify-receiving.py) · [Equipment return](verify-equipment-workflow.py) |
| Written and recorded guidance | The conflict between a written procedure and a recorded exception blocked an automatic draft. The recording was cited at 1.00–1.75 s and the reviewer-selected condition was applied. | [Source conflict](verify-source-conflict.py) |
| Source revisions and history | Prior decisions retained their original evidence after a source replacement. | [Source revision](verify-source-revision.py) |
| Update and recovery | `.18` and `.19` update paths, repeated update, rollback after a failed start, and `.18` state and browser identity reopened by `.20` | [Update script](apply-se100-update.sh) |

## Release identifiers

The public source snapshot preserves the installed `app/` bytes. Its package manifest covers the published source, the connection examples use site-supplied settings, and the wheel directory is prepared separately.

| Item | SHA-256 or runtime identifier |
| --- | --- |
| Running `CODE_HASH` | `33a1218ecd507900eb2521f810d8e82a35ec3d88fd9e60bc36a65f659720a945` |
| Original `.20` application ZIP | `121d0c9013e36c6fad7c59483385aa24bbfb7c0aadead47d7397aab41b8aa58b` |
| Original `.20` update ZIP | `7c296ba6b494e0160ca0a176ead1fcf97755393ca0f841f34d40249d7eb02bc4` |

The runtime identifier distinguishes the installed edition. [PACKAGE.sha256](PACKAGE.sha256) lists the per-file digests for this source snapshot.
