# Changelog

## ThinkEdge SE100 1.0.98-se100.40 — 9 December 2026 (JST)

- Review extracted document facts and draft conditions on the device. Decision history opens one record by default and compares records when selected.
- Open the Japanese travel expense example, compare two ¥18,600 claims against their original payment documents, and apply the approved conditions to all four cases. Try an additional payment statement or a revised amount with the same conditions.
- Use local OpenVINO inference to find the supporting policy passage. The Japanese and English Help pages link to evidence and practice scenarios, and local Whisper accepts Japanese and English dictation.
- Run the SE100 acceptance check after a `.39` update. It checks the running application, original documents, comparison, citations, voice input and Help. The updater restores the previous files when acceptance fails. [SE100 release and verification](platforms/thinkedge-se100/)

## 1.0.107+docs.3 — 7 December 2026 (JST)

- The bilingual Q&A guides now link directly to answers and supporting materials in the repository. To see the hosted application, contact SOLIFAN for an individual demonstration.

## 1.0.107+docs.2 — 7 December 2026 (JST)

- Document Google sign-in for invited users, authenticated review delivery and the release checks for both services.

## 1.0.107+docs.1 — 7 December 2026 (JST)

- Live demonstrations are arranged individually through SOLIFAN following the Singapore Grand Finale. The project and setup guides link to the video, source documents and recorded comparisons.

## 1.0.107 — 3 December 2026 (JST)

- Dictate a question in Japanese or English in Ask JT. Choose the spoken language, record the question, then review and edit the transcript before asking.
- Cloud Speech-to-Text recognizes short questions using JT vocabulary. The application discards the recording after transcription.

## 1.0.106 — 2 December 2026 (JST)

- Trace an expense decision from the original documents to the approved condition and the result for the next reviewer. The bilingual guides include the policy before and after the clarification and both recorded reviews.
- Find the relevant help answer when comparing JT with a document assistant or looking for the original receipt.

## 1.0.105 — 2 December 2026 (JST)

- Find answers by task, including uploading documents, approving conditions and comparing decisions.
- Open the cited passage or original file inside JT, in the same tab as the answer.
- Follow the English and Japanese product guides to the same answers and evidence.

## 1.0.104 — 2 December 2026 (JST)

- Open Ask JT directly from the workspace or expense walkthrough, with the current work available in its original tab.
- Start with a question, then try a change to a case or find a step-by-step guide. Shared answer links display the answer and cited sources in the initial HTML.
- Browse 260 sourced answers by topic within JT in either language.
- Keep the selected case, the shared result and the language switch in sync after a change to the case facts.

## 1.0.103+ops.1 — 2 December 2026 (JST)

- Verify that JT starts under the Cloud Run container’s runtime user before staging its image.

## 1.0.103 — 2 December 2026 (JST)

- Separate published case amounts from product pricing, and distinguish document checks from requests to change the document itself.
- Link to the full 260-question product reference and the 32-question jury guide in English and Japanese.

## 1.0.102 — 2 December 2026 (JST)

- Improve Japanese and English answers to spoken jury questions, including case amounts, concurrent review timings and approval boundaries.
- Keep the original question available while comparing possible matches and opening evidence.

## 1.0.101 — 2 December 2026 (JST)

- Ask questions in Japanese or English from the workspace. Answers link to published evidence. Ambiguous questions can be narrowed down in Help.
- Inspect expense, invoice, support and file-admission scenarios alongside the source for each outcome.

## 1.0.100 candidate — 2 December 2026 (JST)

- Ask product and judging questions in English or Japanese, open the cited GitHub passage, and explore what happens when case or upload facts change. The examples run independently of workspace records.

## 1.0.99+docs.1 — 2 December 2026 (JST)

- Add English and Japanese jury Q&A, printable editions, and the two-document review comparison.

## 1.0.99 — 1 December 2026 (JST)

- A deployment can lift the cumulative per-browser Gemini call limit for repeated document reviews and comparison questions. Existing browser workspaces retain their original identity, files, and usage records. The model budget and the daily limit on model-based judgments continue to apply.

## 1.0.98+docs.4 — 1 December 2026 (JST)

- Document the SE100 offline installation, local media processing, human approval and recovery in Japanese and English. Each guide includes screenshots from the matching workspace language and links to the device results and release tests.

## 1.0.98+docs.3 — 1 December 2026 (JST)

- Publish the [Lenovo ThinkEdge SE100 edition](platforms/thinkedge-se100/) with its `1.0.98-se100.20` source, offline deployment guide and verification record.
- OpenVINO processes evidence on the device. Reviewers can compare original files, reopen saved case entries and retrieve originals for cases outside a started test.

## 1.0.98+docs.2 — 29 November 2026 (JST)

- Add the original source documents and case-by-case evidence to the English and Japanese walkthroughs, including the revised booking confirmation.
- Document the separate Gemini reading test, the approved-rule comparison and both contractor invoice outcomes with frames from the Grand Finale recordings.
- Align the setup guides with the current workspace and document the Cloud Tasks review worker. Direct legacy Cloud Shell commands to their matching edition.

## 1.0.98+docs.1 — 29 November 2026 (JST)

- Synchronize the application source with public Cloud Run release **1.0.98**.
- Document the Grand Finale expense walkthrough and contractor invoice review in English and Japanese.
- Refresh the screenshots from the final recordings and link to the public expense walkthrough.

## 1.0.39+docs.1 — 18 October 2026 (JST)

Application version: **1.0.39**.

- Clarify the product flow, the recorded demo’s preparation and execution method, and the six-case results. Bring the architecture and technology overview together.
- Align the English and Japanese guides; move implementation details to the architecture guide and simplify screenshot provenance.
- Publish a distinct documentation distribution with a complete file-integrity record.

## 1.0.39 — 16 October 2026

The expense example demonstrates an approved acceptance condition for employee-addressed receipts. Four matched cases show the change before and after the explanation; two additional cases test completion and correction under the same approved-rule engine.

[Case design](verification/RECEIPT139_DESIGN.md) · [Recorded evidence](verification/RELEASE139_STATUS.md)

[Distribution notes](docs/distribution.md) · [README](README.md)
