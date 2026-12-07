# How Judgment Transfer reads evidence and applies a decision

When an organization’s procedure leaves a decision to the person doing the work, Judgment Transfer asks that person to supply the missing condition. Gemini prepares the question and guidance. The application records the approved version and uses it to evaluate cases.

## From an upload to a cited question

1. **Register the material.** The Cloud Run application checks the file, retains the original in private Cloud Storage and records its identity and content hash. A repeated upload request with the same key can retrieve its original receipt.
2. **Organize the work.** The live workspace receives a review request ID. Cloud Tasks calls the review worker with a signed request bound to the job and code version. A reviewer can close the tab and return to the saved request while it is processing.
3. **Read and verify the evidence.** The worker supplies the material to Gemini through Vertex AI. For text, the application checks citations against the specified source version and location. For media it checks the image or time range. The reviewer can open the source and check how it supports the question.
4. **Approve a version.** The task owner reviews the suggested conditions, supplies any missing guidance and approves a version. Case facts and the initial case state are confirmed before execution.

| Source file | What Gemini receives | What a reviewer can inspect |
|---|---|---|
| UTF-8 text | Source metadata and text or numbered passages | The quoted line or passage |
| PDF with selectable text | Text extracted from the pages, with source metadata | The original page and cited passage |
| PNG or JPEG | Image content through its private Cloud Storage URI | The source image |
| MP4, up to 60 seconds | Video content through its private Cloud Storage URI | The referenced time range |

An image-only PDF can be supplied as PNG or JPEG. Video admission uses `ffprobe`, which is included in the container. [Input validation](../app/adapters/evidence.py) · [Model input](../app/adapters/model.py) · [Review worker](../app/review_jobs.py)

## How approved conditions change a case

The `C_JT_RULES` path evaluates the confirmed facts and frozen starting state against one approved workflow version. Missing required facts and conflicting applicable actions hold the case for review. Case execution on this path makes no model call. Fields, actions and conditions come from each workflow’s declarations.

Before committing an action, the application checks approval, source versions and case-state freshness. Firestore writes the new case state and its execution receipt in one transaction. Traces are stored separately. Actions in the practice workspace update its case records. Business approval and payment remain with the organization’s responsible people.

For the published expense comparison, the rule engine applied both versions to the same four cases, then applied the revised version to two additional cases. The comparison view reads the saved results. A new review starts from the materials supplied in the workspace. [Review the case-by-case comparison](../evaluation/finale-recheck.json) · [Rule engine](../app/approved_execution.py) · [Comparison checks](../app/comparison.py)

## Live service configuration

The hosted installation runs the same [container image](../Dockerfile) in two Cloud Run services. Identity-Aware Proxy (IAP) protects the browser workspace and its API. Invited users sign in with the Google account granted access. The separate review worker accepts invocations from the Cloud Tasks identity through Cloud Run IAM.

When a user requests a review, the workspace signs the task for its configured worker target and application hash. Cloud Tasks overrides the destination host to deliver the request to the separate worker and attaches an OIDC identity token with the worker service as its audience. The worker checks the application's signed dispatch after Cloud Run authenticates the task. The workspace and worker use the same application version, image digest, application hash, and signed-target configuration. [Review dispatch and signature verification](../app/review_jobs.py)

An installation running the live workflow supplies the following settings.

| Component | Configuration used by the application |
|---|---|
| Cloud Run and Vertex AI | `JT_MODE=LIVE`, `GOOGLE_CLOUD_PROJECT` and the Cloud Run service identity for Gemini access. The primary model is `gemini-3.5-flash` in the global location. |
| Firestore Native and private Cloud Storage | `JT_STORE=firestore` for workflow records and `JT_BUCKET` for source files. The service identity needs access to the configured database and bucket. |
| Cloud Tasks | `JT_REVIEW_QUEUE`, `JT_REVIEW_QUEUE_LOCATION` and `JT_REVIEW_WORKER_URL`. The worker URL is an HTTPS Cloud Run address ending in `/internal/review-jobs/dispatch`. The service identity enqueues material reviews on this queue. |
| Secret Manager and revision identity | Supply `JT_SESSION_SECRET` to the application and worker, `JT_ADMIN_SECRET` for administrative operations, and the application digest in `JT_CODE_HASH`. |
| Request tier and budget | `JT_REQUEST_TIER`, the matching input and output rate settings, and the cumulative `JT_MODEL_BUDGET_USD` are validated on startup. `JT_PUBLIC_SESSION_CALL_LIMIT` defaults to 24. A value of 0 lifts the per-browser model and judgment-call ceilings. The cumulative spend and daily model-judgment limits still apply, and all attempts are recorded. |

[Runtime settings](../app/config.py) · [HTTP endpoints](../app/main.py) · [Storage transactions](../app/storage/repository.py) · [Finalized history](../app/history.py)

The original evaluation used model-based decisions in its `A_SOURCE_ONLY` and `B_TEXT_ADDED` arms. Its measurements and execution methods are available in the [historical evaluation report](../evaluation/EVALUATION_REPORT.md).

[Run locally](../START_HERE.md) · [Verify the distribution](distribution.md) · [Return to the README](../README.md)
