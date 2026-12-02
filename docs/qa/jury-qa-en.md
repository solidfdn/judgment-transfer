# Judgment Transfer | How to use JT and check a decision

[English](jury-qa-en.md) · [日本語](jury-qa-ja.md)

These 32 questions cover reading documents, approving conditions, comparing cases and checking the records behind a decision. Each answer opens in JT with its supporting sources.

[Browse all 260 questions by topic](https://judgment-transfer-unql76xapq-an.a.run.app/help/questions?lang=en)

- [The handover](#q01)
- [Reading the source documents](#q05)
- [Four claims, one changed decision](#q09)
- [Approval and execution on Google Cloud](#q13)
- [What the tests establish](#q17)
- [Applying JT to another workflow](#q21)
- [When two cases look alike](#q25)
- [What can the system decide?](#q29)

## The handover

<a id="q01"></a>

### Q01. Can Gemini find a decision rule that the procedure never states?

**In a live test, Gemini spotted a case the written rule did not cover.** The policy covered receipts billed to the company. Rowan Ellis’s $286 hotel receipt was billed to Rowan. Gemini cited policy line 3 and receipt page 2 and asked how the travel desk should handle an employee’s receipt. After the missing condition was added, Gemini cited the new line and asked no questions.

[Open the answer and its sources in JT](https://judgment-transfer-unql76xapq-an.a.run.app/help/?lang=en&answer=Q01#ask-jt)

<a id="q02"></a>

### Q02. Whose judgment does JT help pass on?

**It helps an experienced colleague pass an unwritten decision on to the next reviewer.** The task owner explains when an exception is acceptable. Gemini helps draft the rule. A designated person approves it, and JT applies that version to confirmed case facts. In the expense workflow, the manager still decides whether to approve spending.

[Open the answer and its sources in JT](https://judgment-transfer-unql76xapq-an.a.run.app/help/?lang=en&answer=Q02#ask-jt)

<a id="q03"></a>

### Q03. When does Gemini read the files, and when am I viewing saved results?

**Upload the policy and claim PDF, then select “Organize the work” to start a new Gemini review.** The questions and citations come from that request. In the four-claim comparison you can inspect the saved decisions and their original evidence. The contractor-invoice video shows a separate workflow recorded locally.

[Open the answer and its sources in JT](https://judgment-transfer-unql76xapq-an.a.run.app/help/?lang=en&answer=Q03#ask-jt)

<a id="q04"></a>

### Q04. Why use JT alongside a document assistant or a rules engine?

**JT lets the next reviewer test what changed after an expert explained an exception.** They can open the cited passage, see which version a person approved, and test the original and revised rules on the same cases. That shows which cases can move forward and which still need a person.

[Open the answer and its sources in JT](https://judgment-transfer-unql76xapq-an.a.run.app/help/?lang=en&answer=Q04#ask-jt)

[Open JT](https://judgment-transfer-unql76xapq-an.a.run.app/?lang=en) · [Public implementation](../../README.md)

## Reading the source documents

<a id="q05"></a>

### Q05. Which files can a reviewer upload?

**JT accepts text, PDFs with selectable text, images and short videos.** The workflow-material limit is five files and 20 MiB in total. A PDF can contain up to ten pages and an MP4 up to 60 seconds. For a scanned PDF, upload the relevant page as a PNG or JPEG.

[Open the answer and its sources in JT](https://judgment-transfer-unql76xapq-an.a.run.app/help/?lang=en&answer=Q05#ask-jt)

<a id="q06"></a>

### Q06. What did Gemini read on Sam’s receipt? Could it spot a $1 change?

**The claim shows $348. Page 2 identifies Sam as the guest and addressee and records his $348 payment.** Sam’s demo policy explicitly tells the reviewer on line 10 to ask the owner about employee-addressed receipts. In a separate reading test, the claim stayed at $348 and the payment on the receipt changed to $349. Gemini flagged the $1 difference and cited the correction rule on policy line 8.

[Open the answer and its sources in JT](https://judgment-transfer-unql76xapq-an.a.run.app/help/?lang=en&answer=Q06#ask-jt)

<a id="q07"></a>

### Q07. Was Gemini prompted to look at the name on the receipt?

**The request was simply to check the claim before it went to the expense manager.** Two fresh workspaces used the same claim and request. Gemini’s question on the original policy was “How should the Travel Desk handle a receipt made out to the individual employee rather than 'Alder Quay Operations'?” The second policy added one sentence covering employee receipts.
Company receipts only: Questions: 1, What Gemini cited: Policy line 3 and page 2 of Rowan Ellis’s claim PDF
Employee receipts covered: Questions: 0, What Gemini cited: Policy line 3 and the new employee-receipt clause on line 6

[Open the answer and its sources in JT](https://judgment-transfer-unql76xapq-an.a.run.app/help/?lang=en&answer=Q07#ask-jt)

| Policy version | Questions | What Gemini cited |
| --- | --- | --- |
| Company receipts only | 1 | Policy line 3 and page 2 of Rowan Ellis’s claim PDF |
| Employee receipts covered | 0 | Policy line 3 and the new employee-receipt clause on line 6 |

<a id="q08"></a>

### Q08. Can a correct citation still support a wrong interpretation?

**Yes. A valid reference tells the reviewer where to look.** JT checks the source version and location, such as the quoted text on a PDF page or the time range in a video. The reviewer checks the meaning against the original, including who paid, and confirms the facts before applying the rule.

[Open the answer and its sources in JT](https://judgment-transfer-unql76xapq-an.a.run.app/help/?lang=en&answer=Q08#ask-jt)

[Rowan’s review record](rowan-review.json) · [Policy, line 10](../../app/web/samples/expense_policy.txt#L10) · [Sam’s receipt, page 2](https://judgment-transfer-unql76xapq-an.a.run.app/assets/samples/receipts/USD-261002.pdf#page=2) · [The $1 reading test](../../docs/screenshots/06-changed-amount-en.jpg) · [File formats and limits](https://judgment-transfer-unql76xapq-an.a.run.app/help/materials?lang=en) · [Original claim and receipt](AQ-4176.pdf)

The $286 comparison uses SOLIFAN’s first-review outputs and Vertex AI traces from 2 December 2026.

## Four claims, one changed decision

<a id="q09"></a>

### Q09. What condition did the owner add?

**An employee-addressed receipt is acceptable when the claimant is both the addressee and the guest.** The approved stay dates must match. The receipt must state what the employee actually paid, mark it as paid, and support the amount claimed. An unexplained date change still goes to the manager.

[Open the answer and its sources in JT](https://judgment-transfer-unql76xapq-an.a.run.app/help/?lang=en&answer=Q09#ask-jt)

<a id="q10"></a>

### Q10. What changed when you applied the clarification?

**Only Sam advanced. Two of the four claims were ready for the manager, up from one.**

[Open the answer and its sources in JT](https://judgment-transfer-unql76xapq-an.a.run.app/help/?lang=en&answer=Q10#ask-jt)

| Claimant | Before the clarification | After the clarification |
| --- | --- | --- |
| Alex Morgan | Ready for manager review | Ready for manager review |
| Sam Rivera | On hold for an acceptance rule | Ready for manager review |
| Jordan Chen | Booking confirmation only | Still waiting for the hotel receipt |
| Taylor Brooks | Changed stay requires review | Manager must decide on the date change |

<a id="q11"></a>

### Q11. Did the rule work on cases held back when it was written?

**Casey’s $276 claim passed the document check. Jamie’s $424 claim went back for correction.** Jamie paid $264 and the company prepaid $160. The hotel bill totaled $424. Only $264 was Jamie’s own expense.

[Open the answer and its sources in JT](https://judgment-transfer-unql76xapq-an.a.run.app/help/?lang=en&answer=Q11#ask-jt)

<a id="q12"></a>

### Q12. What happens if evidence is missing or approved rules conflict?

**JT holds the case when it lacks a fact required by the approved rule.** It also holds when two rules at the same priority call for different actions. A known discrepancy can go back for correction when an approved rule covers it. The decision record shows the reason.

[Open the answer and its sources in JT](https://judgment-transfer-unql76xapq-an.a.run.app/help/?lang=en&answer=Q12#ask-jt)

[Four-claim comparison](https://judgment-transfer-unql76xapq-an.a.run.app/assets/demo/index.html?lang=en#2) · [Two additional claims](https://judgment-transfer-unql76xapq-an.a.run.app/assets/demo/index.html?lang=en#3) · [Six-claim recheck](../../evaluation/finale-recheck.md)

## Approval and execution on Google Cloud

<a id="q13"></a>

### Q13. How do the Google Cloud services work together?

**Cloud Run hosts the workspace, review worker and rule engine.** Cloud Storage holds the original files in a private bucket. Cloud Tasks queues the review. Gemini 3.5 Flash on Vertex AI reads the material and helps draft the conditions. Firestore in Native mode records approved versions, case states and execution receipts.

[Open the answer and its sources in JT](https://judgment-transfer-unql76xapq-an.a.run.app/help/?lang=en&answer=Q13#ask-jt)

<a id="q14"></a>

### Q14. Who approves a proposed rule? What if the source changes?

**The designated approver reviews a specific version of the proposal.** The task owner checks the evidence and can send a separate approval link. JT records the approver, time and version. It checks the source fingerprints and current version before an action is committed. Changed evidence requires renewed review. Earlier approved versions remain available for comparison.

[Open the answer and its sources in JT](https://judgment-transfer-unql76xapq-an.a.run.app/help/?lang=en&answer=Q14#ask-jt)

<a id="q15"></a>

### Q15. If a request is retried, how do you avoid two conflicting records?

**The same upload request can return its original receipt.** For an approved action, JT checks the current case state before writing. Firestore saves the new state and its execution receipt together in one transaction. The receipt links the outcome to the approved rule and evidence version.

[Open the answer and its sources in JT](https://judgment-transfer-unql76xapq-an.a.run.app/help/?lang=en&answer=Q15#ask-jt)

<a id="q16"></a>

### Q16. Who can see the documents, and what would a customer deployment require?

**The original files are private.** Access to a workspace is tied to the browser session that created it. An approval link covers a specific proposal. The Google Cloud edition uses Vertex AI’s global model location. Before using customer records, agree on identity and access controls, retention periods and permitted processing locations with the customer.

[Open the answer and its sources in JT](https://judgment-transfer-unql76xapq-an.a.run.app/help/?lang=en&answer=Q16#ask-jt)

[Cloud architecture](../../docs/architecture.md) · [Approval workflow](https://judgment-transfer-unql76xapq-an.a.run.app/help/approval?lang=en) · [Approved-rule engine](../../app/approved_execution.py)

## What the tests establish

<a id="q17"></a>

### Q17. What does “10 out of 10” measure?

**Ten rule outcomes matched the reference decisions across six expense claims.** The v1.0.98 recheck used the same four claims before and after clarification, plus two additional claims. It reused the owner’s recorded guidance and human-checked facts with a test approval. The rule engine made zero model calls for those ten decisions.

[Open the answer and its sources in JT](https://judgment-transfer-unql76xapq-an.a.run.app/help/?lang=en&answer=Q17#ask-jt)

<a id="q18"></a>

### Q18. Did structured rules outperform giving Gemini the same expert explanation?

**In the v1.0.15 benchmark, each method was tested three times on 24 cases.** The model correctly completed 33.3% of cases autonomously using the source material alone. Adding the expert’s text raised that rate to 66.7%. Applying JT’s structured rules reached the same 66.7%. All attempts counted. The rules also make it possible to trace and replay a decision using the approved version.

[Open the answer and its sources in JT](https://judgment-transfer-unql76xapq-an.a.run.app/help/?lang=en&answer=Q18#ask-jt)

<a id="q19"></a>

### Q19. How can the team check what the next reviewer understood?

**The next reviewer decides a fresh case and gives a reason before seeing JT’s result.** They receive the case facts, the approved procedure and its cited passages. JT compares their chosen action with the action the approved rule gives for that case. The task owner reads their reason alongside the source to see whether they relied on the same condition.

[Open the answer and its sources in JT](https://judgment-transfer-unql76xapq-an.a.run.app/help/?lang=en&answer=Q19#ask-jt)

<a id="q20"></a>

### Q20. What did the live reading test cost, and how long did it take?

**The two $286 document reviews together used an estimated US$0.0482 in model usage.** From submitting the review to observing completion, the two runs took 9.58 and 9.60 seconds. The estimate covers model tokens for those two requests. Hosting, storage and other cloud charges are separate. Applying an approved rule to confirmed facts adds no model call.

[Open the answer and its sources in JT](https://judgment-transfer-unql76xapq-an.a.run.app/help/?lang=en&answer=Q20#ask-jt)

[Six-claim recheck](../../evaluation/finale-recheck.md) · [Three-way benchmark](../../evaluation/EVALUATION_REPORT.md) · [Handover workflow](../../app/web/handoff/owner.js)

The timing and token-cost estimates come from SOLIFAN’s live review records, 2 December 2026.

## Applying JT to another workflow

<a id="q21"></a>

### Q21. How can JT be used outside employee expenses?

**In one example, a team checked a contractor’s invoice against the fee in the contract.** The owner approved calendar-day proration for a mid-month start. The matching invoice moved to draft journal review. A second invoice requested ¥34,000 against a calculated ¥33,333. That ¥667 difference kept it on hold for review.
¥90,000 × 15 ÷ 30 = ¥45,000

[Open the answer and its sources in JT](https://judgment-transfer-unql76xapq-an.a.run.app/help/?lang=en&answer=Q21#ask-jt)

¥90,000 × 15 ÷ 30 = ¥45,000

<a id="q22"></a>

### Q22. What would another team need to bring?

**Start with one recurring decision, its source documents, a few cases and someone who owns the rule.** Each team defines the facts and permitted actions for the shared rule engine. The public invoice-routing kit is available to try a second workflow.

[Open the answer and its sources in JT](https://judgment-transfer-unql76xapq-an.a.run.app/help/?lang=en&answer=Q22#ask-jt)

<a id="q23"></a>

### Q23. What happens when many reviewers submit documents at once?

**Cloud Tasks queues the requests, and reviewers can reopen their saved request in the same browser.** In a v1.0.84 test, all 50 simultaneous material reviews completed and passed source-reference checks. The 95th-percentile completion time was about 68 seconds. This measured the review stage under that load.

[Open the answer and its sources in JT](https://judgment-transfer-unql76xapq-an.a.run.app/help/?lang=en&answer=Q23#ask-jt)

<a id="q24"></a>

### Q24. What workflow is a good pilot, and how can a team measure the benefit?

**Start with a workflow where colleagues keep asking one experienced person about the same exception.** Set aside cases while preparing the rule, then compare the next reviewer’s decisions on those cases with the agreed outcomes. Track unnecessary escalations, cases passed in error, the reviewer’s time and the time the experienced colleague spends explaining the rule.

[Open the answer and its sources in JT](https://judgment-transfer-unql76xapq-an.a.run.app/help/?lang=en&answer=Q24#ask-jt)

[Invoice comparison](../../docs/screenshots/07-invoice-on-hold-en.jpg) · [Invoice-routing starter kit](https://judgment-transfer-unql76xapq-an.a.run.app/help/starter-kits/invoice-routing?lang=en) · [50-request test](https://medium.com/@okada.shinji/designing-and-validating-judgment-transfer-3eff7c8b5069)

## When two cases look alike

<a id="q25"></a>

### Q25. What if an expert advances one case but holds a similar one?

**JT can ask what led the same reviewer to treat the two cases differently.** The reviewer selects two cases where JT originally gave the same decision, records their own different actions, and confirms both observations came from the same person. Gemini can select a difference to ask about. For repeated invoice numbers, JT can ask whether the two records refer to different deliveries.

[Open the answer and its sources in JT](https://judgment-transfer-unql76xapq-an.a.run.app/help/?lang=en&answer=Q25#ask-jt)

<a id="q26"></a>

### Q26. What if the recorded facts are identical?

**JT asks what other information the reviewer used.** In the two-case comparison, the reviewer may have consulted a delivery note or a message that nobody recorded. The question gives them a way to identify that source before anyone proposes a condition.

[Open the answer and its sources in JT](https://judgment-transfer-unql76xapq-an.a.run.app/help/?lang=en&answer=Q26#ask-jt)

<a id="q27"></a>

### Q27. Does saving an expert’s answer immediately change a case?

**Saving a draft leaves the approved rule in force.** A local v1.0.99 test used the normal API to replay two invoices with repeated numbers. Both stayed on hold before and after the explanation was saved as a draft. The same two cases were replayed again after the draft was approved for testing.

[Open the answer and its sources in JT](https://judgment-transfer-unql76xapq-an.a.run.app/help/?lang=en&answer=Q27#ask-jt)

<a id="q28"></a>

### Q28. Which invoice moved after approval?

**Only the invoice for a different, verified delivery went to the approval queue.** Both had a verified supplier and delivery, a repeated invoice number and a staged-billing agreement. One referred to a different delivery from the previous invoice. The other referred to the same delivery and stayed on hold. Finance retains payment authority.

[Open the answer and its sources in JT](https://judgment-transfer-unql76xapq-an.a.run.app/help/?lang=en&answer=Q28#ask-jt)

[Two-case comparison](../../app/contrast_question.py) · [Invoice approval test](../../tests/test_contrast_question.py) · [Approved-rule engine](../../app/approved_execution.py)

## What can the system decide?

<a id="q29"></a>

### Q29. What level of model confidence lets a case proceed?

**The approved rule determines whether confirmed facts are sufficient.** For Sam, a confident reading of his name alone cannot complete the check. The approved version also requires the stay dates, guest, paid status and employee-paid amount to match. With the same approved version, facts and starting state, the rule engine gives the same next action.

[Open the answer and its sources in JT](https://judgment-transfer-unql76xapq-an.a.run.app/help/?lang=en&answer=Q29#ask-jt)

<a id="q30"></a>

### Q30. Can the claim amount match while the receipt still needs checking?

**Yes. An employee pays $184.75 and the company prepays $75.25. Together they paid $260.** If the final receipt says $220, a $40 difference remains even though the claim matches the employee’s payment. The published expense rule completed document checks in this test. A local improvement held the case once the source confirmed two payers and no adjustments.

[Open the answer and its sources in JT](https://judgment-transfer-unql76xapq-an.a.run.app/help/?lang=en&answer=Q30#ask-jt)

<a id="q31"></a>

### Q31. How can I check Sam’s result and try a fresh reading?

**Open the four-claim comparison, choose Sam and inspect the receipt and the owner’s explanation.** To test a fresh reading, open a new workspace, upload the procedure and claim PDF, then choose “Organize the work.” The public starter kits include files you can use. Compare the question with the source passages it cites.

[Open the answer and its sources in JT](https://judgment-transfer-unql76xapq-an.a.run.app/help/?lang=en&answer=Q31#ask-jt)

<a id="q32"></a>

### Q32. Can a team keep its documents on premises?

**The Lenovo ThinkEdge SE100 edition can read new material locally with OpenVINO on its CPU after setup.** The source documents, approved rules and decision records stay on the device. The Google Cloud edition reads documents with Gemini on Vertex AI.

[Open the answer and its sources in JT](https://judgment-transfer-unql76xapq-an.a.run.app/help/?lang=en&answer=Q32#ask-jt)

[Cloud architecture](../../docs/architecture.md) · [Four-claim comparison](https://judgment-transfer-unql76xapq-an.a.run.app/assets/demo/index.html?lang=en#2) · [On-device edition](../../platforms/thinkedge-se100/README_en.md)
