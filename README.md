# Judgment Transfer — by SOLIFAN

[日本語](README_ja.md)

**How does the next person know when to proceed and when to ask?** A procedure may say how to check a hotel receipt and still leave out what to do when it is addressed to the employee. Judgment Transfer helps a task owner make that judgment explicit. Gemini reads the source material, points to the gap and proposes conditions. A person approves a version. The team can then see exactly which decisions change when those conditions are applied to the same cases.

[Watch the English demo (3:59)](https://drive.google.com/file/d/1z53xQyP8T3pYBsWoVjkbaXM0YK1THop2/view?usp=sharing) · [Inspect the evidence](#what-the-evidence-shows)

Access to the live Judgment Transfer application is restricted following the conclusion of the Google Cloud AI Builder Cup 2026. If you would like to see it in operation, please [contact SOLIFAN](https://www.solid-fdn.co.jp/en/#contact) to arrange an individual demonstration.

## Deployment options

Judgment Transfer has two implementations built around the same process: clarify decisions from source documents, obtain approval for the conditions, and compare decisions on the same cases.

| Deployment | Where the work takes place |
| --- | --- |
| Google Cloud | Cloud Run, Cloud Tasks, private Cloud Storage and Firestore support the hosted workspace. Gemini on Vertex AI reviews source material and proposes conditions. |
| [Lenovo ThinkEdge SE100](https://github.com/solifan-llc/judgment-transfer-se100/blob/main/README_en.md) | A local AI model reads source material on the SE100. The approved-rule engine, original documents, approvals and case history stay within the organization's network. |

SOLIFAN works with each organization to determine the deployment and operating conditions appropriate for its workflow and information-handling requirements. [See the SE100 verification results](https://github.com/solifan-llc/judgment-transfer-se100/blob/main/VERIFICATION.md) · [Google Cloud development record](https://www.solid-fdn.co.jp/en/readinessops/judgment-transfer-development.html) · [Discuss your workflow](https://www.solid-fdn.co.jp/en/#contact)

## What the evidence shows

| Question | What happened | Open the evidence |
|---|---|---|
| Can Gemini find an exception that the procedure leaves unstated? | We asked Gemini to check Rowan Ellis’s hotel claim before it went to the expense manager. It cited policy line 3 (company receipts) and receipt page 2 (billed to Rowan), then asked how to handle the gap. With the same claim in a fresh workspace and one sentence added to the policy, the question count fell from one to zero. | [Original policy](docs/qa/rowan-travel-procedure-original.txt) · [Revised policy](docs/qa/rowan-travel-procedure-clarified.txt) · [Claim and receipt](docs/qa/AQ-4176.pdf) · [Both review records](docs/qa/rowan-review.json) |
| Whose decision changed after the owner clarified the rule? | Of the same four claims, only Sam’s moved from hold to ready for manager review. Of two additional claims held back when the rule was written, one passed the document check and one went back for correction. | [Before and after](docs/screenshots/02-verify-change.jpg) · [Six-claim recheck](evaluation/finale-recheck.md) |
| Could Gemini detect a change in the receipt itself? | In a separate reading test, the claim stayed at $348 and the employee payment on the receipt changed to $349. Gemini flagged the $1 discrepancy and cited policy line 8. | [Original claim and receipt](app/web/samples/receipts/USD-261002.pdf) · [Changed-amount review](docs/screenshots/06-changed-amount-en.jpg) |

## How JT handles an expense claim

### From the receipt to the owner’s decision

In a new workspace, the task owner adds the expense policy as a text file and the claim and hotel receipt as a PDF, then selects **Organize the work**.

![The policy and supporting PDF uploaded in the workspace before material review](docs/screenshots/00-uploaded-documents.jpg)

Sam Rivera claims **$348**. His hotel receipt shows that he paid the full amount, but it is in his own name. Line 10 of this demo policy explicitly tells the reviewer to ask the owner how to handle an employee-addressed receipt. Gemini cites that line and asks which conditions would make Sam’s receipt acceptable. [Read the policy at line 10](app/web/samples/expense_policy.txt#L10) · [See Sam’s claim and receipt (PDF)](app/web/samples/receipts/USD-261002.pdf)

![Gemini’s recorded question about Sam’s receipt, the cited policy passage and the task owner’s answer](docs/screenshots/01-missing-rule.jpg)

The owner confirms that the addressee and guest must match the claimant, the stay dates must match the approved dates, and the employee’s payment must be stated and marked paid. JT records the approver, time and version. [Approval record](docs/screenshots/02-approved-guidance.jpg)

### What changed for the same four claims?

Sam’s claim is the only one that moves. Document checks are complete for **two claims, up from one**. The manager still decides whether to approve the expense.

![The same four claims before and after the owner’s clarification, with Sam’s change selected](docs/screenshots/02-verify-change.jpg)

| Claimant | Original instructions | After clarification |
|---|---|---|
| Alex Morgan | Documents verified | Documents verified |
| Sam Rivera | On hold | Documents verified, ready for the manager |
| Jordan Chen | Receipt required | Receipt required |
| Taylor Brooks | Changed stay requires a manager’s decision | Still requires the manager’s decision |

Jordan’s replacement attachment is a booking confirmation. JT checked it separately against both rule versions. On two further claims held back when the rule was set, Casey Lee’s **$276** passed. Jamie Patel claimed **$424**. The receipt shows **$264** paid by Jamie and **$160** prepaid by the company, so the claim went back for correction. [Compare the four claims](docs/screenshots/02-verify-change.jpg) · [Review the two additional cases](evaluation/finale-recheck.md)

The v1.0.98 recheck used the approved explanation and confirmed case facts. The new run matched the published example on **all 10 decisions** across four claims before clarification, the same four afterward, and two new claims. [How the 10 decisions were checked](evaluation/finale-recheck.md) · [How to upload materials](START_HERE.md)

### Contractor invoices

A contractor started mid-month. The agreement gives a monthly fee but leaves the first month’s calculation open. In this example, recorded in a local workspace, the owner approves calendar-day proration. The first invoice matches **¥90,000 × 15 ÷ 30 = ¥45,000** and moves to draft journal review. A second invoice asks for ¥34,000 against a calculated ¥33,333. The **¥667 difference** keeps that invoice on hold. [See the second invoice](docs/screenshots/07-invoice-on-hold-en.jpg)

![The contractor invoice and agreement match at ¥45,000, and the record is ready for draft journal review](docs/screenshots/04-contractor-invoice-en.jpg)

The invoice-routing example includes a procedure, case files and the task owner’s explanation of when to send an invoice to Finance for approval. [Invoice-routing source materials](app/fixtures/invoice_routing/) · [Browse all walkthrough screenshots](docs/screenshots/README.md)

## Architecture

Gemini helps turn source material into a proposed rule. Once approved, the shared rule engine applies that version to confirmed facts. It can complete a document check, return a claim or hold it for a person. These actions update the practice workspace.

```mermaid
flowchart TD
    UI["Task owner · Cloud Run workspace"] -->|"Upload source files"| FILES[("Private Cloud Storage")]
    UI -->|"Organize the work"| QUEUE["Cloud Tasks"]
    QUEUE -->|"Dispatch review"| REVIEW["Cloud Run · material review"]
    REVIEW <-->|"Read evidence and propose conditions"| GEMINI["Gemini on Vertex AI"]
    FILES -.->|"Image and video URIs"| GEMINI
    REVIEW -->|"Citations and draft"| UI
    UI -->|"Approve a version and confirm facts"| ENGINE["Cloud Run · approved-rule engine"]
    ENGINE -->|"Commit case state and execution receipt together"| DB[("Firestore Native")]
    classDef action fill:#F8F9FB,color:#244E95,stroke:#244E95
    classDef service fill:#F8FAFC,color:#406783,stroke:#406783
    class UI,REVIEW,ENGINE action
    class FILES,QUEUE,GEMINI,DB service
```

Open Ask JT from the workspace. Look up how approvals work, see why a case was held, or change the facts in a practice case to compare the two decisions. The answer links to the version of the source it cites. The Python/Flask backend checks approvals and evidence versions before a case can advance. Firestore retains versions, approvals and execution history. [Architecture and code map](docs/architecture.md) · [Release verification](docs/distribution.md) · [SOLIFAN’s development notes](https://www.solid-fdn.co.jp/en/readinessops/judgment-transfer-development.html)

A new workflow supplies its own fields, conditions and actions to the same engine. A team can start with one task, have its owner approve the conditions, and test them on additional cases before handing the work to someone else. [Workflow contract](app/contracts/jt_contracts.schema.json)

The Singapore Grand Finale guide (v1.0.106) answers 31 questions and links to the policies, receipts and verification records used in the demonstration. [English PDF](docs/qa/JT_Singapore_Jury_QA_EN.pdf) · [Read the questions and follow their sources](docs/qa/jury-qa-en.md)

## Capacity and a first pilot

In a v1.0.84 load test, all 50 simultaneous material reviews completed and passed source-reference checks. The 95th-percentile completion time for the review stage was about 68 seconds. [What the load test measured](docs/qa/jury-qa-en.md#q23)

For a pilot, pick a recurring exception that reviewers take to the same experienced colleague. Use cases on which reviewers disagreed to clarify the rule, and set cases aside for the next reviewer. Compare their decisions with the agreed outcomes. Count cases passed in error and unnecessary escalations, and record time spent by both the reviewer and the colleague explaining the exception. [Pilot measures](docs/qa/jury-qa-en.md#q24)

[Product Q&A](docs/qa/product-qa-en.md) · [Operation and local setup](START_HERE.md) · [Application source](app/) · [Tests](tests/) · [Original evaluation](evaluation/EVALUATION_REPORT.md) · [SOLIFAN](https://www.solid-fdn.co.jp/en/)
