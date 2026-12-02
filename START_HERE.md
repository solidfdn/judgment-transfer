# Use Judgment Transfer

[日本語](START_HERE_ja.md) · [Project overview](README.md) · [Public application](https://judgment-transfer-unql76xapq-an.a.run.app/?lang=en)

| What would you like to do? | Where to start |
|---|---|
| Read a case from the original policy to the decision | [Open the saved expense walkthrough](https://judgment-transfer-unql76xapq-an.a.run.app/assets/demo/index.html?lang=en#1). Follow the policy citation, compare the same four claims, then try the two additional claims. |
| Understand an approval or a case decision | [Browse the help by topic](https://judgment-transfer-unql76xapq-an.a.run.app/help/questions?lang=en) or [ask a question](https://judgment-transfer-unql76xapq-an.a.run.app/help/?lang=en#ask-jt) and open the supporting evidence. |
| Have Gemini review a new file | [Open a workspace](https://judgment-transfer-unql76xapq-an.a.run.app/?lang=en#workbench) and follow the steps below. |
| Try another job with documents supplied | [Choose a starter kit](https://judgment-transfer-unql76xapq-an.a.run.app/help/starter-kits?lang=en). Invoice routing and meeting-room key return each include procedures, cases and the owner’s explanation. |

To read the evidence using a keyboard, press Tab when Help opens and choose **Skip to content**. Open **Browse questions by topic**, choose a topic and a question, then select its source. **Back to the answer** returns to the question.

## Work with your own materials

1. Under **What decision does your team need to make?**, describe the task and the outcome. Select **Upload file** to add the procedure. You can also enter the owner’s account under **How the task owner decides** and select **Add explanation**.
2. Select **Organize the work**. The workspace shows a receipt while the review runs. When it is ready, open the passages Gemini cites, check the questions and select **Prepare a practice test**.
3. Select **Record review of these conditions**, enter the reviewer and designated approver, check the cited material, then create the approval link. The approver opens it in a separate browser session to confirm the conditions. Back in the original tab, select **Check approval status**. [Approval guide](https://judgment-transfer-unql76xapq-an.a.run.app/help/approval?lang=en)
4. Read a case file or enter the case manually, confirm the facts and initial state, then select **Try the original instructions**. For a case that needs clarification, select **Find what needs explaining**. Enter what the owner checks, select **Draft the guidance**, and have the new version reviewed and approved.
5. Select **Try the same cases with the guidance**. Check what changed and who acts next. **Finalize this result** saves the responsible person, time, evidence and optional note. To test the rule on a different case, select **Check a new case** and record your own judgment before revealing JT’s result.

**Procedure files.** A workspace accepts up to five files totalling 20 MiB. Per-file limits are TXT 1 MiB, text PDF 5 MiB and 10 pages, PNG/JPEG 2 MiB, and MP4 10 MiB and 60 seconds. An explanation saved as text counts as one file. Add individual case documents in the case section. Operations are recorded in the practice workspace.

**Return to a review.** Use the link on the review receipt while a request is processing. **Continue saved work** reopens available work on the same browser. **Saved tests** reopens an earlier run. Finalized records and supporting evidence are available in **Decision history**. [Help with materials](https://judgment-transfer-unql76xapq-an.a.run.app/help/materials?lang=en) · [Help with results and new cases](https://judgment-transfer-unql76xapq-an.a.run.app/help/compare?lang=en)

## Run a local simulation

Use Python 3.12. For MP4 validation, install FFmpeg so `ffprobe` is on the command path. Run these commands from the repository root on a POSIX shell:

```bash
python3.12 -m venv .venv
.venv/bin/python -m pip install -r requirements.lock
bash jt local
```

Open `http://127.0.0.1:8080/?lang=en`. In **Explore all examples**, an example workspace lets you try the supplied procedure and explanation without cloud credentials. The local mode label reads **Simulation**. Use the public application for new Gemini reviews and the published comparison records.

Run the release’s local unit tests:

```bash
PYTHONPATH=app .venv/bin/python -m unittest discover -s tests
```

## Google Cloud deployment

The `Dockerfile` builds the application in this checkout. A LIVE deployment requires `JT_MODE=LIVE`, Vertex AI access for the service account, Firestore Native, a private Cloud Storage bucket, session and admin secrets, and a Cloud Tasks review queue with a configured worker URL. [Architecture and implementation](docs/architecture.md) · [Release and source verification](docs/distribution.md)

The original numbered Cloud Shell runbook is preserved with the [v1.0.39 release](https://github.com/solidfdn/judgment-transfer/blob/3f84e79f7c096f913b837f67bec7554e70051517/START_HERE.md#deploy-a-new-google-cloud-environment). For an existing installation, follow its version-specific updater and preserve its `.jt/` checkpoint.
