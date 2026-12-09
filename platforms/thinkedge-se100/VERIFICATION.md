# Verification on Lenovo ThinkEdge SE100

[日本語](VERIFICATION_ja.md) · [SE100 overview](README_en.md) · [Architecture](ARCHITECTURE.md)

## Travel expense and operational verification

| Check | Environment | Result |
| --- | --- | --- |
| `.33` Power interruption and recovery | Physical ThinkEdge SE100 | Registered 30 workflow files totalling 100 MiB and 100 case originals. The device lost power after 50 confirmed decisions. After restart, the approval and all 130 originals reopened. The final record contained 100 decisions with 100 unique receipt IDs. [Result JSON](verification/se100.33-power-cut.json) |
| `.39` On-device AI, dictation and Help | Physical ThinkEdge SE100 | OpenVINO completed the passage lookup in 40.063 seconds and both citations matched the stored procedure. Japanese and English dictation and Help passed their checks. |
| `.40` Upgrade and comparison | Local rehearsal using actual OpenVINO and Whisper, with simulated service management and socket transport | Verified four decisions before and after approval, 19 originals, release of a held claim after a payment statement, and correction of a claim changed to ¥18,601. Reopened an existing workspace and approval, and recovered the previous version after a model timeout. |

The `.40` updater runs the [device acceptance check](device_acceptance.py) against the running service. It verifies the running build, local model citations, Japanese and English dictation, the four decisions and Help. [Update steps](README-SE100-Application-EN.md#update-an-existing-installation)

<a id="physical-device"></a>

## 1 December measurements on the physical device

On 1 December 2026 (JST), the SE100 was updated from `.18` to `.20`. Its running service returned `LOCAL_OV` and the expected release identifier. The Windows browser also opened the same edition through the SSH tunnel.

| Question submitted in Japanese | Answer checked | Response time |
| --- | --- | ---: |
| Samの保留の理由は (Why was Sam’s claim held?) | The original conditions did not cover receipts addressed to the employee. Once the clarification was approved, the claim could go to the manager for review. | 94 ms |
| Samの申請額はいくらですか？ (How much did Sam claim?) | The amount claimed was USD 348. | 91 ms |

Both answers used `record_lookup` to retrieve Sam Rivera’s saved expense comparison, originally recorded in the Google Cloud edition and included on the SE100. Each time is a single observation from issuing the request over the device’s Unix socket to receiving the JSON response. Browser rendering and model inference on new material were outside this measurement. [Running-service test](verify-serving-comparison.py)

### CPU inference on the same device

Before JT was installed, OpenVINO GenAI’s `LLMPipeline` ran Qwen2.5-7B-Instruct INT4 directly on the same SE100. Given only a policy saying that receipts should normally be addressed to the company, it was asked in Japanese whether the conditions for accepting an employee-addressed receipt were specified. It answered “明記されていません。” (“They are not specified.”). In that run, loading the model took **2.3 s** and generating the answer took **16.5 s** on the CPU, with sampling disabled and an 80-token output limit. The timer covered the Python calls to the model.

## Pre-distribution acceptance in development

The `.20` suite completed with `SE100_JT_VERIFY=PASS`. The development harness called the service over loopback. The workflow tests used temporary data and checked that each test process was denied the ability to create a new socket. [Suite](verify-se100.sh) · [Offline self-check](deny-network.py)

| Scope | Observed result | Test |
| --- | --- | --- |
| Starter kits, user guide and examples | The four Japanese and English key-return and invoice-routing kits matched the Google Cloud 1.0.98 reference for source text, case fields, additional cases and expected decisions. The guide, ZIPs, individual TXT files and originals for the expense example opened. | [Guide, downloads and comparison](verify-exhibition.py) |
| Reading 16 original documents | Across 80 fields in the two languages, 74 had supporting evidence. JT prefilled four and offered 70 as cited suggestions for review. The six unsupported fields stayed empty. A reviewer confirms suggestions before use. The suite reports automatic reading as `PARTIAL` and the workflow through approval as `PASS`. | [Starter workflows](verify-starter-workflow.py) |
| Approved conditions applied to new cases | Nine receiving cases and five equipment returns covered zero quantity, missing values and quantity-only differences. The receiving test also blocked unapproved execution and recorded the designated signer's confirmation. | [Receiving](verify-receiving.py) · [Equipment return](verify-equipment-workflow.py) |
| A recording conflicts with a written instruction | The conflict cited line 2 of the procedure and 1.00–1.75 s of the MP4 and blocked an automatic draft. After a reviewer selected and approved the recorded exception, the affected case was held for review. | [Conflict and approval](verify-source-conflict.py) · [Procedure](procedure.txt) · [Recording](conflict.mp4) |
| Resuming work and retrieving older originals | The tests covered conflicting originals, reopening unfinished entries, recovery after a failed read and denial of access by a different user. After material was replaced, earlier decisions still linked to their original evidence. | [Case resumption](verify-case-reads.py) · [Read failure](verify-case-read-recovery.py) · [Source revisions](verify-source-revision.py) |

Free-text extraction exercised the actual OpenVINO model. The recording test used the included MP4. Failure and retry tests supplied controlled responses or timestamps to reproduce those conditions. Update tests simulated service starts and failures to verify the `.18` and `.19` upgrade paths, repeat application and rollback. A separate check reopened the approved case, result and original in `.20` using the browser identity carried over from `.18`. [Narrative extraction](verify-narrative-fields.py) · [Retries](verify-comparison-retry.py) · [Update implementation](apply-se100-update.sh)

## Reproduce the checks

On the running SE100, use SSH to enter the installed directory containing `VERSION` and `verify-se100.sh`. The first command checks the two questions above and prints `SE100_LIVE_COMPARISON=PASS`. The second runs the complete suite, including those questions, and needs the locally installed models and media dependencies. [Installation guide](README-SE100-Application-EN.md)

```bash
python3 verify-serving-comparison.py
bash verify-se100.sh
```

The [expense comparison](screenshots/approved-comparison-en.jpg) and [resumed original-file review](screenshots/case-review-resumed-en.jpg) were captured from the released `.20` application in development using example records.

## Release identifiers

| Item | Identifier |
| --- | --- |
| Running `CODE_HASH` | `33a1218ecd507900eb2521f810d8e82a35ec3d88fd9e60bc36a65f659720a945` |
| Original `.20` application ZIP SHA-256 | `121d0c9013e36c6fad7c59483385aa24bbfb7c0aadead47d7397aab41b8aa58b` |
| Original `.20` update ZIP SHA-256 | `7c296ba6b494e0160ca0a176ead1fcf97755393ca0f841f34d40249d7eb02bc4` |

The published `app/` files match the distributed application byte for byte. To check the files obtained from GitHub, use the [public source manifest](PACKAGE.sha256).
