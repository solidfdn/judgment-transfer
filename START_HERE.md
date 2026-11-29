# Setup and operation

[日本語の運用ガイド](START_HERE_ja.md)

[Open the public application](https://judgment-transfer-unql76xapq-an.a.run.app/?lang=en) · [Expense walkthrough](https://judgment-transfer-unql76xapq-an.a.run.app/assets/demo/index.html?lang=en) · [Grand Finale screenshots](README.md#grand-finale-walkthrough)

The current public application is **v1.0.98**. In the expense walkthrough, the task owner approves when an employee-addressed receipt can be accepted. Sam’s document check moves to complete. The cases awaiting evidence or a manager’s decision remain on hold.

## Use the application

1. Enter **Job and intended result**. Select **Upload file**, or write an **Explanation or comment** and select **Add explanation**.
2. Select **Organize the work** and review the clarification questions and evidence. Select **Prepare a practice test** to create proposed conditions.
3. Enter the **Responsible person**, review the conditions, and approve them. Read a case file or enter example cases manually; confirm each case’s facts and initial state.
4. Select **Try the original instructions**. In step 2, select **Find what needs explaining**, answer the question, and select **Draft the guidance**. Review and approve the proposed guidance.
5. Select **Try the same cases with the guidance**, then inspect the comparison and each case’s evidence. **Finalize this result** records the result with the responsible person, timestamp and optional note.

Supported materials are TXT, text PDF, PNG/JPEG and short MP4, up to five files and 20 MiB in total. Individual file limits appear beside the upload control. Review extracted facts before confirming them; missing facts remain unknown. Test actions affect only the isolated practice workspace.

**Continue saved work** reopens work previously used in the same tab. **Saved tests** opens earlier runs. **Decision history** lets you inspect finalized records and compare versions. Finalized records cannot be edited; deleting a selected record or resetting its history requires confirmation.

## Run a local simulation

Requires Python 3.12. From the repository root:

```bash
python3.12 -m venv .venv
.venv/bin/python -m pip install -r requirements.lock
JT_MODE=MOCK .venv/bin/python app/main.py
```

Open `http://127.0.0.1:8080`. The **Local workspace** label identifies this offline mode. Use the LIVE application for Gemini-assisted material review and guidance preparation. Approved workflow cases execute through the application’s rule engine.

Run the current release’s local tests:

```bash
PYTHONPATH=app .venv/bin/python -m unittest discover -s tests
```

## Google Cloud deployment

The `Dockerfile` builds the v1.0.98 application for Cloud Run. It runs in LIVE mode with Firestore Native, a private Cloud Storage bucket, Vertex AI credentials through the Cloud Run service account, and the session and admin secrets in Secret Manager. [Architecture and implementation](docs/architecture.md)

The original numbered Cloud Shell runbook remains available in its [v1.0.39 checkout](https://github.com/solidfdn/judgment-transfer/blob/3f84e79f7c096f913b837f67bec7554e70051517/START_HERE.md#deploy-a-new-google-cloud-environment). Follow that checkout’s procedures for installations based on that release. For an existing installation, use the update procedure supplied for its version and keep its `.jt/` checkpoint.

[Distribution and verification](docs/distribution.md)
