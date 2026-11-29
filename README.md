# Judgment Transfer — by SOLIFAN

**Turn a task owner’s judgment into conditions the next person can apply and verify.**

Upload the procedures and documents behind a workflow. Gemini identifies missing decision criteria, cites the relevant passages, and proposes a question for the task owner. Once the owner approves the clarification, Judgment Transfer applies the approved conditions and compares the results for the same cases.

[Open Judgment Transfer](https://judgment-transfer-unql76xapq-an.a.run.app/?lang=en) · [Open the expense walkthrough](https://judgment-transfer-unql76xapq-an.a.run.app/assets/demo/index.html?lang=en) · [日本語](README_ja.md)

The public application and this repository’s application source are **v1.0.98**. The Grand Finale also includes a locally recorded contractor invoice walkthrough. [Release and source verification](docs/distribution.md)

## How it works

1. **Start with the documents.** Upload a policy and supporting records. Gemini reviews the materials and cites the passages that need clarification.
2. **Record the owner’s decision.** The owner adds the missing condition and approves a specific version. The approval record includes who approved it and when.
3. **Compare the same cases.** The shared rule engine applies each approved version to the same confirmed facts and starting states. The comparison shows what changed, why, and who acts next.

## Grand Finale walkthrough

### 1. Find the missing condition

The expense policy covers receipts issued to the company. Gemini points to line 10 and asks when a receipt addressed to the employee can be accepted.

[![Gemini’s question about an employee-addressed hotel receipt, alongside line 10 of the expense policy and the task owner’s explanation](docs/screenshots/01-missing-rule.jpg)](https://judgment-transfer-unql76xapq-an.a.run.app/assets/demo/index.html?lang=en#1)

### 2. Compare the four claims

After the task owner approves the clarification, document checks are complete for two of the four claims. Sam Rivera’s **$348** claim is the only one that changes. It is ready for the manager’s decision.

[![Comparison of the same four claims before and after clarification, with Sam Rivera selected](docs/screenshots/02-verify-change.jpg)](https://judgment-transfer-unql76xapq-an.a.run.app/assets/demo/index.html?lang=en#2)

| Claim | Original conditions | With approved guidance |
|---|---|---|
| Alex Morgan | Document check complete | Document check complete |
| Sam Rivera | On hold | Document check complete; manager approval pending |
| Jordan Chen | Awaiting a receipt | Awaiting a receipt |
| Taylor Brooks | Manager’s decision on changed stay pending | Manager’s decision on changed stay pending |

Two additional claims were kept out of the rule-setting cases. Casey Lee’s **$276** passed the document checks. Jamie Patel’s **$424** claim was returned for correction because the receipt showed **$264** paid by the employee and **$160** prepaid by the company.

The six claims produced **10 matching decisions** in a recheck against the published results. A separate document-reading check changed only the employee payment line from **$348 to $349**. Gemini surfaced the resulting **$1 difference** with an evidence reference.

[Published comparison data](https://judgment-transfer-unql76xapq-an.a.run.app/api/v1/demo/expense) · [Additional cases](https://judgment-transfer-unql76xapq-an.a.run.app/assets/demo/index.html?lang=en#3) · [Screenshot details](docs/screenshots/README.md)

### 3. Apply it to contractor invoices

The Grand Finale also shows Judgment Transfer pairing a service agreement with an invoice, reading the original documents and applying the task owner’s calendar-day rule for a partial first month. **¥90,000 × 15 ÷ 30 = ¥45,000**, so the invoice can proceed to draft journal review. A second invoice is **¥667** above its calculated amount and stays on hold for a person to review. The screenshots are from the locally recorded workflow.

![Contractor invoice review showing the matching ¥45,000 amount and readiness for draft journal review](docs/screenshots/04-contractor-invoice-en.jpg)

## Architecture

The diagram shows the current approved-workflow path on Google Cloud.

```mermaid
flowchart TD
    USER["Task owner · browser"]

    subgraph CLOUD["Google Cloud"]
        subgraph RUN["Cloud Run · Python / Flask"]
            API["Web interface and API"]
            PREP["Material review and guidance preparation"]
            GATE["Approval and version checks"]
            ENGINE["Approved-rule engine and executor"]
            DATA["Evidence and record storage"]

            API -->|"Materials, explanations and cases"| PREP
            PREP -->|"Validated proposals"| GATE
            API -->|"Human approval and confirmed facts"| GATE
            GATE -->|"Approved conditions and case state"| ENGINE
            PREP <--> DATA
            GATE <--> DATA
            ENGINE -->|"Atomic case state and receipt"| DATA
            DATA -->|"Saved results, comparisons and history"| API
        end

        GEMINI["Gemini · global"]
        FIRESTORE[("Firestore Native")]
        FILES[("Private Cloud Storage")]

        PREP <-->|"Google GenAI SDK"| GEMINI
        DATA <-->|"Versions, approvals, runs and traces"| FIRESTORE
        DATA <-->|"Source files"| FILES
        FILES -.->|"Image and video URI input"| GEMINI
    end

    USER <-->|"HTTPS"| API

    classDef interface fill:#244E95,color:#FFFFFF,stroke:#244E95
    classDef application fill:#F8F9FB,color:#2E426B,stroke:#244E95
    classDef approval fill:#F8FAFC,color:#406783,stroke:#406783,stroke-width:2px
    classDef managed fill:#FFFFFF,color:#2E426B,stroke:#244E95
    class USER,API interface
    class PREP,ENGINE,DATA application
    class GATE approval
    class GEMINI,FIRESTORE,FILES managed
```

### Technology stack

| Component | Role |
|---|---|
| Gemini through the Google GenAI SDK | Material review, questions and workflow or guidance proposals |
| Cloud Run · Python 3.12 / Flask / vanilla JavaScript | Application, browser interface and shared approved-rule engine |
| Firestore Native | Versioned workflows, approvals, runs and history; atomic case-state and receipt updates |
| Private Cloud Storage | Source files and evidence tied to the recorded versions |

[Architecture details and implementation map](docs/architecture.md)

## Try your own workflow

Open the application, enter the work and intended result, add the material or task owner’s explanation, and select **Organize the work**. Review the evidence and proposed conditions before trying them on cases.

[English setup and operation](START_HERE.md) · [日本語の操作ガイド](START_HERE_ja.md)

## Repository

| Path | Contents |
|---|---|
| [app/](app/) | Cloud Run application, approved-rule engine, browser UI and evidence viewer |
| [tests/](tests/) | Local tests for file admission, citation accuracy, approvals and retries |
| [docs/](docs/) | Architecture, distribution and screenshots |
| [evaluation/](evaluation/) | Original evaluation protocol and recorded results |

[Distribution notes](docs/distribution.md) · [Change history](CHANGELOG.md) · [SOLIFAN](https://www.solid-fdn.co.jp/)
