# Judgment Transfer | Product Q&A

[English](product-qa-en.md) · [日本語](product-qa-ja.md)

Explore 260 questions about using JT, applying approved rules and checking the results. Select a question to see its answer and supporting material in JT.

[Browse questions by topic in JT](https://judgment-transfer-unql76xapq-an.a.run.app/help/questions?lang=en) · [Ask JT a question](https://judgment-transfer-unql76xapq-an.a.run.app/help/?lang=en#ask-jt)

## Contents

- [What JT does and where to use it](#basics) (5)
- [Start or resume work](#workspace) (22)
- [Upload files and check cited evidence](#materials) (28)
- [Write and test decision rules](#rules) (15)
- [Approve and apply rules](#approvals) (20)
- [Hand over decisions and compare case histories](#handover) (18)
- [Check receipts against expense claims](#expense-rules) (9)
- [Compare decisions on four expense claims](#expense-four) (38)
- [Try the expense rules on two more claims](#expense-holdout) (21)
- [Check a key return](#keys) (20)
- [Route invoices and check contractor fees](#invoices) (30)
- [Check test results, time and cost](#evidence) (20)
- [Set up JT and manage data and budgets](#deployment) (14)
<a id="jury"></a>

<a id="basics"></a>

## What JT does and where to use it

<a id="q02"></a>

### [Q02 · Whose judgment does JT help pass on?](https://judgment-transfer-unql76xapq-an.a.run.app/help/?lang=en&answer=Q02#ask-jt)

JT helps someone taking over a job decide when they can proceed and when to ask an experienced colleague. For example, an expense reviewer may need to know whether an employee-addressed receipt can go to the manager. The task owner explains the conditions, a designated person approves them, and the next reviewer can check the conditions and their source. The manager still approves spending.

**Sources** [How an approved version is applied](https://github.com/solidfdn/judgment-transfer/blob/235425cad2a3669573c23bae12e4ce6b784effdc/docs/architecture.md#L21-L27)

<a id="q04"></a>

### [Q04 · Why use JT alongside a document assistant or a rules engine?](https://judgment-transfer-unql76xapq-an.a.run.app/help/?lang=en&answer=Q04#ask-jt)

JT shows which decisions change when an experienced person explains an exception. Gemini brings the relevant passages together and asks about the gap. Once the explanation is approved, JT applies the original and revised rules to the same confirmed facts. In the four-claim comparison only Sam moved to manager review. Jordan still needed a receipt, and Taylor’s changed stay still needed a manager’s decision.

**Sources** [How an approved version is applied](https://github.com/solidfdn/judgment-transfer/blob/235425cad2a3669573c23bae12e4ce6b784effdc/docs/architecture.md#L21-L27) · [Case-by-case results and test conditions](https://github.com/solidfdn/judgment-transfer/blob/235425cad2a3669573c23bae12e4ce6b784effdc/evaluation/finale-recheck.md#L11-L26)

<a id="q21"></a>

### [Q21 · How can JT be used outside employee expenses?](https://judgment-transfer-unql76xapq-an.a.run.app/help/?lang=en&answer=Q21#ask-jt)

In one example, a team checked a contractor’s invoice against the fee in the contract. The owner approved calendar-day proration for a mid-month start. The matching invoice moved to draft journal review. A second invoice requested ¥34,000 against a calculated ¥33,333. That ¥667 difference kept it on hold for review.

¥90,000 × 15 ÷ 30 = ¥45,000

**Sources** [Contractor invoice demonstration](https://github.com/solidfdn/judgment-transfer/blob/235425cad2a3669573c23bae12e4ce6b784effdc/docs/screenshots/README.md#L32-L38)

<a id="q22"></a>

### [Q22 · What would another team need to bring?](https://judgment-transfer-unql76xapq-an.a.run.app/help/?lang=en&answer=Q22#ask-jt)

Start with one recurring decision, its source documents, a few cases and someone who owns the rule. Each team defines the facts and permitted actions for the shared rule engine. The public invoice-routing kit is available to try a second workflow.

**Sources** [Question and answer · Q22](jury-qa-en.md#q22)

<a id="q24"></a>

### [Q24 · What workflow is a good pilot, and how can a team measure the benefit?](https://judgment-transfer-unql76xapq-an.a.run.app/help/?lang=en&answer=Q24#ask-jt)

Start where similar cases have led to different decisions or the same exception keeps going back to one person. Agree on reference decisions and reasons with the owner. Set aside cases before writing the rule. Compare the current handover with JT on comparable cases each successor has not seen. Count cases passed in error and unnecessary escalations separately. Record both the successor’s time and the experienced colleague’s time.

**Sources** [Question and answer · Q24](jury-qa-en.md#q24)

<a id="workspace"></a>

## Start or resume work

<a id="g01"></a>

### [G01 · How do I start a workflow with my own files?](https://judgment-transfer-unql76xapq-an.a.run.app/help/?lang=en&answer=G01#ask-jt)

Describe the decision in the workspace, select “Upload file” to add the procedure, and select “Organize the work.” Open the cited passages and check the questions before selecting “Prepare a practice test.” Review the proposed conditions and send the approval link to the designated approver before trying a case.

**Sources** [Start a workflow](https://github.com/solidfdn/judgment-transfer/blob/235425cad2a3669573c23bae12e4ce6b784effdc/START_HERE.md#L11-L17)

<a id="g02"></a>

### [G02 · How do I resume a saved review or find its final record?](https://judgment-transfer-unql76xapq-an.a.run.app/help/?lang=en&answer=G02#ask-jt)

While the review is processing, reopen the link on its receipt. In the same browser, “Continue saved work” opens available work and “Saved tests” opens earlier runs. Open “Decision history” for finalized records and their evidence.

**Sources** [Return to a review](https://github.com/solidfdn/judgment-transfer/blob/235425cad2a3669573c23bae12e4ce6b784effdc/START_HERE.md#L19-L21)

<a id="g08"></a>

### [G08 · Which starter kits can I try with supplied documents?](https://judgment-transfer-unql76xapq-an.a.run.app/help/?lang=en&answer=G08#ask-jt)

Choose a starter kit for invoice routing or meeting-room key return. Each includes the procedure, sample cases and the task owner’s explanation. Follow the starter-kit link in the guide to open the examples.

**Sources** [Choose a starter kit](https://github.com/solidfdn/judgment-transfer/blob/235425cad2a3669573c23bae12e4ce6b784effdc/START_HERE.md#L5-L9)

<a id="q03"></a>

### [Q03 · When does Gemini read the files, and when am I viewing saved results?](https://judgment-transfer-unql76xapq-an.a.run.app/help/?lang=en&answer=Q03#ask-jt)

Upload the policy and claim PDF, then select “Organize the work” to start a new Gemini review. The questions and citations come from that request. In the four-claim comparison you can inspect the saved decisions and their original evidence. The contractor-invoice video shows a separate workflow recorded locally.

**Sources** [Where to inspect each demonstration](https://github.com/solidfdn/judgment-transfer/blob/235425cad2a3669573c23bae12e4ce6b784effdc/docs/distribution.md#L22-L31)

<a id="k097"></a>

### [K097 · What should I put in the workflow goal?](https://judgment-transfer-unql76xapq-an.a.run.app/help/?lang=en&answer=K097#ask-jt)

Choose “Use my own workflow”. Describe who decides what and where the next person takes over. For example, decide whether Accounts Payable can route an invoice to the approver. Use fictional materials or sources you are allowed to use.

**Sources** [Published guide passage](https://github.com/solidfdn/judgment-transfer/blob/235425cad2a3669573c23bae12e4ce6b784effdc/app/help_content.json#L652)

<a id="k098"></a>

### [K098 · What are the per-file limits for text, PDF, images and MP4?](https://judgment-transfer-unql76xapq-an.a.run.app/help/?lang=en&answer=K098#ask-jt)

Workflow materials can total 5 files and 20 MiB. TXT files can be up to 1 MiB, text PDFs up to 5 MiB and 10 pages, PNG/JPEG up to 2 MiB, and MP4 up to 10 MiB and 60 seconds. A typed explanation counts as one file. In the cases section, read one file at a time. The separate limit for case files is 40 files and 20 MiB per workspace.

**Sources** [Published guide passage](https://github.com/solidfdn/judgment-transfer/blob/235425cad2a3669573c23bae12e4ce6b784effdc/app/help_content.json#L663)

<a id="k099"></a>

### [K099 · What should I do after Organize the work?](https://judgment-transfer-unql76xapq-an.a.run.app/help/?lang=en&answer=K099#ask-jt)

Select “Organize the work” and note the receipt. While the request is queued or running, save its reopen link. You can close the page and reopen the same request in the same browser profile.

**Sources** [Published guide passage](https://github.com/solidfdn/judgment-transfer/blob/235425cad2a3669573c23bae12e4ce6b784effdc/app/help_content.json#L671)

<a id="k100"></a>

### [K100 · How do I open the original evidence from a review?](https://judgment-transfer-unql76xapq-an.a.run.app/help/?lang=en&answer=K100#ask-jt)

Open a citation and check the cited line, PDF page, or location in the recording. Add the task owner’s explanation for facts that still need evidence, or keep those facts marked as unresolved.

**Sources** [Published guide passage](https://github.com/solidfdn/judgment-transfer/blob/235425cad2a3669573c23bae12e4ce6b784effdc/app/help_content.json#L678)

<a id="k101"></a>

### [K101 · What should the owner review in the draft conditions?](https://judgment-transfer-unql76xapq-an.a.run.app/help/?lang=en&answer=K101#ask-jt)

The task owner checks the facts, decision branches, and the next owner and action for cases on hold. Record where the tested decision ends if the next person takes over at that point.

**Sources** [Published guide passage](https://github.com/solidfdn/judgment-transfer/blob/235425cad2a3669573c23bae12e4ce6b784effdc/app/help_content.json#L692)

<a id="k102"></a>

### [K102 · How does the designated reviewer approve a draft?](https://judgment-transfer-unql76xapq-an.a.run.app/help/?lang=en&answer=K102#ask-jt)

The task owner records the review and creates an approval link. The designated approver opens the link on their device or in a different browser profile and checks the name, conditions, and evidence. For practice, use separate sessions, such as a normal and a private window.

**Sources** [Published guide passage](https://github.com/solidfdn/judgment-transfer/blob/235425cad2a3669573c23bae12e4ce6b784effdc/app/help_content.json#L699)

<a id="k103"></a>

### [K103 · How do I see the approval in my original workspace?](https://judgment-transfer-unql76xapq-an.a.run.app/help/?lang=en&answer=K103#ask-jt)

Check the approval status on the original page. If the draft or source materials changed after you requested approval, request approval for the updated draft.

**Sources** [Published guide passage](https://github.com/solidfdn/judgment-transfer/blob/235425cad2a3669573c23bae12e4ce6b784effdc/app/help_content.json#L706)

<a id="k104"></a>

### [K104 · How do I establish a baseline before teaching?](https://judgment-transfer-unql76xapq-an.a.run.app/help/?lang=en&answer=K104#ask-jt)

Once the first draft is approved, read each case file or enter the facts yourself. Check extracted facts against the source, save the cases, select them, and choose “Try the original instructions”.

**Sources** [Published guide passage](https://github.com/solidfdn/judgment-transfer/blob/235425cad2a3669573c23bae12e4ce6b784effdc/app/help_content.json#L720)

<a id="k105"></a>

### [K105 · How do I compare the same case after teaching?](https://judgment-transfer-unql76xapq-an.a.run.app/help/?lang=en&answer=K105#ask-jt)

Turn the task owner’s explanation into a proposal. Review the conditions, evidence, and who acts next, then have the proposal approved. Use the option to run the same cases with the new guidance to retain the original starting states.

**Sources** [Published guide passage](https://github.com/solidfdn/judgment-transfer/blob/235425cad2a3669573c23bae12e4ce6b784effdc/app/help_content.json#L727)

<a id="k106"></a>

### [K106 · Where do I see who acts next on a held case?](https://judgment-transfer-unql76xapq-an.a.run.app/help/?lang=en&answer=K106#ask-jt)

Open a case result to see what changed and which source supports the change. For a hold or handover, read who acts next and what they must check.

**Sources** [Published guide passage](https://github.com/solidfdn/judgment-transfer/blob/235425cad2a3669573c23bae12e4ce6b784effdc/app/help_content.json#L734)

<a id="k107"></a>

### [K107 · When should I enter my own judgment for a fresh case?](https://judgment-transfer-unql76xapq-an.a.run.app/help/?lang=en&answer=K107#ask-jt)

Open “Check a new case” and enter the facts, the action you expect, and your reason. Compare your judgment with the result under the approved conditions.

**Sources** [Published guide passage](https://github.com/solidfdn/judgment-transfer/blob/235425cad2a3669573c23bae12e4ce6b784effdc/app/help_content.json#L741)

<a id="k108"></a>

### [K108 · Why can’t I resume on another device?](https://judgment-transfer-unql76xapq-an.a.run.app/help/?lang=en&answer=K108#ask-jt)

The workspace is tied to the browser session that created it. A different profile, cleared cookies, or a closed private session can prevent reopening. Share the separate approval link with the approver.

**Sources** [Published guide passage](https://github.com/solidfdn/judgment-transfer/blob/235425cad2a3669573c23bae12e4ce6b784effdc/app/help_content.json#L766)

<a id="k109"></a>

### [K109 · How do I export a result as JSON?](https://judgment-transfer-unql76xapq-an.a.run.app/help/?lang=en&answer=K109#ask-jt)

Check the cases and evidence on the results tab. If needed, finalize the result with the responsible person’s name and a note. Use “Open a saved result” to read a downloaded result JSON. Review what the recipient may see before sharing it.

**Sources** [Published guide passage](https://github.com/solidfdn/judgment-transfer/blob/235425cad2a3669573c23bae12e4ce6b784effdc/app/help_content.json#L773)

<a id="k110"></a>

### [K110 · My file was rejected; what should I check?](https://judgment-transfer-unql76xapq-an.a.run.app/help/?lang=en&answer=K110#ask-jt)

Check the format and size. For a PDF, use a version with selectable text. If an image or video does not provide a verifiable citation, add a TXT transcript of the relevant portion or a task owner’s explanation.

**Sources** [Published guide passage](https://github.com/solidfdn/judgment-transfer/blob/235425cad2a3669573c23bae12e4ce6b784effdc/app/help_content.json#L787)

<a id="k111"></a>

### [K111 · How do I recover a review that stopped partway?](https://judgment-transfer-unql76xapq-an.a.run.app/help/?lang=en&answer=K111#ask-jt)

Use its reopen link. Read the saved result if complete, or use the retry button if shown. If the results screen offers to continue remaining cases, use that action to process only the remaining cases.

**Sources** [Published guide passage](https://github.com/solidfdn/judgment-transfer/blob/235425cad2a3669573c23bae12e4ce6b784effdc/app/help_content.json#L794)

<a id="k112"></a>

### [K112 · Why won’t my approval link open?](https://judgment-transfer-unql76xapq-an.a.run.app/help/?lang=en&answer=K112#ask-jt)

Use a different browser profile from the one that created the request and confirm the link is current. After changes to the draft or its materials, the task owner needs to create a new link.

**Sources** [Published guide passage](https://github.com/solidfdn/judgment-transfer/blob/235425cad2a3669573c23bae12e4ce6b784effdc/app/help_content.json#L801)

<a id="k113"></a>

### [K113 · Why are the two results not comparable?](https://judgment-transfer-unql76xapq-an.a.run.app/help/?lang=en&answer=K113#ask-jt)

Complete both runs and verify that the cases, starting states, and original sources match. If a decision repeats, review where the work should end and what information would actually change before the next decision.

**Sources** [Published guide passage](https://github.com/solidfdn/judgment-transfer/blob/235425cad2a3669573c23bae12e4ce6b784effdc/app/help_content.json#L808)

<a id="k114"></a>

### [K114 · Can I inspect a saved result after reaching the AI limit?](https://judgment-transfer-unql76xapq-an.a.run.app/help/?lang=en&answer=K114#ask-jt)

You can still read saved results. Tell the application administrator which screen you were on, what you did, and the review receipt or request ID under technical details. Keep confidential source files out of the report.

**Sources** [Published guide passage](https://github.com/solidfdn/judgment-transfer/blob/235425cad2a3669573c23bae12e4ce6b784effdc/app/help_content.json#L815)

<a id="materials"></a>

## Upload files and check cited evidence

<a id="q05"></a>

### [Q05 · Which files can a reviewer upload?](https://judgment-transfer-unql76xapq-an.a.run.app/help/?lang=en&answer=Q05#ask-jt)

JT accepts text, PDFs with selectable text, images and short videos. The workflow-material limit is five files and 20 MiB in total. A PDF can contain up to ten pages and an MP4 up to 60 seconds. For a scanned PDF, upload the relevant page as a PNG or JPEG.

**Sources** [Evidence by file type](https://github.com/solidfdn/judgment-transfer/blob/235425cad2a3669573c23bae12e4ce6b784effdc/docs/architecture.md#L9-L19)

<a id="q08"></a>

### [Q08 · Can a correct citation still support a wrong interpretation?](https://judgment-transfer-unql76xapq-an.a.run.app/help/?lang=en&answer=Q08#ask-jt)

The meaning can still be misread. A valid reference tells the reviewer where to look. JT checks the source version and location, such as the quoted text on a PDF page or the time range in a video. The reviewer checks the meaning against the original, including who paid, and confirms the facts before applying the rule.

**Sources** [Evidence by file type](https://github.com/solidfdn/judgment-transfer/blob/235425cad2a3669573c23bae12e4ce6b784effdc/docs/architecture.md#L9-L19)

<a id="q23"></a>

### [Q23 · What happens when many reviewers submit documents at once?](https://judgment-transfer-unql76xapq-an.a.run.app/help/?lang=en&answer=Q23#ask-jt)

Cloud Tasks queues the requests, and reviewers can reopen their saved request in the same browser. In a v1.0.84 test, all 50 simultaneous material reviews completed and passed source-reference checks. The 95th-percentile completion time was about 68 seconds. This measured the review stage under that load.

**Sources** [Question and answer · Q23](jury-qa-en.md#q23)

<a id="g07"></a>

### [G07 · Where can I check a citation for text, a PDF, an image or a video?](https://judgment-transfer-unql76xapq-an.a.run.app/help/?lang=en&answer=G07#ask-jt)

Open the cited line or passage for text, the original page and passage for a selectable-text PDF, the source image for a PNG or JPEG, or the referenced time range for an MP4. The reviewer checks how that evidence supports the question.

**Sources** [Evidence a reviewer can inspect](https://github.com/solidfdn/judgment-transfer/blob/235425cad2a3669573c23bae12e4ce6b784effdc/docs/architecture.md#L7-L19)

<a id="e32"></a>

### [E32 · My PDF opens but JT asks for another file. What can I change?](https://judgment-transfer-unql76xapq-an.a.run.app/help/?lang=en&answer=E32#ask-jt)

The Cloud reader accepts unencrypted PDFs of one to ten pages with extractable text. For a scan, submit the relevant page as PNG or JPEG. For a long manual, select the relevant pages and keep the procedure and its exceptions together.

**Sources** [evidence.py · 31–46](https://github.com/solidfdn/judgment-transfer/blob/235425cad2a3669573c23bae12e4ce6b784effdc/app/adapters/evidence.py#L31-L46)

<a id="e33"></a>

### [E33 · Will renaming an audio file to .mp4 let JT read an interview?](https://judgment-transfer-unql76xapq-an.a.run.app/help/?lang=en&answer=E33#ask-jt)

The upload check inspects the actual recording and requires a video track and a duration of at most 60 seconds. For an audio-only explanation, you can submit the interviewer's checked transcript as UTF-8 text.

**Sources** [evidence.py · 21–37](https://github.com/solidfdn/judgment-transfer/blob/235425cad2a3669573c23bae12e4ce6b784effdc/app/adapters/evidence.py#L21-L37) · [evidence.py · 54–64](https://github.com/solidfdn/judgment-transfer/blob/235425cad2a3669573c23bae12e4ce6b784effdc/app/adapters/evidence.py#L54-L64)

<a id="e34"></a>

### [E34 · I have a review request number. Does that prove a usable result was saved?](https://judgment-transfer-unql76xapq-an.a.run.app/help/?lang=en&answer=E34#ask-jt)

A request number identifies a job. Reading the completed result also requires the owning session, completed status, a matching trace identifier and the same source hashes. A pending job or an inconsistent saved result cannot be presented as a completed review.

**Sources** [review\_jobs.py · 209–224](https://github.com/solidfdn/judgment-transfer/blob/235425cad2a3669573c23bae12e4ce6b784effdc/app/review_jobs.py#L209-L224)

<a id="k123"></a>

### [K123 · Does JT accept password-protected PDFs?](https://judgment-transfer-unql76xapq-an.a.run.app/help/?lang=en&answer=K123#ask-jt)

File admission stops when it detects an encrypted PDF. Use an authorized copy that opens without a password and upload that copy.

**Sources** [PDF admission checks](https://github.com/solidfdn/judgment-transfer/blob/235425cad2a3669573c23bae12e4ce6b784effdc/app/adapters/evidence.py#L39-L46)

<a id="k124"></a>

### [K124 · Which encoding does a text procedure need?](https://judgment-transfer-unql76xapq-an.a.run.app/help/?lang=en&answer=K124#ask-jt)

Save the TXT as UTF-8, up to 1 MiB. A UTF-8 byte-order mark is supported. Blank text, NUL bytes or text that fails UTF-8 decoding is rejected.

**Sources** [File format and size checks](https://github.com/solidfdn/judgment-transfer/blob/235425cad2a3669573c23bae12e4ce6b784effdc/app/adapters/evidence.py#L13-L66)

<a id="k125"></a>

### [K125 · What are the image pixel and file-size limits?](https://judgment-transfer-unql76xapq-an.a.run.app/help/?lang=en&answer=K125#ask-jt)

PNG and JPEG files are limited to 2 MiB and 16 million pixels each. The actual image format must match the extension and the image must pass the format’s readability check.

**Sources** [File format and size checks](https://github.com/solidfdn/judgment-transfer/blob/235425cad2a3669573c23bae12e4ce6b784effdc/app/adapters/evidence.py#L13-L66)

<a id="k126"></a>

### [K126 · How long can an uploaded recording be?](https://judgment-transfer-unql76xapq-an.a.run.app/help/?lang=en&answer=K126#ask-jt)

MP4 files must be at most 10 MiB, longer than zero and no more than 60 seconds, with a video track. The container uses ffprobe to inspect the media.

**Sources** [File format and size checks](https://github.com/solidfdn/judgment-transfer/blob/235425cad2a3669573c23bae12e4ce6b784effdc/app/adapters/evidence.py#L13-L66)

<a id="k127"></a>

### [K127 · What if two tabs upload into the last source slot?](https://judgment-transfer-unql76xapq-an.a.run.app/help/?lang=en&answer=K127#ask-jt)

In the regression test starting with four sources, one simultaneous upload succeeded and the other received a limit error. Starting with three sources and enough remaining space, both succeeded.

**Sources** [Concurrent upload limit tests](https://github.com/solidfdn/judgment-transfer/blob/235425cad2a3669573c23bae12e4ce6b784effdc/tests/test_concurrent_source_limits.py#L68-L93)

<a id="k128"></a>

### [K128 · What if my browser resends the same upload?](https://judgment-transfer-unql76xapq-an.a.run.app/help/?lang=en&answer=K128#ask-jt)

A retry with the same key and content returns the original receipt. Reusing that key with changed content yields a conflict. The regression test finds one registered source and verifies its original bytes.

**Sources** [Upload replay tests](https://github.com/solidfdn/judgment-transfer/blob/235425cad2a3669573c23bae12e4ce6b784effdc/tests/test_upload_replay.py#L25-L40)

<a id="k129"></a>

### [K129 · Do I need a new workspace after a damaged image?](https://judgment-transfer-unql76xapq-an.a.run.app/help/?lang=en&answer=K129#ask-jt)

The admission tests reject damaged images, blank text and PDFs with no extractable text without adding them to the source list. A valid file is then accepted in the same workspace.

**Sources** [Invalid file admission tests](https://github.com/solidfdn/judgment-transfer/blob/235425cad2a3669573c23bae12e4ce6b784effdc/tests/test_file_admission.py#L13-L48)

<a id="k130"></a>

### [K130 · Does a real quotation pass if its line number is wrong?](https://judgment-transfer-unql76xapq-an.a.run.app/help/?lang=en&answer=K130#ask-jt)

The conditions discussion checks the quote against its source version and stated location. Tests reject both a real passage on the wrong line and an invented quote, and no discussion turn is saved.

**Sources** [Citation location and version tests](https://github.com/solidfdn/judgment-transfer/blob/235425cad2a3669573c23bae12e4ce6b784effdc/tests/test_condition_discussion_citations.py#L55-L84)

<a id="k131"></a>

### [K131 · How is a video citation anchored?](https://judgment-transfer-unql76xapq-an.a.run.app/help/?lang=en&answer=K131#ask-jt)

A media reference points to the image itself or a start and end time within the video’s duration. The validator requires an empty text-quotation field for these locators. A reviewer can inspect the original to judge what it shows.

**Sources** [Media-specific evidence validation](https://github.com/solidfdn/judgment-transfer/blob/235425cad2a3669573c23bae12e4ce6b784effdc/app/adapters/evidence.py#L75-L102)

<a id="k132"></a>

### [K132 · How much evidence must support a reported conflict?](https://judgment-transfer-unql76xapq-an.a.run.app/help/?lang=en&answer=K132#ask-jt)

A conflict response in the conditions discussion requires two distinct supporting passages. An unresolved conflict cannot carry an applicable clarification candidate. The owner can inspect both passages and clarify the condition.

**Sources** [Condition response and citation validation](https://github.com/solidfdn/judgment-transfer/blob/235425cad2a3669573c23bae12e4ce6b784effdc/app/condition_chat.py#L96-L126)

<a id="k133"></a>

### [K133 · Can the model attribute a clarification to something the owner never said?](https://judgment-transfer-unql76xapq-an.a.run.app/help/?lang=en&answer=K133#ask-jt)

An owner clarification must quote the current message. A response that fails this check cannot be recorded as the owner’s clarification. Adding an eligible candidate to the sources requires explicit confirmation.

**Sources** [Condition response and citation validation](https://github.com/solidfdn/judgment-transfer/blob/235425cad2a3669573c23bae12e4ce6b784effdc/app/condition_chat.py#L96-L126) · [Adding a confirmed clarification](https://github.com/solidfdn/judgment-transfer/blob/235425cad2a3669573c23bae12e4ce6b784effdc/app/condition_chat.py#L146-L176)

<a id="k134"></a>

### [K134 · Must JT fabricate a citation for an out-of-scope question?](https://judgment-transfer-unql76xapq-an.a.run.app/help/?lang=en&answer=K134#ask-jt)

The conditions discussion has an out-of-scope status. Its regression test accepts an out-of-scope response with empty evidence and no candidate to apply.

**Sources** [Out-of-scope response test](https://github.com/solidfdn/judgment-transfer/blob/235425cad2a3669573c23bae12e4ce6b784effdc/tests/test_condition_discussion_citations.py#L86-L91)

<a id="k135"></a>

### [K135 · If I add the same confirmed clarification twice, are two sources created?](https://judgment-transfer-unql76xapq-an.a.run.app/help/?lang=en&answer=K135#ask-jt)

Only a confirmed, documented condition or owner-supplied clarification can become a new source. Reapplying the same turn returns the existing source ID. Adding evidence marks an existing version stale, so activating revised guidance requires review and approval.

**Sources** [Adding a confirmed clarification](https://github.com/solidfdn/judgment-transfer/blob/235425cad2a3669573c23bae12e4ce6b784effdc/app/condition_chat.py#L146-L176)

<a id="k136"></a>

### [K136 · What if two tabs hold different versions of the conditions discussion?](https://judgment-transfer-unql76xapq-an.a.run.app/help/?lang=en&answer=K136#ask-jt)

JT checks the preceding turn, the materials and version context, and source hashes. A change to the evidence or discussion blocks an outdated turn and prompts the user to reopen the current discussion.

**Sources** [Discussion context and preceding-turn checks](https://github.com/solidfdn/judgment-transfer/blob/235425cad2a3669573c23bae12e4ce6b784effdc/app/condition_chat.py#L48-L83)

<a id="k137"></a>

### [K137 · How is a queued review tied to its application revision?](https://judgment-transfer-unql76xapq-an.a.run.app/help/?lang=en&answer=K137#ask-jt)

The dispatch signature binds the worker URL, code hash and job ID. The worker verifies the dispatch and checks the stored revision before performing the review.

**Sources** [Worker, job and revision binding](https://github.com/solidfdn/judgment-transfer/blob/235425cad2a3669573c23bae12e4ce6b784effdc/app/review_jobs.py#L29-L54) · [Handling interrupted model generation](https://github.com/solidfdn/judgment-transfer/blob/235425cad2a3669573c23bae12e4ce6b784effdc/app/review_jobs.py#L237-L270)

<a id="k138"></a>

### [K138 · What if someone repeatedly starts the same material review?](https://judgment-transfer-unql76xapq-an.a.run.app/help/?lang=en&answer=K138#ask-jt)

JT compares the workspace version, goal, language, source IDs and content hashes. It reuses a matching active job while its snapshot is current. A matching completed result can also be reused unless an explicit rerun is requested.

**Sources** [Reusing material-review requests](https://github.com/solidfdn/judgment-transfer/blob/235425cad2a3669573c23bae12e4ce6b784effdc/app/review_jobs.py#L136-L207)

<a id="k139"></a>

### [K139 · What happens if the materials change while a review is running?](https://judgment-transfer-unql76xapq-an.a.run.app/help/?lang=en&answer=K139#ask-jt)

The worker checks the job ID, version, goal, source list and preceding review. It verifies the snapshot and source hashes when committing. A stale request cannot overwrite the current review.

**Sources** [Review snapshot and evidence checks](https://github.com/solidfdn/judgment-transfer/blob/235425cad2a3669573c23bae12e4ce6b784effdc/app/review_jobs.py#L385-L421)

<a id="k140"></a>

### [K140 · Could a lost worker lease trigger a second paid generation?](https://judgment-transfer-unql76xapq-an.a.run.app/help/?lang=en&answer=K140#ask-jt)

If a worker dies during generation and its lease expires with no saved model response, the request is marked unconfirmed. Expiry alone does not launch a duplicate generation. The uploaded materials remain saved.

**Sources** [Handling interrupted model generation](https://github.com/solidfdn/judgment-transfer/blob/235425cad2a3669573c23bae12e4ce6b784effdc/app/review_jobs.py#L237-L270)

<a id="k141"></a>

### [K141 · What if finalization fails after Gemini’s response was saved?](https://judgment-transfer-unql76xapq-an.a.run.app/help/?lang=en&answer=K141#ask-jt)

If the model response is already durable, the worker can retry finalization from that checkpoint after a transient save failure. Retries are bounded, and this path does not reserve another model call.

**Sources** [Retries after a saved model response](https://github.com/solidfdn/judgment-transfer/blob/235425cad2a3669573c23bae12e4ce6b784effdc/app/review_jobs.py#L293-L323)

<a id="k142"></a>

### [K142 · Can I retrieve a material-review result before it finishes?](https://judgment-transfer-unql76xapq-an.a.run.app/help/?lang=en&answer=K142#ask-jt)

The result lookup checks ownership and completion first. It then matches the saved result’s trace ID and source hashes to the job. an unverifiable result is not served.

**Sources** [Review result verification](https://github.com/solidfdn/judgment-transfer/blob/235425cad2a3669573c23bae12e4ce6b784effdc/app/review_jobs.py#L209-L224)

<a id="k179"></a>

### [K179 · Can I upload an Excel workbook as source evidence?](https://judgment-transfer-unql76xapq-an.a.run.app/help/?lang=en&answer=K179#ask-jt)

The workspace rejects .xlsx and .xls workbooks. Export the relevant cells with their row and column labels as UTF-8 TXT, or save the relevant sheet as a PDF with selectable text. For a PDF, keep it within 10 pages and 5 MiB. Review the exported figures and labels before uploading.

**Sources** [Source file admission and PDF checks](https://github.com/solidfdn/judgment-transfer/blob/235425cad2a3669573c23bae12e4ce6b784effdc/app/adapters/evidence.py#L12-L45)

<a id="rules"></a>

## Write and test decision rules

<a id="q01"></a>

### [Q01 · Can Gemini find a decision rule that the procedure never states?](https://judgment-transfer-unql76xapq-an.a.run.app/help/?lang=en&answer=Q01#ask-jt)

In a live review, the only request was to check Rowan Ellis’s \$286 hotel claim before it reached the expense manager. Gemini cited policy line 3, which covers company-addressed receipts, and receipt page 2, which shows Rowan as the addressee. It asked how to handle that exception. A second workspace used the same claim and a policy with one sentence added. Gemini cited the new condition and returned no questions.

**Sources** [Rowan’s two review records](https://github.com/solidfdn/judgment-transfer/blob/235425cad2a3669573c23bae12e4ce6b784effdc/docs/qa/rowan-review.json#L1-L75) · [Original travel procedure, line 3](https://github.com/solidfdn/judgment-transfer/blob/235425cad2a3669573c23bae12e4ce6b784effdc/docs/qa/rowan-review.json#L11-L15) · [Rowan’s original receipt, page 2](https://github.com/solidfdn/judgment-transfer/blob/235425cad2a3669573c23bae12e4ce6b784effdc/docs/qa/AQ-4176.pdf)

<a id="q07"></a>

### [Q07 · Was Gemini prompted to look at the name on the receipt?](https://judgment-transfer-unql76xapq-an.a.run.app/help/?lang=en&answer=Q07#ask-jt)

The request was simply to check the claim before it went to the expense manager. Two fresh workspaces used the same claim and request. Gemini’s question on the original policy was “How should the Travel Desk handle a receipt made out to the individual employee rather than 'Alder Quay Operations'?” The second policy added one sentence covering employee receipts.

Company receipts only: Questions: 1, What Gemini cited: Policy line 3 and page 2 of Rowan Ellis’s claim PDF

Employee receipts covered: Questions: 0, What Gemini cited: Policy line 3 and the new employee-receipt clause on line 6

**Sources** [Rowan’s two review records](https://github.com/solidfdn/judgment-transfer/blob/235425cad2a3669573c23bae12e4ce6b784effdc/docs/qa/rowan-review.json#L1-L75)

<a id="q12"></a>

### [Q12 · What happens if evidence is missing or approved rules conflict?](https://judgment-transfer-unql76xapq-an.a.run.app/help/?lang=en&answer=Q12#ask-jt)

JT holds the case when it lacks a fact required by the approved rule. It also holds when two rules at the same priority call for different actions. A known discrepancy can go back for correction when an approved rule covers it. The decision record shows the reason.

**Sources** [How an approved version is applied](https://github.com/solidfdn/judgment-transfer/blob/235425cad2a3669573c23bae12e4ce6b784effdc/docs/architecture.md#L21-L27)

<a id="q29"></a>

### [Q29 · What level of model confidence lets a case proceed?](https://judgment-transfer-unql76xapq-an.a.run.app/help/?lang=en&answer=Q29#ask-jt)

The approved rule determines whether confirmed facts are sufficient. For Sam, a confident reading of his name alone cannot complete the check. The approved version also requires the stay dates, guest, paid status and employee-paid amount to match. With the same approved version, facts and starting state, the rule engine gives the same next action.

**Sources** [How an approved version is applied](https://github.com/solidfdn/judgment-transfer/blob/235425cad2a3669573c23bae12e4ce6b784effdc/docs/architecture.md#L21-L27)

<a id="e06"></a>

### [E06 · A practice workflow loops back to the same step. Can I repair the test and compare it fairly?](https://judgment-transfer-unql76xapq-an.a.run.app/help/?lang=en&answer=E06#ask-jt)

For an eligible stopped baseline, approve the correction before restarting. JT requires the original case order and checks that the saved cases and their starting states still match.

**Sources** [baseline\_recovery.py · 22–33](https://github.com/solidfdn/judgment-transfer/blob/235425cad2a3669573c23bae12e4ce6b784effdc/app/baseline_recovery.py#L22-L33) · [baseline\_recovery.py · 48–60](https://github.com/solidfdn/judgment-transfer/blob/235425cad2a3669573c23bae12e4ce6b784effdc/app/baseline_recovery.py#L48-L60)

<a id="e07"></a>

### [E07 · If JT chooses my expected first action but never finishes, is the fresh case counted as a match?](https://judgment-transfer-unql76xapq-an.a.run.app/help/?lang=en&answer=E07#ask-jt)

JT tracks the first action and the eventual stopping point separately. A repeated decision state stops the check; the case is classified as incomplete even if the first action matched.

**Sources** [fresh\_check.py · 85–105](https://github.com/solidfdn/judgment-transfer/blob/235425cad2a3669573c23bae12e4ce6b784effdc/app/fresh_check.py#L85-L105) · [fresh\_check.py · 119–129](https://github.com/solidfdn/judgment-transfer/blob/235425cad2a3669573c23bae12e4ce6b784effdc/app/fresh_check.py#L119-L129)

<a id="e08"></a>

### [E08 · Our manual and the owner's note give opposite instructions. Will JT turn either one into a condition automatically?](https://judgment-transfer-unql76xapq-an.a.run.app/help/?lang=en&answer=E08#ask-jt)

In a condition discussion, a conflict must cite two distinct passages and include a follow-up question. JT keeps that conflict open. To add a clarification, the reviewer must confirm wording supported by the materials or explicitly supplied by the owner.

**Sources** [condition\_chat.py · 116–126](https://github.com/solidfdn/judgment-transfer/blob/235425cad2a3669573c23bae12e4ce6b784effdc/app/condition_chat.py#L116-L126) · [condition\_chat.py · 146–157](https://github.com/solidfdn/judgment-transfer/blob/235425cad2a3669573c23bae12e4ce6b784effdc/app/condition_chat.py#L146-L157)

<a id="e09"></a>

### [E09 · What is caught while defining a rule, and what is caught only when two rules meet on a case?](https://judgment-transfer-unql76xapq-an.a.run.app/help/?lang=en&answer=E09#ask-jt)

JT rejects identical same-priority conditions that name different actions during validation. Different conditions can still overlap on a particular case. If both match at the same priority and require different actions, that case goes to human review.

**Sources** [models.py · 89–94](https://github.com/solidfdn/judgment-transfer/blob/235425cad2a3669573c23bae12e4ce6b784effdc/app/core/models.py#L89-L94) · [models.py · 170–178](https://github.com/solidfdn/judgment-transfer/blob/235425cad2a3669573c23bae12e4ce6b784effdc/app/core/models.py#L170-L178)

<a id="e10"></a>

### [E10 · Can an easier rule approve a case when a higher-priority exception is still unknown?](https://judgment-transfer-unql76xapq-an.a.run.app/help/?lang=en&answer=E10#ask-jt)

JT considers priorities in order. If a rule at the priority being evaluated is unresolved, the engine returns the default hold before consulting a lower-priority permission.

**Sources** [models.py · 160–179](https://github.com/solidfdn/judgment-transfer/blob/235425cad2a3669573c23bae12e4ce6b784effdc/app/core/models.py#L160-L179)

<a id="e11"></a>

### [E11 · Can an owner introduce a new fact while writing a rule, such as a delivery reference number?](https://judgment-transfer-unql76xapq-an.a.run.app/help/?lang=en&answer=E11#ask-jt)

Declare and approve the new field before referring to it in a rule. When comparing two fields, both must be declared and have matching types. Ordering comparisons require numeric fields.

**Sources** [models.py · 68–81](https://github.com/solidfdn/judgment-transfer/blob/235425cad2a3669573c23bae12e4ce6b784effdc/app/core/models.py#L68-L81)

<a id="e12"></a>

### [E12 · How large can one declared workflow be?](https://judgment-transfer-unql76xapq-an.a.run.app/help/?lang=en&answer=E12#ask-jt)

A workflow can declare up to 60 input and state fields combined, 100 rules and 20 actions. Field, rule and action identifiers must be unique within their respective sets, and the default action must hold the case for review.

**Sources** [models.py · 40–54](https://github.com/solidfdn/judgment-transfer/blob/235425cad2a3669573c23bae12e4ce6b784effdc/app/core/models.py#L40-L54)

<a id="e13"></a>

### [E13 · Can the model invent the name of the next responsible person when the source does not say who acts?](https://judgment-transfer-unql76xapq-an.a.run.app/help/?lang=en&answer=E13#ask-jt)

For a rule that names a follow-up or responsible party, the wording must appear verbatim in a cited passage. The rule validator rejects an unsupported assignment. The owner can supply the missing instruction for review.

**Sources** [models.py · 94–103](https://github.com/solidfdn/judgment-transfer/blob/235425cad2a3669573c23bae12e4ce6b784effdc/app/core/models.py#L94-L103)

<a id="e14"></a>

### [E14 · Is an unknown value the same as zero or false?](https://judgment-transfer-unql76xapq-an.a.run.app/help/?lang=en&answer=E14#ask-jt)

An unresolved observation must keep its value null. Zero and false are supplied values of different types; an explicit presence check can distinguish them from missing evidence. Leave an unknown amount blank rather than entering zero.

**Sources** [models.py · 27–38](https://github.com/solidfdn/judgment-transfer/blob/235425cad2a3669573c23bae12e4ce6b784effdc/app/core/models.py#L27-L38) · [models.py · 121–139](https://github.com/solidfdn/judgment-transfer/blob/235425cad2a3669573c23bae12e4ce6b784effdc/app/core/models.py#L121-L139)

<a id="e38"></a>

### [E38 · Can I ask for a count filtered by a fact the comparison never recorded?](https://judgment-transfer-unql76xapq-an.a.run.app/help/?lang=en&answer=E38#ask-jt)

JT uses the supported groups and recorded fields for the requested count. If it cannot express the filter with those facts, the lookup should report that the answer is unavailable. Counting every case would answer a different question.

**Sources** [comparison\_answer.py · 35–46](https://github.com/solidfdn/judgment-transfer/blob/235425cad2a3669573c23bae12e4ce6b784effdc/app/comparison_answer.py#L35-L46) · [comparison\_answer.py · 57–66](https://github.com/solidfdn/judgment-transfer/blob/235425cad2a3669573c23bae12e4ce6b784effdc/app/comparison_answer.py#L57-L66)

<a id="e39"></a>

### [E39 · My importer omitted a field because we do not know its value. How should a new case represent it?](https://judgment-transfer-unql76xapq-an.a.run.app/help/?lang=en&answer=E39#ask-jt)

A fresh case must supply each declared field for the facts and starting state. Use an explicit null for an unknown value. The endpoint checks the supplied field names and validates field types before running the comparison.

**Sources** [fresh\_check.py · 146–163](https://github.com/solidfdn/judgment-transfer/blob/235425cad2a3669573c23bae12e4ce6b784effdc/app/fresh_check.py#L146-L163)

<a id="approvals"></a>

## Approve and apply rules

<a id="q14"></a>

### [Q14 · Who approves a proposed rule? What if the source changes?](https://judgment-transfer-unql76xapq-an.a.run.app/help/?lang=en&answer=Q14#ask-jt)

The designated approver reviews a specific version of the proposal. The task owner checks the evidence and can send a separate approval link. JT records the approver, time and version. It checks the source fingerprints and current version before an action is committed. Changed evidence requires renewed review. Earlier approved versions remain available for comparison.

**Sources** [How an approved version is applied](https://github.com/solidfdn/judgment-transfer/blob/235425cad2a3669573c23bae12e4ce6b784effdc/docs/architecture.md#L21-L27)

<a id="q15"></a>

### [Q15 · How does JT prevent conflicting records when a request is retried?](https://judgment-transfer-unql76xapq-an.a.run.app/help/?lang=en&answer=Q15#ask-jt)

The same upload request can return its original receipt. For an approved action, JT checks the current case state before writing. Firestore saves the new state and its execution receipt together in one transaction. The receipt links the outcome to the approved rule and evidence version.

**Sources** [How an approved version is applied](https://github.com/solidfdn/judgment-transfer/blob/235425cad2a3669573c23bae12e4ce6b784effdc/docs/architecture.md#L21-L27)

<a id="q27"></a>

### [Q27 · Does saving an expert’s answer immediately change a case?](https://judgment-transfer-unql76xapq-an.a.run.app/help/?lang=en&answer=Q27#ask-jt)

Saving a draft leaves the approved rule in force. A local v1.0.99 test used the normal API to replay two invoices with repeated numbers. Both stayed on hold before and after the explanation was saved as a draft. The same two cases were replayed again after the draft was approved for testing.

**Sources** [Two invoices before and after approval](https://github.com/solidfdn/judgment-transfer/blob/235425cad2a3669573c23bae12e4ce6b784effdc/tests/test_contrast_question.py#L61-L84)

<a id="e01"></a>

### [E01 · I opened the approval link the next day and it had expired. What should I do?](https://judgment-transfer-unql76xapq-an.a.run.app/help/?lang=en&answer=E01#ask-jt)

An approval request expires 24 hours after it is issued. Ask the task owner for a new link and review the proposal attached to that request.

**Sources** [responsible\_approval.py · 74–82](https://github.com/solidfdn/judgment-transfer/blob/235425cad2a3669573c23bae12e4ce6b784effdc/app/responsible_approval.py#L74-L82) · [responsible\_approval.py · 110–122](https://github.com/solidfdn/judgment-transfer/blob/235425cad2a3669573c23bae12e4ce6b784effdc/app/responsible_approval.py#L110-L122)

<a id="e02"></a>

### [E02 · I pressed Confirm but lost the response. Will a second click approve twice?](https://judgment-transfer-unql76xapq-an.a.run.app/help/?lang=en&answer=E02#ask-jt)

While the link is valid, repeating the confirmation for that request retrieves the saved record if the first confirmation was committed. Check its version and approval time.

**Sources** [responsible\_approval.py · 150–171](https://github.com/solidfdn/judgment-transfer/blob/235425cad2a3669573c23bae12e4ce6b784effdc/app/responsible_approval.py#L150-L171)

<a id="e03"></a>

### [E03 · I still have yesterday’s proposal open. Can I approve it after someone replaced the draft?](https://judgment-transfer-unql76xapq-an.a.run.app/help/?lang=en&answer=E03#ask-jt)

JT compares the pending request, base version, proposal and cited source versions with the current workspace. If they differ, the task owner must review the current proposal before it can be approved.

**Sources** [responsible\_approval.py · 125–147](https://github.com/solidfdn/judgment-transfer/blob/235425cad2a3669573c23bae12e4ce6b784effdc/app/responsible_approval.py#L125-L147)

<a id="e04"></a>

### [E04 · What exactly can the person opening the separate approval link inspect?](https://judgment-transfer-unql76xapq-an.a.run.app/help/?lang=en&answer=E04#ask-jt)

The preview includes the goal, proposed version, conditions, possible actions, source names, reviewer's note and designated approver. To confirm, the approver must enter the designated name and explicitly confirm the conditions.

**Sources** [responsible\_approval.py · 137–154](https://github.com/solidfdn/judgment-transfer/blob/235425cad2a3669573c23bae12e4ce6b784effdc/app/responsible_approval.py#L137-L154)

<a id="e05"></a>

### [E05 · If generating a replacement for an incorrect draft fails, can the old draft still be signed?](https://judgment-transfer-unql76xapq-an.a.run.app/help/?lang=en&answer=E05#ask-jt)

Requesting a correction withdraws the named supplemental draft from approval. Its text and rules are retained, and the old approval link stays inactive even if generating the replacement fails.

**Sources** [teaching\_revision.py · 9–27](https://github.com/solidfdn/judgment-transfer/blob/235425cad2a3669573c23bae12e4ce6b784effdc/app/teaching_revision.py#L9-L27)

<a id="e26"></a>

### [E26 · Is the person who explained the policy always the person who wrote it or approved it?](https://judgment-transfer-unql76xapq-an.a.run.app/help/?lang=en&answer=E26#ask-jt)

Those are separate roles. The comparison can use the recorded source text, the recorded approval and any named explanation provider attached to the relevant passage. The explanation provider is self-reported; a rule approval record concerns the guidance, not a particular payment.

**Sources** [comparison\_answer.py · 30–34](https://github.com/solidfdn/judgment-transfer/blob/235425cad2a3669573c23bae12e4ce6b784effdc/app/comparison_answer.py#L30-L34) · [comparison\_answer.py · 47–55](https://github.com/solidfdn/judgment-transfer/blob/235425cad2a3669573c23bae12e4ce6b784effdc/app/comparison_answer.py#L47-L55)

<a id="e37"></a>

### [E37 · I confirmed a suggestion in the conditions discussion. What did that confirmation save?](https://judgment-transfer-unql76xapq-an.a.run.app/help/?lang=en&answer=E37#ask-jt)

A documented or explicitly supplied clarification can be added as a text source once confirmed. JT verifies that the discussion still belongs to the current materials and rule version. This saves supporting wording for review; activating a rule requires approval of the proposal.

**Sources** [condition\_chat.py · 113–126](https://github.com/solidfdn/judgment-transfer/blob/235425cad2a3669573c23bae12e4ce6b784effdc/app/condition_chat.py#L113-L126) · [condition\_chat.py · 146–164](https://github.com/solidfdn/judgment-transfer/blob/235425cad2a3669573c23bae12e4ce6b784effdc/app/condition_chat.py#L146-L164) · [condition\_chat.py · 165–176](https://github.com/solidfdn/judgment-transfer/blob/235425cad2a3669573c23bae12e4ce6b784effdc/app/condition_chat.py#L165-L176)

<a id="k143"></a>

### [K143 · What if equally ranked approved rules prescribe different actions?](https://judgment-transfer-unql76xapq-an.a.run.app/help/?lang=en&answer=K143#ask-jt)

If matching rules at the same priority prescribe distinct actions, the engine returns the default hold. The contradiction needs a human decision before revised conditions can be used.

**Sources** [Rule priority, unknowns and conflicts](https://github.com/solidfdn/judgment-transfer/blob/235425cad2a3669573c23bae12e4ce6b784effdc/app/core/models.py#L160-L181)

<a id="k144"></a>

### [K144 · What if two rules at the same priority agree on the action?](https://judgment-transfer-unql76xapq-an.a.run.app/help/?lang=en&answer=K144#ask-jt)

With no unknown at that priority, if every matching rule prescribes the same action, JT returns that action and all matching rule IDs. The record shows which conditions agreed.

**Sources** [Rule priority, unknowns and conflicts](https://github.com/solidfdn/judgment-transfer/blob/235425cad2a3669573c23bae12e4ce6b784effdc/app/core/models.py#L160-L181)

<a id="k145"></a>

### [K145 · How does JT explain a case matching no approved rule?](https://judgment-transfer-unql76xapq-an.a.run.app/help/?lang=en&answer=K145#ask-jt)

The engine leaves the matched-rule IDs empty and records why no approved condition permitted completion. It returns the default hold and can cite the approved default handoff when one is configured.

**Sources** [Approval validation and decision](https://github.com/solidfdn/judgment-transfer/blob/235425cad2a3669573c23bae12e4ce6b784effdc/app/approved_execution.py#L8-L35) · [Rule priority, unknowns and conflicts](https://github.com/solidfdn/judgment-transfer/blob/235425cad2a3669573c23bae12e4ce6b784effdc/app/core/models.py#L160-L181)

<a id="k146"></a>

### [K146 · How does a field-to-field rule handle a value of the wrong type?](https://judgment-transfer-unql76xapq-an.a.run.app/help/?lang=en&answer=K146#ask-jt)

For field-to-field conditions, the engine checks both fields against their declared types. A missing declaration or invalid value returns the default action with a reason that calls for human clarification.

**Sources** [Rule priority, unknowns and conflicts](https://github.com/solidfdn/judgment-transfer/blob/235425cad2a3669573c23bae12e4ce6b784effdc/app/core/models.py#L160-L181)

<a id="k147"></a>

### [K147 · Can a rule run if its human approval or evidence is missing?](https://judgment-transfer-unql76xapq-an.a.run.app/help/?lang=en&answer=K147#ask-jt)

The approved execution path validates the domain, requires a nonempty rule set, and checks every rule for a recorded human approver and evidence references. A set that fails those checks is rejected before execution.

**Sources** [Approval validation and decision](https://github.com/solidfdn/judgment-transfer/blob/235425cad2a3669573c23bae12e4ce6b784effdc/app/approved_execution.py#L8-L35)

<a id="k148"></a>

### [K148 · Could case state advance without its execution receipt?](https://judgment-transfer-unql76xapq-an.a.run.app/help/?lang=en&answer=K148#ask-jt)

The confirmed case state and its execution receipt are written in the same Firestore transaction. The receipt records the action taken. detailed traces are stored separately.

**Sources** [Case state and execution receipt](https://github.com/solidfdn/judgment-transfer/blob/235425cad2a3669573c23bae12e4ce6b784effdc/docs/architecture.md#how-approved-conditions-change-a-case)

<a id="k149"></a>

### [K149 · What if I resend a case-execution step that already committed?](https://judgment-transfer-unql76xapq-an.a.run.app/help/?lang=en&answer=K149#ask-jt)

If an execution request already has a receipt, the service returns that receipt as a duplicate. Receipt identity is tied to the run, case, repeat and step, so a committed request can be recovered without running it again.

**Sources** [Replaying a committed execution step](https://github.com/solidfdn/judgment-transfer/blob/235425cad2a3669573c23bae12e4ce6b784effdc/app/service.py#L650-L704) · [Committing the execution receipt and case](https://github.com/solidfdn/judgment-transfer/blob/235425cad2a3669573c23bae12e4ce6b784effdc/app/service.py#L740-L769)

<a id="k150"></a>

### [K150 · Is the approval link proof of corporate SSO identity?](https://judgment-transfer-unql76xapq-an.a.run.app/help/?lang=en&answer=K150#ask-jt)

The link is bound to a specific proposal. Finalization requires the designated approver name and explicit confirmation. This records approval in the demonstration. Enterprise identity assurance is a separate requirement to agree for a customer deployment.

**Sources** [Designated review and approval](https://github.com/solidfdn/judgment-transfer/blob/235425cad2a3669573c23bae12e4ce6b784effdc/app/responsible_approval.py#L59-L171)

<a id="k151"></a>

### [K151 · What if two approvals target the same base version at once?](https://judgment-transfer-unql76xapq-an.a.run.app/help/?lang=en&answer=K151#ask-jt)

The commit transaction compares the current workspace version with the draft’s base version. If another approval already advanced it, the late request receives a version conflict and must reopen the current version.

**Sources** [Checking base version and sources on approval](https://github.com/solidfdn/judgment-transfer/blob/235425cad2a3669573c23bae12e4ce6b784effdc/app/service.py#L300-L340)

<a id="k152"></a>

### [K152 · Does rolling back overwrite earlier rule history?](https://judgment-transfer-unql76xapq-an.a.run.app/help/?lang=en&answer=K152#ask-jt)

JT copies the chosen historical version into a new next version and records which version it reused and who finalized it. References and the current version are checked. Changed materials must be reviewed first.

**Sources** [Reusing a historical version](https://github.com/solidfdn/judgment-transfer/blob/235425cad2a3669573c23bae12e4ce6b784effdc/app/service.py#L343-L359)

<a id="handover"></a>

## Hand over decisions and compare case histories

<a id="q19"></a>

### [Q19 · How can the team check what the next reviewer understood?](https://judgment-transfer-unql76xapq-an.a.run.app/help/?lang=en&answer=Q19#ask-jt)

The owner sends an unfamiliar case file and a link to the response page. Before seeing JT’s result, the next reviewer uses the supplied facts, approved conditions and cited passages to choose an action and explain why. They return the response file. JT compares their choice with the approved rule. The owner reads the reason to see whether both people relied on the same detail.

**Sources** [How the owner sends a case and compares the returned answer](https://github.com/solidfdn/judgment-transfer/blob/235425cad2a3669573c23bae12e4ce6b784effdc/app/web/handoff/owner.js#L12-L22)

<a id="q25"></a>

### [Q25 · What if an expert advances one case but holds a similar one?](https://judgment-transfer-unql76xapq-an.a.run.app/help/?lang=en&answer=Q25#ask-jt)

JT can ask what led the same reviewer to treat the two cases differently. The reviewer selects two cases where JT originally gave the same decision, records their own different actions, and confirms both observations came from the same person. Gemini can select a difference to ask about. For repeated invoice numbers, JT can ask whether the two records refer to different deliveries.

**Sources** [Two invoices before and after approval](https://github.com/solidfdn/judgment-transfer/blob/235425cad2a3669573c23bae12e4ce6b784effdc/tests/test_contrast_question.py#L61-L84)

<a id="q26"></a>

### [Q26 · What if the recorded facts are identical?](https://judgment-transfer-unql76xapq-an.a.run.app/help/?lang=en&answer=Q26#ask-jt)

JT asks what other information the reviewer used. In the two-case comparison, the reviewer may have consulted a delivery note or a message that nobody recorded. The question gives them a way to identify that source before anyone proposes a condition.

**Sources** [Test with identical recorded facts](https://github.com/solidfdn/judgment-transfer/blob/235425cad2a3669573c23bae12e4ce6b784effdc/tests/test_contrast_question.py#L85-L92)

<a id="e15"></a>

### [E15 · Does a handover file contain private material even if the recipient cannot open my workspace?](https://judgment-transfer-unql76xapq-an.a.run.app/help/?lang=en&answer=E15#ask-jt)

The handover file includes the selected case facts, starting state, approved conditions and cited quotations, with their source names and locations. Check those contents before sharing the file with a recipient.

**Sources** [handoff\_packet.py · 38–48](https://github.com/solidfdn/judgment-transfer/blob/235425cad2a3669573c23bae12e4ce6b784effdc/app/handoff_packet.py#L38-L48) · [handoff\_packet.py · 59–76](https://github.com/solidfdn/judgment-transfer/blob/235425cad2a3669573c23bae12e4ce6b784effdc/app/handoff_packet.py#L59-L76)

<a id="e16"></a>

### [E16 · Does importing a matching handover response prove who answered?](https://judgment-transfer-unql76xapq-an.a.run.app/help/?lang=en&answer=E16#ask-jt)

JT checks the response against the request issued by the workspace and checks the file digests. The resulting handover record explicitly marks the respondent's identity as unverified. Use a separate identity check when respondent identity matters.

**Sources** [handoff\_packet.py · 127–155](https://github.com/solidfdn/judgment-transfer/blob/235425cad2a3669573c23bae12e4ce6b784effdc/app/handoff_packet.py#L127-L155)

<a id="e17"></a>

### [E17 · I changed the case title. Why can’t I issue the same facts as a fresh handover again?](https://judgment-transfer-unql76xapq-an.a.run.app/help/?lang=en&answer=E17#ask-jt)

The reservation uses a fingerprint of the facts. JT rejects facts already used in a saved check or existing case. In one version, an identical reserved request can return the existing packet; a conflicting request for those facts is blocked.

**Sources** [handoff\_packet.py · 97–114](https://github.com/solidfdn/judgment-transfer/blob/235425cad2a3669573c23bae12e4ce6b784effdc/app/handoff_packet.py#L97-L114)

<a id="e18"></a>

### [E18 · Can I issue unlimited handover packets and collect answers later?](https://judgment-transfer-unql76xapq-an.a.run.app/help/?lang=en&answer=E18#ask-jt)

A workspace allows up to 20 issued requests. Outstanding requests reserve fresh-case check slots. If all 20 slots are saved or reserved, JT stops accepting additional requests in that workspace.

**Sources** [handoff\_packet.py · 103–116](https://github.com/solidfdn/judgment-transfer/blob/235425cad2a3669573c23bae12e4ce6b784effdc/app/handoff_packet.py#L103-L116)

<a id="e40"></a>

### [E40 · Can we treat the history table as a permanent compliance archive?](https://judgment-transfer-unql76xapq-an.a.run.app/help/?lang=en&answer=E40#ask-jt)

Finalized snapshots cannot be overwritten. The workspace owner can explicitly confirm deletion of named history snapshots, while active work and test results remain. A permanent retention requirement needs separate controls.

**Sources** [history.py · 15–39](https://github.com/solidfdn/judgment-transfer/blob/235425cad2a3669573c23bae12e4ce6b784effdc/app/history.py#L15-L39) · [history.py · 92–115](https://github.com/solidfdn/judgment-transfer/blob/235425cad2a3669573c23bae12e4ce6b784effdc/app/history.py#L92-L115)

<a id="e41"></a>

### [E41 · Who actually writes the question when I compare two decisions by the same expert?](https://judgment-transfer-unql76xapq-an.a.run.app/help/?lang=en&answer=E41#ask-jt)

In the two-case comparison, Gemini can select the question angle and up to three relevant recorded fields. JT validates that choice and constructs the displayed wording in English or Japanese. The separately recorded Rowan material review includes the question Gemini itself returned.

**Sources** [contrast\_question.py · 207–239](https://github.com/solidfdn/judgment-transfer/blob/235425cad2a3669573c23bae12e4ce6b784effdc/app/contrast_question.py#L207-L239) · [rowan-review.json · 17–35](https://github.com/solidfdn/judgment-transfer/blob/235425cad2a3669573c23bae12e4ce6b784effdc/docs/qa/rowan-review.json#L17-L35)

<a id="e42"></a>

### [E42 · What if somebody corrects the underlying case while JT is preparing a comparison question?](https://judgment-transfer-unql76xapq-an.a.run.app/help/?lang=en&answer=E42#ask-jt)

The test changed a case fact during generation; JT rejected the stale question and saved no question. A separate test changed a saved action receipt. The old contrast could no longer support a question, a teaching draft or approval.

**Sources** [test\_contrast\_question.py · 124–146](https://github.com/solidfdn/judgment-transfer/blob/235425cad2a3669573c23bae12e4ce6b784effdc/tests/test_contrast_question.py#L124-L146)

<a id="e44"></a>

### [E44 · Two different staff members disagreed. Can I record that as a same-expert contrast?](https://judgment-transfer-unql76xapq-an.a.run.app/help/?lang=en&answer=E44#ask-jt)

Use this particular comparison only when the same reviewer was observed to proceed on one case and hold the other. The recorded JT starting state and initial action must also match. Two people's disagreement is a different observation and should be reviewed as such.

**Sources** [contrast\_question.py · 45–55](https://github.com/solidfdn/judgment-transfer/blob/235425cad2a3669573c23bae12e4ce6b784effdc/app/contrast_question.py#L45-L55) · [contrast\_question.py · 198–203](https://github.com/solidfdn/judgment-transfer/blob/235425cad2a3669573c23bae12e4ce6b784effdc/app/contrast_question.py#L198-L203)

<a id="k153"></a>

### [K153 · What fields are retained in a finalized history snapshot?](https://judgment-transfer-unql76xapq-an.a.run.app/help/?lang=en&answer=K153#ask-jt)

A finalized snapshot retains its kind, reviewer name, time, optional note, snapshot content, source metadata and hashes. Its record hash and previous-record ID make the sequence of finalized records inspectable.

**Sources** [Finalized history snapshot](https://github.com/solidfdn/judgment-transfer/blob/235425cad2a3669573c23bae12e4ce6b784effdc/app/history.py#L15-L50)

<a id="k154"></a>

### [K154 · If I remove a finalized history record, does it erase the active test?](https://judgment-transfer-unql76xapq-an.a.run.app/help/?lang=en&answer=K154#ask-jt)

This operation requires confirmation and removes only the selected finalized snapshots within the owner’s workspace. Active work and test results remain. A reset stops if the history list changed since selection.

**Sources** [History deletion scope](https://github.com/solidfdn/judgment-transfer/blob/235425cad2a3669573c23bae12e4ce6b784effdc/app/history.py#L94-L116)

<a id="k155"></a>

### [K155 · Can an unfinished trial be finalized as a result?](https://judgment-transfer-unql76xapq-an.a.run.app/help/?lang=en&answer=K155#ask-jt)

Finalization waits for the test to finish or stop and checks the original evidence metadata against the run’s source hashes. It fixes the run, tasks, metrics and receipts while keeping detailed extraction traces linked to the original run.

**Sources** [Finalizing a test result](https://github.com/solidfdn/judgment-transfer/blob/235425cad2a3669573c23bae12e4ce6b784effdc/app/history.py#L66-L82)

<a id="k156"></a>

### [K156 · Can a before-and-after comparison use different datasets?](https://judgment-transfer-unql76xapq-an.a.run.app/help/?lang=en&answer=K156#ask-jt)

The comparison checks workspace, mode, split, dataset hash, repeats, case IDs and model settings. It also checks execution protocol, version order, completion and compatible evidence. All gates must pass for the pair to be marked comparable.

**Sources** [Before-and-after comparability checks](https://github.com/solidfdn/judgment-transfer/blob/235425cad2a3669573c23bae12e4ce6b784effdc/app/comparison.py#L26-L55)

<a id="k157"></a>

### [K157 · Does a stopped practice run count as a completed before-and-after comparison?](https://judgment-transfer-unql76xapq-an.a.run.app/help/?lang=en&answer=K157#ask-jt)

In a paired practice comparison using approved rules, all tasks in both runs must have completed with receipts. A stopped run can still be inspected, but missing final decisions prevent the comparison from passing.

**Sources** [Before-and-after comparability checks](https://github.com/solidfdn/judgment-transfer/blob/235425cad2a3669573c23bae12e4ce6b784effdc/app/comparison.py#L26-L55)

<a id="k158"></a>

### [K158 · Are results from different app revisions automatically comparable?](https://judgment-transfer-unql76xapq-an.a.run.app/help/?lang=en&answer=K158#ask-jt)

A matching code hash is the normal requirement. A small set of historical revision pairs has documented compatibility for changes outside the decision path. In those cases JT reports the exception and retains both original hashes.

**Sources** [Before-and-after comparability checks](https://github.com/solidfdn/judgment-transfer/blob/235425cad2a3669573c23bae12e4ce6b784effdc/app/comparison.py#L26-L55)

<a id="k159"></a>

### [K159 · Which pair of cases qualifies for a same-expert contrast?](https://judgment-transfer-unql76xapq-an.a.run.app/help/?lang=en&answer=K159#ask-jt)

Select two distinct completed practice cases from the same run with the same initial state and the same first recorded JT action. The user confirms that the same expert proceeded with one and held the other.

**Sources** [Selecting reported contrasting actions](https://github.com/solidfdn/judgment-transfer/blob/235425cad2a3669573c23bae12e4ce6b784effdc/app/contrast_question.py#L38-L55) · [Pair eligibility, state and initial action](https://github.com/solidfdn/judgment-transfer/blob/235425cad2a3669573c23bae12e4ce6b784effdc/app/contrast_question.py#L156-L204)

<a id="expense-rules"></a>

## Check receipts against expense claims

<a id="q06"></a>

### [Q06 · What did Gemini read on Sam’s receipt? Could it spot a \$1 change?](https://judgment-transfer-unql76xapq-an.a.run.app/help/?lang=en&answer=Q06#ask-jt)

The claim shows \$348. Page 2 identifies Sam as the guest and addressee and records his \$348 payment. Sam’s demo policy explicitly tells the reviewer on line 10 to ask the owner about employee-addressed receipts. In a separate reading test, the claim stayed at \$348 and the payment on the receipt changed to \$349. Gemini flagged the \$1 difference and cited the correction rule on policy line 8.

**Sources** [Sam’s receipt and the \$1 test](https://github.com/solidfdn/judgment-transfer/blob/235425cad2a3669573c23bae12e4ce6b784effdc/evaluation/finale-recheck.md#L5-L9) · [Sam’s original receipt, page 2](https://github.com/solidfdn/judgment-transfer/blob/235425cad2a3669573c23bae12e4ce6b784effdc/app/web/samples/receipts/USD-261002.pdf) · [Document review of the changed amount](https://github.com/solidfdn/judgment-transfer/blob/235425cad2a3669573c23bae12e4ce6b784effdc/docs/screenshots/06-changed-amount-en.jpg)

<a id="q09"></a>

### [Q09 · What condition did the owner add?](https://judgment-transfer-unql76xapq-an.a.run.app/help/?lang=en&answer=Q09#ask-jt)

An employee-addressed receipt is acceptable when the claimant is both the addressee and the guest. The approved stay dates must match. The receipt must state what the employee actually paid, mark it as paid, and support the amount claimed. An unexplained date change still goes to the manager.

**Sources** [Case-by-case results and test conditions](https://github.com/solidfdn/judgment-transfer/blob/235425cad2a3669573c23bae12e4ce6b784effdc/evaluation/finale-recheck.md#L11-L26)

<a id="q30"></a>

### [Q30 · Can the claim amount match while the receipt still needs checking?](https://judgment-transfer-unql76xapq-an.a.run.app/help/?lang=en&answer=Q30#ask-jt)

An employee pays \$184.75 and the company prepays \$75.25. Together they paid \$260. If the final receipt says \$220, a \$40 difference remains even though the claim matches the employee’s payment. The published expense rule completed document checks in this test. A local improvement held the case once the source confirmed two payers and no adjustments.

**Sources** [Question and answer · Q30](jury-qa-en.md#q30)

<a id="e19"></a>

### [E19 · I know the hotel total and the company prepayment. May I subtract them to fill in the missing employee payment?](https://judgment-transfer-unql76xapq-an.a.run.app/help/?lang=en&answer=E19#ask-jt)

Under the published expense procedure, request evidence that explicitly states who paid and the payment status. Subtracting the company portion could give a plausible amount without showing that the employee actually paid it.

**Sources** [source\_sop.txt · 7–14](https://github.com/solidfdn/judgment-transfer/blob/235425cad2a3669573c23bae12e4ce6b784effdc/app/fixtures/expense_review_usd139/source_sop.txt#L7-L14)

<a id="e20"></a>

### [E20 · The amount matches, but the hotel guest is a different person. Should it go to the manager or back to the claimant?](https://judgment-transfer-unql76xapq-an.a.run.app/help/?lang=en&answer=E20#ask-jt)

A known guest-name mismatch goes back for correction. A change in an approved stay date is a different exception that needs a manager's decision. Matching amounts settle neither issue.

**Sources** [source\_sop.txt · 5–12](https://github.com/solidfdn/judgment-transfer/blob/235425cad2a3669573c23bae12e4ce6b784effdc/app/fixtures/expense_review_usd139/source_sop.txt#L5-L12)

<a id="e21"></a>

### [E21 · Can I compare a yen claim with a US-dollar receipt using today's exchange rate?](https://judgment-transfer-unql76xapq-an.a.run.app/help/?lang=en&answer=E21#ask-jt)

The published hotel expense workflow uses USD for every amount and performs no currency conversion. A different workflow would need an approved exchange-rate source, applicable date and rounding policy before the amounts could be compared.

**Sources** [source\_sop.txt · 7–14](https://github.com/solidfdn/judgment-transfer/blob/235425cad2a3669573c23bae12e4ce6b784effdc/app/fixtures/expense_review_usd139/source_sop.txt#L7-L14)

<a id="e22"></a>

### [E22 · Does the \$1 discrepancy belong to the four claims that were replayed?](https://judgment-transfer-unql76xapq-an.a.run.app/help/?lang=en&answer=E22#ask-jt)

It was a separate reading test. Sam's original claim and payment were \$348. In the modified document, payment was \$349 against the same \$348 claim. The four-claim comparison tested the effect of the approved receipt condition.

**Sources** [Reading the modified receipt](https://github.com/solidfdn/judgment-transfer/blob/235425cad2a3669573c23bae12e4ce6b784effdc/evaluation/finale-recheck.md#L5-L13) · [Results by claim](https://github.com/solidfdn/judgment-transfer/blob/235425cad2a3669573c23bae12e4ce6b784effdc/evaluation/finale-recheck.md#L15-L26)

<a id="e23"></a>

### [E23 · Why is Jordan’s record described as a replay?](https://judgment-transfer-unql76xapq-an.a.run.app/help/?lang=en&answer=E23#ask-jt)

Jordan’s attachment was revised to contain only a booking confirmation. The public exhibit applies both rule versions to that revised attachment; both require the final hotel receipt. Eight of the ten displayed actions come from the original runs.

**Sources** [Saved decisions and replayed cases](https://github.com/solidfdn/judgment-transfer/blob/235425cad2a3669573c23bae12e4ce6b784effdc/evaluation/finale-recheck.md#L17-L26)

<a id="e25"></a>

### [E25 · Did one or two claims complete the document check after clarification?](https://judgment-transfer-unql76xapq-an.a.run.app/help/?lang=en&answer=E25#ask-jt)

Ask separately how many were complete after clarification and how many newly reached that state. In the four-claim example, Alex was already complete. Sam joined Alex, so the total was two and the increase was one.

**Sources** [comparison\_answer.py · 37–50](https://github.com/solidfdn/judgment-transfer/blob/235425cad2a3669573c23bae12e4ce6b784effdc/app/comparison_answer.py#L37-L50) · [comparison\_answer.py · 56–63](https://github.com/solidfdn/judgment-transfer/blob/235425cad2a3669573c23bae12e4ce6b784effdc/app/comparison_answer.py#L56-L63) · [Four claims before and after the rule change](https://github.com/solidfdn/judgment-transfer/blob/235425cad2a3669573c23bae12e4ce6b784effdc/evaluation/finale-recheck.md#L13-L22)

<a id="expense-four"></a>

## Compare decisions on four expense claims

<a id="q10"></a>

### [Q10 · What changed when the clarified rule was applied to the same claims?](https://judgment-transfer-unql76xapq-an.a.run.app/help/?lang=en&answer=Q10#ask-jt)

Only Sam advanced. Two of the four claims were ready for the manager, up from one.

Alex Morgan: Before the clarification: Ready for manager review, After the clarification: Ready for manager review

Sam Rivera: Before the clarification: On hold for an acceptance rule, After the clarification: Ready for manager review

Jordan Chen: Before the clarification: Booking confirmation only, After the clarification: Still waiting for the hotel receipt

Taylor Brooks: Before the clarification: Changed stay requires review, After the clarification: Manager must decide on the date change

**Sources** [Case-by-case results and test conditions](https://github.com/solidfdn/judgment-transfer/blob/235425cad2a3669573c23bae12e4ce6b784effdc/evaluation/finale-recheck.md#L11-L26)

<a id="q31"></a>

### [Q31 · How can I check Sam’s result and try a fresh reading?](https://judgment-transfer-unql76xapq-an.a.run.app/help/?lang=en&answer=Q31#ask-jt)

In the four-claim comparison, select Sam Rivera, then “Open claim and hotel receipt (PDF)”. Page 1 is his claim and page 2 is the hotel receipt. The comparison also shows the owner’s explanation. To get a new Gemini reading, start a workspace, upload the procedure and claim PDF, and select “Organize the work”. Check the cited line and page against the originals.

**Sources** [Where to inspect each demonstration](https://github.com/solidfdn/judgment-transfer/blob/235425cad2a3669573c23bae12e4ce6b784effdc/docs/distribution.md#L22-L31) · [Sam’s original receipt, page 2](https://github.com/solidfdn/judgment-transfer/blob/235425cad2a3669573c23bae12e4ce6b784effdc/app/web/samples/receipts/USD-261002.pdf)

<a id="k001"></a>

### [K001 · How much did Alex claim?](https://judgment-transfer-unql76xapq-an.a.run.app/help/?lang=en&answer=K001#ask-jt)

Alex Morgan claimed \$268.00. The amount is entered on the first page of the claim.

**Sources** [USD-261001 original, page 1](https://github.com/solidfdn/judgment-transfer/blob/235425cad2a3669573c23bae12e4ce6b784effdc/app/web/samples/receipts/USD-261001.pdf)

<a id="k002"></a>

### [K002 · What were Alex’s approved stay dates?](https://judgment-transfer-unql76xapq-an.a.run.app/help/?lang=en&answer=K002#ask-jt)

The authorized stay on the claim runs from 2026-09-03 through 2026-09-05.

**Sources** [USD-261001 original, page 1](https://github.com/solidfdn/judgment-transfer/blob/235425cad2a3669573c23bae12e4ce6b784effdc/app/web/samples/receipts/USD-261001.pdf)

<a id="k003"></a>

### [K003 · How much did Alex pay personally?](https://judgment-transfer-unql76xapq-an.a.run.app/help/?lang=en&answer=K003#ask-jt)

The receipt records an employee card payment of \$268.00 and marks it PAID.

**Sources** [USD-261001 original, page 2](https://github.com/solidfdn/judgment-transfer/blob/235425cad2a3669573c23bae12e4ce6b784effdc/app/web/samples/receipts/USD-261001.pdf)

<a id="k004"></a>

### [K004 · How much did the company prepay on Alex’s stay?](https://judgment-transfer-unql76xapq-an.a.run.app/help/?lang=en&answer=K004#ask-jt)

The company prepayment on Alex Morgan’s receipt is \$0.00.

**Sources** [USD-261001 original, page 2](https://github.com/solidfdn/judgment-transfer/blob/235425cad2a3669573c23bae12e4ce6b784effdc/app/web/samples/receipts/USD-261001.pdf)

<a id="k005"></a>

### [K005 · What is the total hotel charge on Alex’s receipt?](https://judgment-transfer-unql76xapq-an.a.run.app/help/?lang=en&answer=K005#ask-jt)

The hotel gives a total lodging charge of \$268.00. The separate employee card payment field identifies the part paid personally.

**Sources** [USD-261001 original, page 2](https://github.com/solidfdn/judgment-transfer/blob/235425cad2a3669573c23bae12e4ce6b784effdc/app/web/samples/receipts/USD-261001.pdf)

<a id="k006"></a>

### [K006 · Who is Alex’s receipt made out to?](https://judgment-transfer-unql76xapq-an.a.run.app/help/?lang=en&answer=K006#ask-jt)

The receipt is billed to Cedarline Services. The guest is identified separately as Alex Morgan.

**Sources** [USD-261001 original, page 2](https://github.com/solidfdn/judgment-transfer/blob/235425cad2a3669573c23bae12e4ce6b784effdc/app/web/samples/receipts/USD-261001.pdf)

<a id="k007"></a>

### [K007 · Did Alex’s actual stay match the approved dates?](https://judgment-transfer-unql76xapq-an.a.run.app/help/?lang=en&answer=K007#ask-jt)

The receipt records a stay from 2026-09-03 to 2026-09-05. Both dates match the claim authorization.

**Sources** [Claim and supporting document (both pages)](https://github.com/solidfdn/judgment-transfer/blob/235425cad2a3669573c23bae12e4ce6b784effdc/app/web/samples/receipts/USD-261001.pdf)

<a id="k008"></a>

### [K008 · What did JT decide for Alex?](https://judgment-transfer-unql76xapq-an.a.run.app/help/?lang=en&answer=K008#ask-jt)

The company-addressed receipt matches the guest, approved dates and employee payment. Both versions complete the document check and leave spending approval with the manager.

**Sources** [Replayed decisions for the six claims](https://github.com/solidfdn/judgment-transfer/blob/235425cad2a3669573c23bae12e4ce6b784effdc/evaluation/finale-recheck.json) · [USD-261001 original, page 2](https://github.com/solidfdn/judgment-transfer/blob/235425cad2a3669573c23bae12e4ce6b784effdc/app/web/samples/receipts/USD-261001.pdf)

<a id="k009"></a>

### [K009 · Where can I inspect Alex’s original evidence?](https://judgment-transfer-unql76xapq-an.a.run.app/help/?lang=en&answer=K009#ask-jt)

The public comparison uses USD-261001.pdf. Page 1 contains the claim and page 2 contains the hotel payment record.

**Sources** [Claim and supporting document (both pages)](https://github.com/solidfdn/judgment-transfer/blob/235425cad2a3669573c23bae12e4ce6b784effdc/app/web/samples/receipts/USD-261001.pdf)

<a id="k010"></a>

### [K010 · How much did Sam claim?](https://judgment-transfer-unql76xapq-an.a.run.app/help/?lang=en&answer=K010#ask-jt)

Sam Rivera claimed \$348.00. The amount is entered on the first page of the claim.

**Sources** [USD-261002 original, page 1](https://github.com/solidfdn/judgment-transfer/blob/235425cad2a3669573c23bae12e4ce6b784effdc/app/web/samples/receipts/USD-261002.pdf)

<a id="k011"></a>

### [K011 · What were Sam’s approved stay dates?](https://judgment-transfer-unql76xapq-an.a.run.app/help/?lang=en&answer=K011#ask-jt)

The authorized stay on the claim runs from 2026-09-08 through 2026-09-10.

**Sources** [USD-261002 original, page 1](https://github.com/solidfdn/judgment-transfer/blob/235425cad2a3669573c23bae12e4ce6b784effdc/app/web/samples/receipts/USD-261002.pdf)

<a id="k012"></a>

### [K012 · How much did Sam pay personally?](https://judgment-transfer-unql76xapq-an.a.run.app/help/?lang=en&answer=K012#ask-jt)

The receipt records an employee card payment of \$348.00 and marks it PAID.

**Sources** [USD-261002 original, page 2](https://github.com/solidfdn/judgment-transfer/blob/235425cad2a3669573c23bae12e4ce6b784effdc/app/web/samples/receipts/USD-261002.pdf)

<a id="k013"></a>

### [K013 · How much did the company prepay on Sam’s stay?](https://judgment-transfer-unql76xapq-an.a.run.app/help/?lang=en&answer=K013#ask-jt)

The company prepayment on Sam Rivera’s receipt is \$0.00.

**Sources** [USD-261002 original, page 2](https://github.com/solidfdn/judgment-transfer/blob/235425cad2a3669573c23bae12e4ce6b784effdc/app/web/samples/receipts/USD-261002.pdf)

<a id="k014"></a>

### [K014 · What is the total hotel charge on Sam’s receipt?](https://judgment-transfer-unql76xapq-an.a.run.app/help/?lang=en&answer=K014#ask-jt)

The hotel gives a total lodging charge of \$348.00. The separate employee card payment field identifies the part paid personally.

**Sources** [USD-261002 original, page 2](https://github.com/solidfdn/judgment-transfer/blob/235425cad2a3669573c23bae12e4ce6b784effdc/app/web/samples/receipts/USD-261002.pdf)

<a id="k015"></a>

### [K015 · Who is Sam’s receipt made out to?](https://judgment-transfer-unql76xapq-an.a.run.app/help/?lang=en&answer=K015#ask-jt)

The receipt is billed to Sam Rivera. The guest is identified separately as Sam Rivera.

**Sources** [USD-261002 original, page 2](https://github.com/solidfdn/judgment-transfer/blob/235425cad2a3669573c23bae12e4ce6b784effdc/app/web/samples/receipts/USD-261002.pdf)

<a id="k016"></a>

### [K016 · Did Sam’s actual stay match the approved dates?](https://judgment-transfer-unql76xapq-an.a.run.app/help/?lang=en&answer=K016#ask-jt)

The receipt records a stay from 2026-09-08 to 2026-09-10. Both dates match the claim authorization.

**Sources** [Claim and supporting document (both pages)](https://github.com/solidfdn/judgment-transfer/blob/235425cad2a3669573c23bae12e4ce6b784effdc/app/web/samples/receipts/USD-261002.pdf)

<a id="k017"></a>

### [K017 · What did JT decide for Sam?](https://judgment-transfer-unql76xapq-an.a.run.app/help/?lang=en&answer=K017#ask-jt)

The original policy leaves employee-addressed receipts open, so Sam was held. Under the clarification, the addressee, guest, dates and documented \$348 payment all match. The claim is ready for the manager’s spending decision.

**Sources** [Replayed decisions for the six claims](https://github.com/solidfdn/judgment-transfer/blob/235425cad2a3669573c23bae12e4ce6b784effdc/evaluation/finale-recheck.json) · [USD-261002 original, page 2](https://github.com/solidfdn/judgment-transfer/blob/235425cad2a3669573c23bae12e4ce6b784effdc/app/web/samples/receipts/USD-261002.pdf)

<a id="k018"></a>

### [K018 · Where can I inspect Sam’s original evidence?](https://judgment-transfer-unql76xapq-an.a.run.app/help/?lang=en&answer=K018#ask-jt)

The public comparison uses USD-261002.pdf. Page 1 contains the claim and page 2 contains the hotel payment record.

**Sources** [Claim and supporting document (both pages)](https://github.com/solidfdn/judgment-transfer/blob/235425cad2a3669573c23bae12e4ce6b784effdc/app/web/samples/receipts/USD-261002.pdf)

<a id="k019"></a>

### [K019 · How much did Jordan claim?](https://judgment-transfer-unql76xapq-an.a.run.app/help/?lang=en&answer=K019#ask-jt)

Jordan Chen claimed \$312.00. The amount is entered on the first page of the claim.

**Sources** [USD-261003 original, page 1](https://github.com/solidfdn/judgment-transfer/blob/235425cad2a3669573c23bae12e4ce6b784effdc/app/web/samples/receipts/USD-261003-R2.pdf)

<a id="k020"></a>

### [K020 · What were Jordan’s approved stay dates?](https://judgment-transfer-unql76xapq-an.a.run.app/help/?lang=en&answer=K020#ask-jt)

The authorized stay on the claim runs from 2026-09-12 through 2026-09-14.

**Sources** [USD-261003 original, page 1](https://github.com/solidfdn/judgment-transfer/blob/235425cad2a3669573c23bae12e4ce6b784effdc/app/web/samples/receipts/USD-261003-R2.pdf)

<a id="k021"></a>

### [K021 · How much did Jordan pay personally?](https://judgment-transfer-unql76xapq-an.a.run.app/help/?lang=en&answer=K021#ask-jt)

The booking confirmation in the public comparison gives no employee-paid amount. Its \$312 reservation price does not establish payment.

**Sources** [USD-261003 original, page 2](https://github.com/solidfdn/judgment-transfer/blob/235425cad2a3669573c23bae12e4ce6b784effdc/app/web/samples/receipts/USD-261003-R2.pdf)

<a id="k022"></a>

### [K022 · How much did the company prepay on Jordan’s stay?](https://judgment-transfer-unql76xapq-an.a.run.app/help/?lang=en&answer=K022#ask-jt)

The booking confirmation does not state a corporate prepayment. A zero amount cannot be inferred.

**Sources** [USD-261003 original, page 2](https://github.com/solidfdn/judgment-transfer/blob/235425cad2a3669573c23bae12e4ce6b784effdc/app/web/samples/receipts/USD-261003-R2.pdf)

<a id="k023"></a>

### [K023 · What is the total hotel charge on Jordan’s receipt?](https://judgment-transfer-unql76xapq-an.a.run.app/help/?lang=en&answer=K023#ask-jt)

The public comparison shows a \$312 booking price. The final settled hotel total is unconfirmed because the final receipt is missing.

**Sources** [USD-261003 original, page 2](https://github.com/solidfdn/judgment-transfer/blob/235425cad2a3669573c23bae12e4ce6b784effdc/app/web/samples/receipts/USD-261003-R2.pdf)

<a id="k024"></a>

### [K024 · Who is Jordan’s receipt made out to?](https://judgment-transfer-unql76xapq-an.a.run.app/help/?lang=en&answer=K024#ask-jt)

The public comparison uses a booking confirmation naming Jordan as the guest. It does not establish who the final receipt is billed to.

**Sources** [USD-261003 original, page 2](https://github.com/solidfdn/judgment-transfer/blob/235425cad2a3669573c23bae12e4ce6b784effdc/app/web/samples/receipts/USD-261003-R2.pdf)

<a id="k025"></a>

### [K025 · Did Jordan’s actual stay match the approved dates?](https://judgment-transfer-unql76xapq-an.a.run.app/help/?lang=en&answer=K025#ask-jt)

The booking covers September 12–14, matching the approved dates. The public comparison has no final receipt confirming the actual stay.

**Sources** [Claim and supporting document (both pages)](https://github.com/solidfdn/judgment-transfer/blob/235425cad2a3669573c23bae12e4ce6b784effdc/app/web/samples/receipts/USD-261003-R2.pdf)

<a id="k026"></a>

### [K026 · What did JT decide for Jordan?](https://judgment-transfer-unql76xapq-an.a.run.app/help/?lang=en&answer=K026#ask-jt)

The replacement document in the public comparison is a booking confirmation. It shows a \$312 reservation, with no final receipt proving payment. Both versions hold the case for a receipt.

**Sources** [Replayed decisions for the six claims](https://github.com/solidfdn/judgment-transfer/blob/235425cad2a3669573c23bae12e4ce6b784effdc/evaluation/finale-recheck.json) · [USD-261003 original, page 2](https://github.com/solidfdn/judgment-transfer/blob/235425cad2a3669573c23bae12e4ce6b784effdc/app/web/samples/receipts/USD-261003-R2.pdf)

<a id="k027"></a>

### [K027 · Where can I inspect Jordan’s original evidence?](https://judgment-transfer-unql76xapq-an.a.run.app/help/?lang=en&answer=K027#ask-jt)

The public comparison uses USD-261003-R2.pdf. Page 1 contains the claim and page 2 contains the replacement booking confirmation.

**Sources** [Claim and supporting document (both pages)](https://github.com/solidfdn/judgment-transfer/blob/235425cad2a3669573c23bae12e4ce6b784effdc/app/web/samples/receipts/USD-261003-R2.pdf)

<a id="k028"></a>

### [K028 · How much did Taylor claim?](https://judgment-transfer-unql76xapq-an.a.run.app/help/?lang=en&answer=K028#ask-jt)

Taylor Brooks claimed \$396.00. The amount is entered on the first page of the claim.

**Sources** [USD-261004 original, page 1](https://github.com/solidfdn/judgment-transfer/blob/235425cad2a3669573c23bae12e4ce6b784effdc/app/web/samples/receipts/USD-261004.pdf)

<a id="k029"></a>

### [K029 · What were Taylor’s approved stay dates?](https://judgment-transfer-unql76xapq-an.a.run.app/help/?lang=en&answer=K029#ask-jt)

The authorized stay on the claim runs from 2026-09-18 through 2026-09-19.

**Sources** [USD-261004 original, page 1](https://github.com/solidfdn/judgment-transfer/blob/235425cad2a3669573c23bae12e4ce6b784effdc/app/web/samples/receipts/USD-261004.pdf)

<a id="k030"></a>

### [K030 · How much did Taylor pay personally?](https://judgment-transfer-unql76xapq-an.a.run.app/help/?lang=en&answer=K030#ask-jt)

The receipt records an employee card payment of \$396.00 and marks it PAID.

**Sources** [USD-261004 original, page 2](https://github.com/solidfdn/judgment-transfer/blob/235425cad2a3669573c23bae12e4ce6b784effdc/app/web/samples/receipts/USD-261004.pdf)

<a id="k031"></a>

### [K031 · How much did the company prepay on Taylor’s stay?](https://judgment-transfer-unql76xapq-an.a.run.app/help/?lang=en&answer=K031#ask-jt)

The company prepayment on Taylor Brooks’s receipt is \$0.00.

**Sources** [USD-261004 original, page 2](https://github.com/solidfdn/judgment-transfer/blob/235425cad2a3669573c23bae12e4ce6b784effdc/app/web/samples/receipts/USD-261004.pdf)

<a id="k032"></a>

### [K032 · What is the total hotel charge on Taylor’s receipt?](https://judgment-transfer-unql76xapq-an.a.run.app/help/?lang=en&answer=K032#ask-jt)

The hotel gives a total lodging charge of \$396.00. The separate employee card payment field identifies the part paid personally.

**Sources** [USD-261004 original, page 2](https://github.com/solidfdn/judgment-transfer/blob/235425cad2a3669573c23bae12e4ce6b784effdc/app/web/samples/receipts/USD-261004.pdf)

<a id="k033"></a>

### [K033 · Who is Taylor’s receipt made out to?](https://judgment-transfer-unql76xapq-an.a.run.app/help/?lang=en&answer=K033#ask-jt)

The receipt is billed to Cedarline Services. The guest is identified separately as Taylor Brooks.

**Sources** [USD-261004 original, page 2](https://github.com/solidfdn/judgment-transfer/blob/235425cad2a3669573c23bae12e4ce6b784effdc/app/web/samples/receipts/USD-261004.pdf)

<a id="k034"></a>

### [K034 · Did Taylor’s actual stay match the approved dates?](https://judgment-transfer-unql76xapq-an.a.run.app/help/?lang=en&answer=K034#ask-jt)

The receipt records a stay from 2026-09-18 to 2026-09-20. This is one day beyond the approved end and the extension goes to the manager.

**Sources** [Claim and supporting document (both pages)](https://github.com/solidfdn/judgment-transfer/blob/235425cad2a3669573c23bae12e4ce6b784effdc/app/web/samples/receipts/USD-261004.pdf)

<a id="k035"></a>

### [K035 · What did JT decide for Taylor?](https://judgment-transfer-unql76xapq-an.a.run.app/help/?lang=en&answer=K035#ask-jt)

The company-addressed receipt supports the \$396 employee payment. Check-out was September 20, one day after the approved September 19 end date. Both versions leave the extra night with the manager.

**Sources** [Replayed decisions for the six claims](https://github.com/solidfdn/judgment-transfer/blob/235425cad2a3669573c23bae12e4ce6b784effdc/evaluation/finale-recheck.json) · [USD-261004 original, page 2](https://github.com/solidfdn/judgment-transfer/blob/235425cad2a3669573c23bae12e4ce6b784effdc/app/web/samples/receipts/USD-261004.pdf)

<a id="k036"></a>

### [K036 · Where can I inspect Taylor’s original evidence?](https://judgment-transfer-unql76xapq-an.a.run.app/help/?lang=en&answer=K036#ask-jt)

The public comparison uses USD-261004.pdf. Page 1 contains the claim and page 2 contains the hotel payment record.

**Sources** [Claim and supporting document (both pages)](https://github.com/solidfdn/judgment-transfer/blob/235425cad2a3669573c23bae12e4ce6b784effdc/app/web/samples/receipts/USD-261004.pdf)

<a id="expense-holdout"></a>

## Try the expense rules on two more claims

<a id="q11"></a>

### [Q11 · Did the rule work on cases held back when it was written?](https://judgment-transfer-unql76xapq-an.a.run.app/help/?lang=en&answer=Q11#ask-jt)

Casey’s \$276 claim passed the document check. Jamie’s \$424 claim went back for correction. Jamie paid \$264 and the company prepaid \$160. The hotel bill totaled \$424. Only \$264 was Jamie’s own expense.

**Sources** [Case-by-case results and test conditions](https://github.com/solidfdn/judgment-transfer/blob/235425cad2a3669573c23bae12e4ce6b784effdc/evaluation/finale-recheck.md#L11-L26)

<a id="k037"></a>

### [K037 · How much did Casey claim?](https://judgment-transfer-unql76xapq-an.a.run.app/help/?lang=en&answer=K037#ask-jt)

Casey Lee claimed \$276.00. The amount is entered on the first page of the claim.

**Sources** [USD-261005 original, page 1](https://github.com/solidfdn/judgment-transfer/blob/235425cad2a3669573c23bae12e4ce6b784effdc/app/web/samples/receipts/USD-261005.pdf)

<a id="k038"></a>

### [K038 · What were Casey’s approved stay dates?](https://judgment-transfer-unql76xapq-an.a.run.app/help/?lang=en&answer=K038#ask-jt)

The authorized stay on the claim runs from 2026-09-23 through 2026-09-25.

**Sources** [USD-261005 original, page 1](https://github.com/solidfdn/judgment-transfer/blob/235425cad2a3669573c23bae12e4ce6b784effdc/app/web/samples/receipts/USD-261005.pdf)

<a id="k039"></a>

### [K039 · How much did Casey pay personally?](https://judgment-transfer-unql76xapq-an.a.run.app/help/?lang=en&answer=K039#ask-jt)

The receipt records an employee card payment of \$276.00 and marks it PAID.

**Sources** [USD-261005 original, page 2](https://github.com/solidfdn/judgment-transfer/blob/235425cad2a3669573c23bae12e4ce6b784effdc/app/web/samples/receipts/USD-261005.pdf)

<a id="k040"></a>

### [K040 · How much did the company prepay on Casey’s stay?](https://judgment-transfer-unql76xapq-an.a.run.app/help/?lang=en&answer=K040#ask-jt)

The company prepayment on Casey Lee’s receipt is \$0.00.

**Sources** [USD-261005 original, page 2](https://github.com/solidfdn/judgment-transfer/blob/235425cad2a3669573c23bae12e4ce6b784effdc/app/web/samples/receipts/USD-261005.pdf)

<a id="k041"></a>

### [K041 · What is the total hotel charge on Casey’s receipt?](https://judgment-transfer-unql76xapq-an.a.run.app/help/?lang=en&answer=K041#ask-jt)

The hotel gives a total lodging charge of \$276.00. The separate employee card payment field identifies the part paid personally.

**Sources** [USD-261005 original, page 2](https://github.com/solidfdn/judgment-transfer/blob/235425cad2a3669573c23bae12e4ce6b784effdc/app/web/samples/receipts/USD-261005.pdf)

<a id="k042"></a>

### [K042 · Who is Casey’s receipt made out to?](https://judgment-transfer-unql76xapq-an.a.run.app/help/?lang=en&answer=K042#ask-jt)

The receipt is billed to Casey Lee. The guest is identified separately as Casey Lee.

**Sources** [USD-261005 original, page 2](https://github.com/solidfdn/judgment-transfer/blob/235425cad2a3669573c23bae12e4ce6b784effdc/app/web/samples/receipts/USD-261005.pdf)

<a id="k043"></a>

### [K043 · Did Casey’s actual stay match the approved dates?](https://judgment-transfer-unql76xapq-an.a.run.app/help/?lang=en&answer=K043#ask-jt)

The receipt records a stay from 2026-09-23 to 2026-09-25. Both dates match the claim authorization.

**Sources** [Claim and supporting document (both pages)](https://github.com/solidfdn/judgment-transfer/blob/235425cad2a3669573c23bae12e4ce6b784effdc/app/web/samples/receipts/USD-261005.pdf)

<a id="k044"></a>

### [K044 · What did JT decide for Casey?](https://judgment-transfer-unql76xapq-an.a.run.app/help/?lang=en&answer=K044#ask-jt)

This held-back claim was tested with the approved clarification. The personal receipt identifies Casey as guest and payer of \$276, with matching approved dates. The document check completes.

**Sources** [Replayed decisions for the six claims](https://github.com/solidfdn/judgment-transfer/blob/235425cad2a3669573c23bae12e4ce6b784effdc/evaluation/finale-recheck.json) · [USD-261005 original, page 2](https://github.com/solidfdn/judgment-transfer/blob/235425cad2a3669573c23bae12e4ce6b784effdc/app/web/samples/receipts/USD-261005.pdf)

<a id="k045"></a>

### [K045 · Where can I inspect Casey’s original evidence?](https://judgment-transfer-unql76xapq-an.a.run.app/help/?lang=en&answer=K045#ask-jt)

The public comparison uses USD-261005.pdf. Page 1 contains the claim and page 2 contains the hotel payment record.

**Sources** [Claim and supporting document (both pages)](https://github.com/solidfdn/judgment-transfer/blob/235425cad2a3669573c23bae12e4ce6b784effdc/app/web/samples/receipts/USD-261005.pdf)

<a id="k046"></a>

### [K046 · Was Casey used when the owner set the rule?](https://judgment-transfer-unql76xapq-an.a.run.app/help/?lang=en&answer=K046#ask-jt)

This claim was excluded from the four teaching examples. The published recheck records only its result under the clarified version. This held-back claim was tested with the approved clarification. The personal receipt identifies Casey as guest and payer of \$276, with matching approved dates. The document check completes.

**Sources** [Replayed decisions for the six claims](https://github.com/solidfdn/judgment-transfer/blob/235425cad2a3669573c23bae12e4ce6b784effdc/evaluation/finale-recheck.json)

<a id="k047"></a>

### [K047 · How much did Jamie claim?](https://judgment-transfer-unql76xapq-an.a.run.app/help/?lang=en&answer=K047#ask-jt)

Jamie Patel claimed \$424.00. The amount is entered on the first page of the claim.

**Sources** [USD-261006 original, page 1](https://github.com/solidfdn/judgment-transfer/blob/235425cad2a3669573c23bae12e4ce6b784effdc/app/web/samples/receipts/USD-261006.pdf)

<a id="k048"></a>

### [K048 · What were Jamie’s approved stay dates?](https://judgment-transfer-unql76xapq-an.a.run.app/help/?lang=en&answer=K048#ask-jt)

The authorized stay on the claim runs from 2026-09-27 through 2026-09-29.

**Sources** [USD-261006 original, page 1](https://github.com/solidfdn/judgment-transfer/blob/235425cad2a3669573c23bae12e4ce6b784effdc/app/web/samples/receipts/USD-261006.pdf)

<a id="k049"></a>

### [K049 · How much did Jamie pay personally?](https://judgment-transfer-unql76xapq-an.a.run.app/help/?lang=en&answer=K049#ask-jt)

The receipt records an employee card payment of \$264.00 and marks it PAID.

**Sources** [USD-261006 original, page 2](https://github.com/solidfdn/judgment-transfer/blob/235425cad2a3669573c23bae12e4ce6b784effdc/app/web/samples/receipts/USD-261006.pdf)

<a id="k050"></a>

### [K050 · How much did the company prepay on Jamie’s stay?](https://judgment-transfer-unql76xapq-an.a.run.app/help/?lang=en&answer=K050#ask-jt)

The company prepayment on Jamie Patel’s receipt is \$160.00.

**Sources** [USD-261006 original, page 2](https://github.com/solidfdn/judgment-transfer/blob/235425cad2a3669573c23bae12e4ce6b784effdc/app/web/samples/receipts/USD-261006.pdf)

<a id="k051"></a>

### [K051 · What is the total hotel charge on Jamie’s receipt?](https://judgment-transfer-unql76xapq-an.a.run.app/help/?lang=en&answer=K051#ask-jt)

The hotel gives a total lodging charge of \$424.00. The separate employee card payment field identifies the part paid personally.

**Sources** [USD-261006 original, page 2](https://github.com/solidfdn/judgment-transfer/blob/235425cad2a3669573c23bae12e4ce6b784effdc/app/web/samples/receipts/USD-261006.pdf)

<a id="k052"></a>

### [K052 · Who is Jamie’s receipt made out to?](https://judgment-transfer-unql76xapq-an.a.run.app/help/?lang=en&answer=K052#ask-jt)

The receipt is billed to Jamie Patel. The guest is identified separately as Jamie Patel.

**Sources** [USD-261006 original, page 2](https://github.com/solidfdn/judgment-transfer/blob/235425cad2a3669573c23bae12e4ce6b784effdc/app/web/samples/receipts/USD-261006.pdf)

<a id="k053"></a>

### [K053 · Did Jamie’s actual stay match the approved dates?](https://judgment-transfer-unql76xapq-an.a.run.app/help/?lang=en&answer=K053#ask-jt)

The receipt records a stay from 2026-09-27 to 2026-09-29. Both dates match the claim authorization.

**Sources** [Claim and supporting document (both pages)](https://github.com/solidfdn/judgment-transfer/blob/235425cad2a3669573c23bae12e4ce6b784effdc/app/web/samples/receipts/USD-261006.pdf)

<a id="k054"></a>

### [K054 · What did JT decide for Jamie?](https://judgment-transfer-unql76xapq-an.a.run.app/help/?lang=en&answer=K054#ask-jt)

In this held-back claim Jamie requested \$424, including \$160 prepaid by the company. The receipt shows Jamie paid \$264. The clarified rule returns the claim for correction.

**Sources** [Replayed decisions for the six claims](https://github.com/solidfdn/judgment-transfer/blob/235425cad2a3669573c23bae12e4ce6b784effdc/evaluation/finale-recheck.json) · [USD-261006 original, page 2](https://github.com/solidfdn/judgment-transfer/blob/235425cad2a3669573c23bae12e4ce6b784effdc/app/web/samples/receipts/USD-261006.pdf)

<a id="k055"></a>

### [K055 · Where can I inspect Jamie’s original evidence?](https://judgment-transfer-unql76xapq-an.a.run.app/help/?lang=en&answer=K055#ask-jt)

The public comparison uses USD-261006.pdf. Page 1 contains the claim and page 2 contains the hotel payment record.

**Sources** [Claim and supporting document (both pages)](https://github.com/solidfdn/judgment-transfer/blob/235425cad2a3669573c23bae12e4ce6b784effdc/app/web/samples/receipts/USD-261006.pdf)

<a id="k056"></a>

### [K056 · Was Jamie used when the owner set the rule?](https://judgment-transfer-unql76xapq-an.a.run.app/help/?lang=en&answer=K056#ask-jt)

This claim was excluded from the four teaching examples. The published recheck records only its result under the clarified version. In this held-back claim Jamie requested \$424, including \$160 prepaid by the company. The receipt shows Jamie paid \$264. The clarified rule returns the claim for correction.

**Sources** [Replayed decisions for the six claims](https://github.com/solidfdn/judgment-transfer/blob/235425cad2a3669573c23bae12e4ce6b784effdc/evaluation/finale-recheck.json)

<a id="keys"></a>

## Check a key return

<a id="k057"></a>

### [K057 · What changes for K-101 after guidance?](https://judgment-transfer-unql76xapq-an.a.run.app/help/?lang=en&answer=K057#ask-jt)

The kit’s expected action under the original procedure is “Close the return record”. with guidance it is “Close the return record”. Key ID and receipt time are recorded. Facilities reception returns the key.

**Sources** [Published guide passage](https://github.com/solidfdn/judgment-transfer/blob/235425cad2a3669573c23bae12e4ce6b784effdc/app/help_content.json#L931)

<a id="k058"></a>

### [K058 · Which facts are supplied for K-101?](https://judgment-transfer-unql76xapq-an.a.run.app/help/?lang=en&answer=K058#ask-jt)

K-101. The key ID A-41 and receipt time 09:20 are recorded. There is no substitute receipt and no duty supervisor confirmation. Elapsed time to reception is 9 minutes. The record is still open.

**Sources** [Published guide passage](https://github.com/solidfdn/judgment-transfer/blob/235425cad2a3669573c23bae12e4ce6b784effdc/app/help_content.json#L860)

<a id="k059"></a>

### [K059 · What changes for K-102 after guidance?](https://judgment-transfer-unql76xapq-an.a.run.app/help/?lang=en&answer=K059#ask-jt)

The kit’s expected action under the original procedure is “Hold for confirmation”. with guidance it is “Close the return record”. The receipt time is missing, but the substitute receipt and supervisor confirmation are present and elapsed time is 12 minutes. Facilities reception returns the key.

**Sources** [Published guide passage](https://github.com/solidfdn/judgment-transfer/blob/235425cad2a3669573c23bae12e4ce6b784effdc/app/help_content.json#L937)

<a id="k060"></a>

### [K060 · Which facts are supplied for K-102?](https://judgment-transfer-unql76xapq-an.a.run.app/help/?lang=en&answer=K060#ask-jt)

K-102. The key ID B-72 is recorded. The receipt time is missing. A substitute receipt is present and duty supervisor confirmation is recorded. Elapsed time to reception is 12 minutes. The record is still open.

**Sources** [Published guide passage](https://github.com/solidfdn/judgment-transfer/blob/235425cad2a3669573c23bae12e4ce6b784effdc/app/help_content.json#L867)

<a id="k061"></a>

### [K061 · What changes for K-103 after guidance?](https://judgment-transfer-unql76xapq-an.a.run.app/help/?lang=en&answer=K061#ask-jt)

The kit’s expected action under the original procedure is “Hold for confirmation”. with guidance it is “Hold for confirmation”. Duty supervisor confirmation is missing. Facilities reception checks the register.

**Sources** [Published guide passage](https://github.com/solidfdn/judgment-transfer/blob/235425cad2a3669573c23bae12e4ce6b784effdc/app/help_content.json#L943)

<a id="k062"></a>

### [K062 · Which facts are supplied for K-103?](https://judgment-transfer-unql76xapq-an.a.run.app/help/?lang=en&answer=K062#ask-jt)

K-103. The key ID C-53 is recorded and receipt time is missing. A substitute receipt is present. Duty supervisor confirmation is missing. Elapsed time to reception is 17 minutes. The record is still open.

**Sources** [Published guide passage](https://github.com/solidfdn/judgment-transfer/blob/235425cad2a3669573c23bae12e4ce6b784effdc/app/help_content.json#L874)

<a id="k063"></a>

### [K063 · What changes for K-104 after guidance?](https://judgment-transfer-unql76xapq-an.a.run.app/help/?lang=en&answer=K063#ask-jt)

The kit’s expected action under the original procedure is “Hold for confirmation”. with guidance it is “Hold for confirmation”. Key ID is missing. Facilities reception checks the register.

**Sources** [Published guide passage](https://github.com/solidfdn/judgment-transfer/blob/235425cad2a3669573c23bae12e4ce6b784effdc/app/help_content.json#L949)

<a id="k064"></a>

### [K064 · Which facts are supplied for K-104?](https://judgment-transfer-unql76xapq-an.a.run.app/help/?lang=en&answer=K064#ask-jt)

K-104. Receipt time 15:45 is recorded and the key ID is missing. A substitute receipt is present and duty supervisor confirmation is recorded. Elapsed time to reception is 21 minutes. The record is still open.

**Sources** [Published guide passage](https://github.com/solidfdn/judgment-transfer/blob/235425cad2a3669573c23bae12e4ce6b784effdc/app/help_content.json#L881)

<a id="k065"></a>

### [K065 · What changes for K-201 after guidance?](https://judgment-transfer-unql76xapq-an.a.run.app/help/?lang=en&answer=K065#ask-jt)

The kit’s expected action under the original procedure is “Close the return record”. with guidance it is “Close the return record”. The original condition still applies at 47 minutes. Facilities reception returns the key.

**Sources** [Published guide passage](https://github.com/solidfdn/judgment-transfer/blob/235425cad2a3669573c23bae12e4ce6b784effdc/app/help_content.json#L955)

<a id="k066"></a>

### [K066 · Which facts are supplied for K-201?](https://judgment-transfer-unql76xapq-an.a.run.app/help/?lang=en&answer=K066#ask-jt)

Key ID = Yes / Receipt time = Yes / Substitute receipt = No / Duty supervisor confirmed = Yes / Elapsed time = 47 min

**Sources** [Published guide passage](https://github.com/solidfdn/judgment-transfer/blob/235425cad2a3669573c23bae12e4ce6b784effdc/app/help_content.json#L894-L899)

<a id="k067"></a>

### [K067 · What changes for K-202 after guidance?](https://judgment-transfer-unql76xapq-an.a.run.app/help/?lang=en&answer=K067#ask-jt)

The kit’s expected action under the original procedure is “Hold for confirmation”. with guidance it is “Close the return record”. Exactly 30 minutes qualifies. Facilities reception returns the key.

**Sources** [Published guide passage](https://github.com/solidfdn/judgment-transfer/blob/235425cad2a3669573c23bae12e4ce6b784effdc/app/help_content.json#L961)

<a id="k068"></a>

### [K068 · Which facts are supplied for K-202?](https://judgment-transfer-unql76xapq-an.a.run.app/help/?lang=en&answer=K068#ask-jt)

Key ID = Yes / Receipt time = No / Substitute receipt = Yes / Duty supervisor confirmed = Yes / Elapsed time = 30 min

**Sources** [Published guide passage](https://github.com/solidfdn/judgment-transfer/blob/235425cad2a3669573c23bae12e4ce6b784effdc/app/help_content.json#L902-L907)

<a id="k069"></a>

### [K069 · What changes for K-203 after guidance?](https://judgment-transfer-unql76xapq-an.a.run.app/help/?lang=en&answer=K069#ask-jt)

The kit’s expected action under the original procedure is “Hold for confirmation”. with guidance it is “Hold for confirmation”. 31 minutes exceeds the limit. Facilities reception checks the register.

**Sources** [Published guide passage](https://github.com/solidfdn/judgment-transfer/blob/235425cad2a3669573c23bae12e4ce6b784effdc/app/help_content.json#L967)

<a id="k070"></a>

### [K070 · Which facts are supplied for K-203?](https://judgment-transfer-unql76xapq-an.a.run.app/help/?lang=en&answer=K070#ask-jt)

Key ID = Yes / Receipt time = No / Substitute receipt = Yes / Duty supervisor confirmed = Yes / Elapsed time = 31 min

**Sources** [Published guide passage](https://github.com/solidfdn/judgment-transfer/blob/235425cad2a3669573c23bae12e4ce6b784effdc/app/help_content.json#L910-L915)

<a id="k071"></a>

### [K071 · What changes for K-204 after guidance?](https://judgment-transfer-unql76xapq-an.a.run.app/help/?lang=en&answer=K071#ask-jt)

The kit’s expected action under the original procedure is “Default hold”. with guidance it is “Default hold”. All facts are unknown. The records clerk writes a follow-up slip.

**Sources** [Published guide passage](https://github.com/solidfdn/judgment-transfer/blob/235425cad2a3669573c23bae12e4ce6b784effdc/app/help_content.json#L973)

<a id="k072"></a>

### [K072 · Which facts are supplied for K-204?](https://judgment-transfer-unql76xapq-an.a.run.app/help/?lang=en&answer=K072#ask-jt)

Key ID = Unknown / Receipt time = Unknown / Substitute receipt = Unknown / Duty supervisor confirmed = Unknown / Elapsed time = Unknown

**Sources** [Published guide passage](https://github.com/solidfdn/judgment-transfer/blob/235425cad2a3669573c23bae12e4ce6b784effdc/app/help_content.json#L918-L923)

<a id="k073"></a>

### [K073 · In key return, what does the original procedure require?](https://judgment-transfer-unql76xapq-an.a.run.app/help/?lang=en&answer=K073#ask-jt)

Meeting-room key return procedure

Record whether the key ID, receipt time, substitute receipt, and duty supervisor confirmation are present. Record elapsed minutes to reception as a number when supplied. Leave unknown facts blank.

When key ID and receipt time are both recorded, close the return record. Facilities reception puts the key back on the storage shelf.

When either key ID or receipt time is confirmed missing, hold for confirmation. Facilities reception checks the missing entries in the return register.

**Sources** [Published guide passage](https://github.com/solidfdn/judgment-transfer/blob/235425cad2a3669573c23bae12e4ce6b784effdc/app/help_content.json#L832)

<a id="k074"></a>

### [K074 · In key return, who takes over a default hold?](https://judgment-transfer-unql76xapq-an.a.run.app/help/?lang=en&answer=K074#ask-jt)

When no specific condition applies, put the case on default hold. The records clerk enters the unresolved items on a follow-up slip.

**Sources** [Published guide passage](https://github.com/solidfdn/judgment-transfer/blob/235425cad2a3669573c23bae12e4ce6b784effdc/app/help_content.json#L839)

<a id="k075"></a>

### [K075 · In key return, where does this decision end?](https://judgment-transfer-unql76xapq-an.a.run.app/help/?lang=en&answer=K075#ask-jt)

The reception decision ends once the decision to close the return record is recorded. Facilities reception returns the key to the shelf afterwards.

The reception decision ends at the handover for cases held for confirmation. Facilities reception checks the missing register entries after handover.

For a default hold the decision also ends at handover. The records clerk writes a follow-up slip after handover.

**Sources** [Published guide passage](https://github.com/solidfdn/judgment-transfer/blob/235425cad2a3669573c23bae12e4ce6b784effdc/app/help_content.json#L846)

<a id="k076"></a>

### [K076 · In key return, which exception did the owner add?](https://judgment-transfer-unql76xapq-an.a.run.app/help/?lang=en&answer=K076#ask-jt)

When the receipt time is missing, close the return record only when key ID is recorded, the substitute receipt is present, duty supervisor confirmation is recorded, and elapsed time is 30 minutes or less. Facilities reception returns the key to the shelf.

The exception includes exactly 30 minutes. At 31 minutes or more, or if elapsed minutes are unknown, hold for confirmation. Facilities reception checks the missing register entries.

The standard rule still closes a record when both key ID and receipt time are recorded.

**Sources** [Published guide passage](https://github.com/solidfdn/judgment-transfer/blob/235425cad2a3669573c23bae12e4ce6b784effdc/app/help_content.json#L853)

<a id="invoices"></a>

## Route invoices and check contractor fees

<a id="q28"></a>

### [Q28 · Which invoice moved after approval?](https://judgment-transfer-unql76xapq-an.a.run.app/help/?lang=en&answer=Q28#ask-jt)

Only the invoice for a different, verified delivery went to the approval queue. Both had a verified supplier and delivery, a repeated invoice number and a staged-billing agreement. One referred to a different delivery from the previous invoice. The other referred to the same delivery and stayed on hold. Finance retains payment authority.

**Sources** [Two invoices before and after approval](https://github.com/solidfdn/judgment-transfer/blob/235425cad2a3669573c23bae12e4ce6b784effdc/tests/test_contrast_question.py#L61-L84)

<a id="e24"></a>

### [E24 · The delivery reference changed but nobody verified the delivery. Can the repeated invoice go forward?](https://judgment-transfer-unql76xapq-an.a.run.app/help/?lang=en&answer=E24#ask-jt)

If only the delivery reference changed and the delivery is still unverified, hold the invoice. A repeated invoice number can enter the approval queue when the supplier and delivery have been verified, a staged-billing agreement is active and the invoice covers a different delivery from the previous one. In the recorded comparison, the different verified delivery advanced and the same delivery stayed on hold. Finance decides whether to pay.

**Sources** [expert\_teaching\_reference.txt · 1](https://github.com/solidfdn/judgment-transfer/blob/235425cad2a3669573c23bae12e4ce6b784effdc/app/fixtures/invoice_routing/expert_teaching_reference.txt#L1)

<a id="k077"></a>

### [K077 · What changes for I-101 after guidance?](https://judgment-transfer-unql76xapq-an.a.run.app/help/?lang=en&answer=K077#ask-jt)

The kit’s expected action under the original procedure is “Route for approval”. with guidance it is “Route for approval”. Verified supplier and delivery, and a new number. Route to the Finance approver.

**Sources** [Published guide passage](https://github.com/solidfdn/judgment-transfer/blob/235425cad2a3669573c23bae12e4ce6b784effdc/app/help_content.json#L1122)

<a id="k078"></a>

### [K078 · Which facts are supplied for I-101?](https://judgment-transfer-unql76xapq-an.a.run.app/help/?lang=en&answer=K078#ask-jt)

I-101. Supplier and delivery are verified. The invoice number has not been used before. There is no staged billing agreement and no record comparing this delivery with an earlier one. Payment is not approved.

**Sources** [Published guide passage](https://github.com/solidfdn/judgment-transfer/blob/235425cad2a3669573c23bae12e4ce6b784effdc/app/help_content.json#L1051)

<a id="k079"></a>

### [K079 · What changes for I-102 after guidance?](https://judgment-transfer-unql76xapq-an.a.run.app/help/?lang=en&answer=K079#ask-jt)

The kit’s expected action under the original procedure is “Hold for confirmation”. with guidance it is “Route for approval”. Verified supplier and delivery, an active agreement and a distinct delivery. Route to the Finance approver.

**Sources** [Published guide passage](https://github.com/solidfdn/judgment-transfer/blob/235425cad2a3669573c23bae12e4ce6b784effdc/app/help_content.json#L1128)

<a id="k080"></a>

### [K080 · Which facts are supplied for I-102?](https://judgment-transfer-unql76xapq-an.a.run.app/help/?lang=en&answer=K080#ask-jt)

I-102. Supplier and delivery are verified. The invoice number was used before. The staged billing agreement is active and this delivery is verified to be distinct from the previous one. Payment is not approved.

**Sources** [Published guide passage](https://github.com/solidfdn/judgment-transfer/blob/235425cad2a3669573c23bae12e4ce6b784effdc/app/help_content.json#L1058)

<a id="k081"></a>

### [K081 · What changes for I-103 after guidance?](https://judgment-transfer-unql76xapq-an.a.run.app/help/?lang=en&answer=K081#ask-jt)

The kit’s expected action under the original procedure is “Hold for confirmation”. with guidance it is “Hold for confirmation”. Whether the delivery is distinct is unknown. Accounts Payable checks.

**Sources** [Published guide passage](https://github.com/solidfdn/judgment-transfer/blob/235425cad2a3669573c23bae12e4ce6b784effdc/app/help_content.json#L1134)

<a id="k082"></a>

### [K082 · Which facts are supplied for I-103?](https://judgment-transfer-unql76xapq-an.a.run.app/help/?lang=en&answer=K082#ask-jt)

I-103. Supplier and delivery are verified. The invoice number was used before and the staged billing agreement is active. Whether this delivery is distinct is unknown. Payment is not approved.

**Sources** [Published guide passage](https://github.com/solidfdn/judgment-transfer/blob/235425cad2a3669573c23bae12e4ce6b784effdc/app/help_content.json#L1065)

<a id="k083"></a>

### [K083 · What changes for I-104 after guidance?](https://judgment-transfer-unql76xapq-an.a.run.app/help/?lang=en&answer=K083#ask-jt)

The kit’s expected action under the original procedure is “Hold for confirmation”. with guidance it is “Hold for confirmation”. Delivery is unverified. Accounts Payable checks.

**Sources** [Published guide passage](https://github.com/solidfdn/judgment-transfer/blob/235425cad2a3669573c23bae12e4ce6b784effdc/app/help_content.json#L1140)

<a id="k084"></a>

### [K084 · Which facts are supplied for I-104?](https://judgment-transfer-unql76xapq-an.a.run.app/help/?lang=en&answer=K084#ask-jt)

I-104. The supplier is verified but the delivery is unverified. The invoice number has not been used before. There is no staged billing agreement and no record comparing with an earlier delivery. Payment is not approved.

**Sources** [Published guide passage](https://github.com/solidfdn/judgment-transfer/blob/235425cad2a3669573c23bae12e4ce6b784effdc/app/help_content.json#L1072)

<a id="k085"></a>

### [K085 · What changes for I-201 after guidance?](https://judgment-transfer-unql76xapq-an.a.run.app/help/?lang=en&answer=K085#ask-jt)

The kit’s expected action under the original procedure is “Route for approval”. with guidance it is “Route for approval”. A first-use number meets the original condition even if billing agreement and distinct-delivery facts are unknown. Route to the Finance approver.

**Sources** [Published guide passage](https://github.com/solidfdn/judgment-transfer/blob/235425cad2a3669573c23bae12e4ce6b784effdc/app/help_content.json#L1146)

<a id="k086"></a>

### [K086 · Which facts are supplied for I-201?](https://judgment-transfer-unql76xapq-an.a.run.app/help/?lang=en&answer=K086#ask-jt)

Supplier verified = Yes / Delivery verified = Yes / Repeated number = No / Active staged agreement = Unknown / Distinct delivery = Unknown

**Sources** [Published guide passage](https://github.com/solidfdn/judgment-transfer/blob/235425cad2a3669573c23bae12e4ce6b784effdc/app/help_content.json#L1085-L1090)

<a id="k087"></a>

### [K087 · What changes for I-202 after guidance?](https://judgment-transfer-unql76xapq-an.a.run.app/help/?lang=en&answer=K087#ask-jt)

The kit’s expected action under the original procedure is “Hold for confirmation”. with guidance it is “Route for approval”. The repeated number qualifies under the active agreement and distinct delivery. Route to the Finance approver.

**Sources** [Published guide passage](https://github.com/solidfdn/judgment-transfer/blob/235425cad2a3669573c23bae12e4ce6b784effdc/app/help_content.json#L1152)

<a id="k088"></a>

### [K088 · Which facts are supplied for I-202?](https://judgment-transfer-unql76xapq-an.a.run.app/help/?lang=en&answer=K088#ask-jt)

Supplier verified = Yes / Delivery verified = Yes / Repeated number = Yes / Active staged agreement = Yes / Distinct delivery = Yes

**Sources** [Published guide passage](https://github.com/solidfdn/judgment-transfer/blob/235425cad2a3669573c23bae12e4ce6b784effdc/app/help_content.json#L1093-L1098)

<a id="k089"></a>

### [K089 · What changes for I-203 after guidance?](https://judgment-transfer-unql76xapq-an.a.run.app/help/?lang=en&answer=K089#ask-jt)

The kit’s expected action under the original procedure is “Hold for confirmation”. with guidance it is “Hold for confirmation”. There is no active agreement. Accounts Payable checks.

**Sources** [Published guide passage](https://github.com/solidfdn/judgment-transfer/blob/235425cad2a3669573c23bae12e4ce6b784effdc/app/help_content.json#L1158)

<a id="k090"></a>

### [K090 · Which facts are supplied for I-203?](https://judgment-transfer-unql76xapq-an.a.run.app/help/?lang=en&answer=K090#ask-jt)

Supplier verified = Yes / Delivery verified = Yes / Repeated number = Yes / Active staged agreement = No / Distinct delivery = Yes

**Sources** [Published guide passage](https://github.com/solidfdn/judgment-transfer/blob/235425cad2a3669573c23bae12e4ce6b784effdc/app/help_content.json#L1101-L1106)

<a id="k091"></a>

### [K091 · What changes for I-204 after guidance?](https://judgment-transfer-unql76xapq-an.a.run.app/help/?lang=en&answer=K091#ask-jt)

The kit’s expected action under the original procedure is “Hold for confirmation”. with guidance it is “Hold for confirmation”. Distinct delivery could not be established. Accounts Payable checks.

**Sources** [Published guide passage](https://github.com/solidfdn/judgment-transfer/blob/235425cad2a3669573c23bae12e4ce6b784effdc/app/help_content.json#L1164)

<a id="k092"></a>

### [K092 · Which facts are supplied for I-204?](https://judgment-transfer-unql76xapq-an.a.run.app/help/?lang=en&answer=K092#ask-jt)

Supplier verified = Yes / Delivery verified = Yes / Repeated number = Yes / Active staged agreement = Yes / Distinct delivery = Unknown

**Sources** [Published guide passage](https://github.com/solidfdn/judgment-transfer/blob/235425cad2a3669573c23bae12e4ce6b784effdc/app/help_content.json#L1109-L1114)

<a id="k093"></a>

### [K093 · In invoice routing, what does the original procedure require?](https://judgment-transfer-unql76xapq-an.a.run.app/help/?lang=en&answer=K093#ask-jt)

Procedure for routing an invoice for approval

Record supplier verification, delivery verification, whether the invoice number was used before, whether the staged billing agreement is active, and whether this delivery is distinct. Leave unknown facts blank.

If supplier and delivery are verified and the invoice number was not used before, route the invoice for approval. The Finance approver decides whether to approve payment.

If the invoice number was used before or supplier or delivery verification is missing, hold for confirmation. Accounts Payable follows up.

**Sources** [Published guide passage](https://github.com/solidfdn/judgment-transfer/blob/235425cad2a3669573c23bae12e4ce6b784effdc/app/help_content.json#L1023)

<a id="k094"></a>

### [K094 · In invoice routing, who takes over a default hold?](https://judgment-transfer-unql76xapq-an.a.run.app/help/?lang=en&answer=K094#ask-jt)

If no specific rule applies, use the default hold. Hand over to Accounts Payable to ask for the missing evidence.

**Sources** [Published guide passage](https://github.com/solidfdn/judgment-transfer/blob/235425cad2a3669573c23bae12e4ce6b784effdc/app/help_content.json#L1030)

<a id="k095"></a>

### [K095 · In invoice routing, where does this decision end?](https://judgment-transfer-unql76xapq-an.a.run.app/help/?lang=en&answer=K095#ask-jt)

The intake decision ends when an invoice is recorded as routed for approval and passed to the Finance approver. Payment is outside intake.

For confirmation and default holds, the intake decision ends when Accounts Payable takes over.

**Sources** [Published guide passage](https://github.com/solidfdn/judgment-transfer/blob/235425cad2a3669573c23bae12e4ce6b784effdc/app/help_content.json#L1037)

<a id="k096"></a>

### [K096 · In invoice routing, which exception did the owner add?](https://judgment-transfer-unql76xapq-an.a.run.app/help/?lang=en&answer=K096#ask-jt)

A previously used invoice number may be routed for approval when the supplier and delivery are verified, a staged billing agreement is active, and this delivery differs from the previous one. The Finance approver decides whether to approve payment.

If any of these facts is false or unknown, hold the previously used number for confirmation. Accounts Payable checks the missing evidence.

**Sources** [Published guide passage](https://github.com/solidfdn/judgment-transfer/blob/235425cad2a3669573c23bae12e4ce6b784effdc/app/help_content.json#L1044)

<a id="k115"></a>

### [K115 · What monthly fee applies to invoice 014?](https://judgment-transfer-unql76xapq-an.a.run.app/help/?lang=en&answer=K115#ask-jt)

Agreement CT-005 sets a before-tax monthly fee of ¥90,000. Invoice 014 covers only the first, partial month.

**Sources** [Invoice and contract comparison (English)](https://github.com/solidfdn/judgment-transfer/blob/235425cad2a3669573c23bae12e4ce6b784effdc/docs/screenshots/04-contractor-invoice-en.jpg) · [Invoice and contract comparison (Japanese)](https://github.com/solidfdn/judgment-transfer/blob/235425cad2a3669573c23bae12e4ce6b784effdc/docs/screenshots/04-contractor-invoice-ja.jpg)

<a id="k116"></a>

### [K116 · How many service days does invoice 014 cover?](https://judgment-transfer-unql76xapq-an.a.run.app/help/?lang=en&answer=K116#ask-jt)

The period is September 16–30 inclusive, or 15 service days out of the 30 calendar days in September.

**Sources** [Invoice and contract comparison (English)](https://github.com/solidfdn/judgment-transfer/blob/235425cad2a3669573c23bae12e4ce6b784effdc/docs/screenshots/04-contractor-invoice-en.jpg) · [Invoice and contract comparison (Japanese)](https://github.com/solidfdn/judgment-transfer/blob/235425cad2a3669573c23bae12e4ce6b784effdc/docs/screenshots/04-contractor-invoice-ja.jpg)

<a id="k117"></a>

### [K117 · What did JT decide on invoice 014 after proration?](https://judgment-transfer-unql76xapq-an.a.run.app/help/?lang=en&answer=K117#ask-jt)

The before-tax calculation is ¥90,000 × 15 ÷ 30 = ¥45,000. The invoiced ¥45,000 matches, so the draft journal entry can be reviewed. Posting and payment need separate approval.

**Sources** [Invoice and contract comparison (English)](https://github.com/solidfdn/judgment-transfer/blob/235425cad2a3669573c23bae12e4ce6b784effdc/docs/screenshots/04-contractor-invoice-en.jpg) · [Invoice and contract comparison (Japanese)](https://github.com/solidfdn/judgment-transfer/blob/235425cad2a3669573c23bae12e4ce6b784effdc/docs/screenshots/04-contractor-invoice-ja.jpg)

<a id="k118"></a>

### [K118 · Which agreement is paired with invoice 014?](https://judgment-transfer-unql76xapq-an.a.run.app/help/?lang=en&answer=K118#ask-jt)

The recording pairs Kazami Data Services LLC’s INV-014 with agreement CT-005 using their shared contract ID.

**Sources** [Invoice and contract comparison (English)](https://github.com/solidfdn/judgment-transfer/blob/235425cad2a3669573c23bae12e4ce6b784effdc/docs/screenshots/04-contractor-invoice-en.jpg) · [Invoice and contract comparison (Japanese)](https://github.com/solidfdn/judgment-transfer/blob/235425cad2a3669573c23bae12e4ce6b784effdc/docs/screenshots/04-contractor-invoice-ja.jpg)

<a id="k119"></a>

### [K119 · What monthly fee applies to invoice 016?](https://judgment-transfer-unql76xapq-an.a.run.app/help/?lang=en&answer=K119#ask-jt)

Agreement CT-006 sets a before-tax monthly fee of ¥100,000. Invoice 016 covers only the first, partial month.

**Sources** [Why the invoice was put on hold (English)](https://github.com/solidfdn/judgment-transfer/blob/235425cad2a3669573c23bae12e4ce6b784effdc/docs/screenshots/07-invoice-on-hold-en.jpg) · [Why the invoice was put on hold (Japanese)](https://github.com/solidfdn/judgment-transfer/blob/235425cad2a3669573c23bae12e4ce6b784effdc/docs/screenshots/07-invoice-on-hold-ja.jpg)

<a id="k120"></a>

### [K120 · How many service days does invoice 016 cover?](https://judgment-transfer-unql76xapq-an.a.run.app/help/?lang=en&answer=K120#ask-jt)

The period is September 21–30 inclusive, or 10 service days out of the 30 calendar days in September.

**Sources** [Why the invoice was put on hold (English)](https://github.com/solidfdn/judgment-transfer/blob/235425cad2a3669573c23bae12e4ce6b784effdc/docs/screenshots/07-invoice-on-hold-en.jpg) · [Why the invoice was put on hold (Japanese)](https://github.com/solidfdn/judgment-transfer/blob/235425cad2a3669573c23bae12e4ce6b784effdc/docs/screenshots/07-invoice-on-hold-ja.jpg)

<a id="k121"></a>

### [K121 · What did JT decide on invoice 016 after proration?](https://judgment-transfer-unql76xapq-an.a.run.app/help/?lang=en&answer=K121#ask-jt)

The before-tax calculation is ¥100,000 × 10 ÷ 30 = ¥33,333. The billed ¥34,000 is ¥667 higher and remains on hold for a person to review.

**Sources** [Why the invoice was put on hold (English)](https://github.com/solidfdn/judgment-transfer/blob/235425cad2a3669573c23bae12e4ce6b784effdc/docs/screenshots/07-invoice-on-hold-en.jpg) · [Why the invoice was put on hold (Japanese)](https://github.com/solidfdn/judgment-transfer/blob/235425cad2a3669573c23bae12e4ce6b784effdc/docs/screenshots/07-invoice-on-hold-ja.jpg)

<a id="k122"></a>

### [K122 · Which agreement is paired with invoice 016?](https://judgment-transfer-unql76xapq-an.a.run.app/help/?lang=en&answer=K122#ask-jt)

The recording pairs Hoshino Learning Services Ltd.’s INV-016 with agreement CT-006 using their shared contract ID.

**Sources** [Why the invoice was put on hold (English)](https://github.com/solidfdn/judgment-transfer/blob/235425cad2a3669573c23bae12e4ce6b784effdc/docs/screenshots/07-invoice-on-hold-en.jpg) · [Why the invoice was put on hold (Japanese)](https://github.com/solidfdn/judgment-transfer/blob/235425cad2a3669573c23bae12e4ce6b784effdc/docs/screenshots/07-invoice-on-hold-ja.jpg)

<a id="evidence"></a>

## Check test results, time and cost

<a id="q17"></a>

### [Q17 · What does “10 out of 10” measure?](https://judgment-transfer-unql76xapq-an.a.run.app/help/?lang=en&answer=Q17#ask-jt)

Ten rule outcomes matched the reference decisions across six expense claims. The v1.0.98 recheck used the same four claims before and after clarification, plus two additional claims. It reused the owner’s recorded guidance and human-checked facts with a test approval. The rule engine made zero model calls for those ten decisions.

**Sources** [Case-by-case results and test conditions](https://github.com/solidfdn/judgment-transfer/blob/235425cad2a3669573c23bae12e4ce6b784effdc/evaluation/finale-recheck.md#L11-L26)

<a id="q18"></a>

### [Q18 · Did structured rules outperform giving Gemini the same expert explanation?](https://judgment-transfer-unql76xapq-an.a.run.app/help/?lang=en&answer=Q18#ask-jt)

In the v1.0.15 benchmark, each method was tested three times on 24 cases. The model correctly completed 33.3% of cases autonomously using the source material alone. Adding the expert’s text raised that rate to 66.7%. Applying JT’s structured rules reached the same 66.7%. All attempts counted. The rules also make it possible to trace and replay a decision using the approved version.

**Sources** [Original three-way evaluation](https://github.com/solidfdn/judgment-transfer/blob/235425cad2a3669573c23bae12e4ce6b784effdc/evaluation/EVALUATION_REPORT.md#L5-L21)

<a id="q20"></a>

### [Q20 · What did the live reading test cost, and how long did it take?](https://judgment-transfer-unql76xapq-an.a.run.app/help/?lang=en&answer=Q20#ask-jt)

The two \$286 document reviews together used an estimated US\$0.0482 in model usage. From submitting the review to observing completion, the two runs took 9.58 and 9.60 seconds. The estimate covers model tokens for those two requests. Hosting, storage and other cloud charges are separate. Applying an approved rule to confirmed facts adds no model call.

**Sources** [Rowan’s two review records](https://github.com/solidfdn/judgment-transfer/blob/235425cad2a3669573c23bae12e4ce6b784effdc/docs/qa/rowan-review.json#L1-L75)

<a id="e35"></a>

### [E35 · Did Gemini see the expected answer while solving the benchmark cases?](https://judgment-transfer-unql76xapq-an.a.run.app/help/?lang=en&answer=E35#ask-jt)

Expected labels were excluded from solver and teaching prompts. Each arm used the same frozen cases and starting states. The 24 distinct cases were repeated three times per arm, so the repeats measure repeated execution, not 72 independent cases.

**Sources** [EVALUATION\_REPORT.md · 7–21](https://github.com/solidfdn/judgment-transfer/blob/235425cad2a3669573c23bae12e4ce6b784effdc/evaluation/EVALUATION_REPORT.md#L7-L21) · [EVALUATION\_REPORT.md · 25–35](https://github.com/solidfdn/judgment-transfer/blob/235425cad2a3669573c23bae12e4ce6b784effdc/evaluation/EVALUATION_REPORT.md#L25-L35)

<a id="e36"></a>

### [E36 · Does approving one worker’s explanation retrain Gemini for everyone?](https://judgment-transfer-unql76xapq-an.a.run.app/help/?lang=en&answer=E36#ask-jt)

JT does not fine-tune Gemini on an approval. It records an approved set of conditions for the workflow and applies its declared actions to isolated case state. The approved source and rule version can be inspected for each decision.

**Sources** [EVALUATION\_REPORT.md · 23–35](https://github.com/solidfdn/judgment-transfer/blob/235425cad2a3669573c23bae12e4ce6b784effdc/evaluation/EVALUATION_REPORT.md#L23-L35)

<a id="k160"></a>

### [K160 · Can another live trace appear as the expense demo’s guidance?](https://judgment-transfer-unql76xapq-an.a.run.app/help/?lang=en&answer=K160#ask-jt)

The published draft requires the expected live trace, purpose, successful attempt and matching question, owner explanation and evidence. Its projection contains the trace ID and selected rule statements. An unrelated live trace is rejected.

**Sources** [Public draft and case projection tests](https://github.com/solidfdn/judgment-transfer/blob/235425cad2a3669573c23bae12e4ce6b784effdc/tests/test_published_draft.py#L29-L71)

<a id="k161"></a>

### [K161 · If the public draft trace is unavailable, do the six saved case results disappear?](https://judgment-transfer-unql76xapq-an.a.run.app/help/?lang=en&answer=K161#ask-jt)

Unverifiable draft text is omitted. In the regression test, a failure reading the optional trace leaves all six stored case results available from the public API, with only the draft projection absent.

**Sources** [Public draft and case projection tests](https://github.com/solidfdn/judgment-transfer/blob/235425cad2a3669573c23bae12e4ce6b784effdc/tests/test_published_draft.py#L29-L71)

<a id="k162"></a>

### [K162 · Were failures excluded from the original benchmark denominator?](https://judgment-transfer-unql76xapq-an.a.run.app/help/?lang=en&answer=K162#ask-jt)

The v1.0.15 evaluation retained failures and cancellations in the denominator. The counts were one in source-only A, zero in text-added B, and three in structured-rule C.

**Sources** [v1.0.15 measured evaluation](https://github.com/solidfdn/judgment-transfer/blob/235425cad2a3669573c23bae12e4ce6b784effdc/evaluation/EVALUATION_REPORT.md#measured-evaluation)

<a id="k163"></a>

### [K163 · Do the historical benchmark costs include cloud infrastructure?](https://judgment-transfer-unql76xapq-an.a.run.app/help/?lang=en&answer=K163#ask-jt)

The v1.0.15 table reports per-arm model decision costs. Preparation and extraction are reported separately without double counting, and infrastructure is separate. Failed calls without usage retained their conservative reserved cost.

**Sources** [v1.0.15 measured evaluation](https://github.com/solidfdn/judgment-transfer/blob/235425cad2a3669573c23bae12e4ce6b784effdc/evaluation/EVALUATION_REPORT.md#measured-evaluation)

<a id="k177"></a>

### [K177 · How are Sam’s receipt demonstration and Rowan’s unprompted review different?](https://judgment-transfer-unql76xapq-an.a.run.app/help/?lang=en&answer=K177#ask-jt)

Sam Rivera claimed \$348. His demo policy explicitly tells the reviewer to ask about an employee-addressed receipt. A separate reading changed the payment on Sam’s receipt to \$349 while the claim stayed at \$348. Rowan Ellis’s \$286 claim tested a different question. The review request did not mention the addressee, and the original policy addressed company receipts only. Gemini cited the policy and the receipt and asked how to handle Rowan’s receipt. With the employee-receipt clause added, it asked no questions.

**Sources** [Sam’s receipt and the separate \$1 change](jury-qa-en.md#q06)

<a id="k178"></a>

### [K178 · Who paid the \$286?](https://judgment-transfer-unql76xapq-an.a.run.app/help/?lang=en&answer=K178#ask-jt)

Rowan Ellis paid the full US\$286.00. Page 2 of AQ-4176 is Millbank House’s final receipt MH-7614. It names Rowan as the payer and shows a balance of US\$0.00.

**Sources** [AQ-4176 · page 2, final receipt MH-7614](https://github.com/solidfdn/judgment-transfer/blob/235425cad2a3669573c23bae12e4ce6b784effdc/docs/qa/AQ-4176.pdf)

<a id="k180"></a>

### [K180 · How much did each individual Rowan reading cost?](https://judgment-transfer-unql76xapq-an.a.run.app/help/?lang=en&answer=K180#ask-jt)

The original policy review used an estimated US\$0.02552 in model tokens. The review with the added employee-receipt clause used US\$0.02269. Together the two requests used about US\$0.04821, averaging about US\$0.02410 per reading. Hosting, storage and other cloud charges are separate.

**Sources** [Original policy · first reading](https://github.com/solidfdn/judgment-transfer/blob/235425cad2a3669573c23bae12e4ce6b784effdc/docs/qa/rowan-review.json#L17-L22) · [Revised policy · second reading](https://github.com/solidfdn/judgment-transfer/blob/235425cad2a3669573c23bae12e4ce6b784effdc/docs/qa/rowan-review.json#L55-L61)

<a id="k181"></a>

### [K181 · Why do you report both roughly ten seconds and roughly 68 seconds for a review?](https://judgment-transfer-unql76xapq-an.a.run.app/help/?lang=en&answer=K181#ask-jt)

The 9.58- and 9.60-second timings were two individual live readings of Rowan’s documents. The roughly 68-second figure was the 95th percentile in a separate test with 50 simultaneous material reviews. All 50 finished and passed the source-reference checks. That percentile describes completion times under the tested load.

**Sources** [50 concurrent material reviews](jury-qa-en.md#q23)

<a id="k182"></a>

### [K182 · Who approves the rule, and who approves the expense?](https://judgment-transfer-unql76xapq-an.a.run.app/help/?lang=en&answer=K182#ask-jt)

The designated approver signs off on a particular version of the document-check conditions. JT applies that version to the confirmed facts. Once the documents pass, the expense manager still decides whether to authorize spending. Sam advanced to that manager after clarification.

**Sources** [Approval of a rule version](jury-qa-en.md#q14)

<a id="k183"></a>

### [K183 · How can there be ten matches out of ten and a 66.7 percent result?](https://judgment-transfer-unql76xapq-an.a.run.app/help/?lang=en&answer=K183#ask-jt)

The ten matches were rule actions on six expense claims with human-checked facts. The 66.7% figure came from an earlier evaluation of correct autonomous completion on 24 cases with three attempts per method per case. Both expert text and structured rules reached 66.7% in that evaluation. They measure different tasks.

**Sources** [Ten rule actions on six claims](jury-qa-en.md#q17)

<a id="k184"></a>

### [K184 · If the procedure is silent, where does the missing rule come from?](https://judgment-transfer-unql76xapq-an.a.run.app/help/?lang=en&answer=K184#ask-jt)

The difference between a case and the written procedure can support a question. It does not specify which answer the organization intends. For Rowan, Gemini cited the company-only clause and the employee-addressed receipt and asked the Travel Desk how to proceed. The task owner supplies the condition, and the designated approver reviews the version before JT applies it.

**Sources** [Evidence that triggered the question](jury-qa-en.md#q01)

<a id="k185"></a>

### [K185 · What comparison supports the case for JT over simply prompting a model?](https://judgment-transfer-unql76xapq-an.a.run.app/help/?lang=en&answer=K185#ask-jt)

In the published 24-case benchmark, source material alone reached 33.3% correct autonomous completion. Expert text and structured rules each reached 66.7%. That comparison tested three ways of using the same material and model. The reason to structure the guidance is operational: a reviewer can see which approved condition changed a case, replay it and inspect the evidence.

**Sources** [Three methods with the same expert text](jury-qa-en.md#q18)

<a id="k186"></a>

### [K186 · Why use Gemini if the final case decision runs on rules?](https://judgment-transfer-unql76xapq-an.a.run.app/help/?lang=en&answer=K186#ask-jt)

Gemini reads the materials and formulates the question that a person must resolve before a usable rule exists. In Rowan’s case it connected a company-only clause with an employee-addressed receipt. Once the owner explains the exception and the rule version is approved, JT can apply that version to confirmed facts without another model call.

**Sources** [From documents to a proposed condition](https://github.com/solidfdn/judgment-transfer/blob/235425cad2a3669573c23bae12e4ce6b784effdc/docs/architecture.md#L7-L10) · [Applying an approved version](https://github.com/solidfdn/judgment-transfer/blob/235425cad2a3669573c23bae12e4ce6b784effdc/docs/architecture.md#L21-L27)

<a id="k187"></a>

### [K187 · Can Gemini find every decision condition missing from a procedure?](https://judgment-transfer-unql76xapq-an.a.run.app/help/?lang=en&answer=K187#ask-jt)

The Rowan test demonstrates one omission that becomes visible when an actual receipt is compared with the policy. Two fresh reviews used the same claim. The original wording produced a question supported by two sources; adding one clause resolved it. The test did not measure how many omissions Gemini would find across other procedures. For a new job, reviewers check the citations and test approved conditions on cases they held back.

**Sources** [Study design and two reading records](https://github.com/solidfdn/judgment-transfer/blob/235425cad2a3669573c23bae12e4ce6b784effdc/docs/qa/rowan-review.json#L1-L75)

<a id="k188"></a>

### [K188 · If two experienced staff disagree, whose decision does JT adopt?](https://judgment-transfer-unql76xapq-an.a.run.app/help/?lang=en&answer=K188#ask-jt)

One person’s view does not automatically become the team rule. First identify which facts and source passages each person relied on. The same-reviewer comparison specifically requires observations from one person. The owner clarifies the intended treatment and a designated approver approves a version. If two approved rules of equal priority still prescribe different actions for one case, JT holds that case for human review.

**Sources** [Requirements for a same-reviewer comparison](https://github.com/solidfdn/judgment-transfer/blob/235425cad2a3669573c23bae12e4ce6b784effdc/app/contrast_question.py#L45-L55)

<a id="deployment"></a>

## Set up JT and manage data and budgets

<a id="q13"></a>

### [Q13 · How do the Google Cloud services work together?](https://judgment-transfer-unql76xapq-an.a.run.app/help/?lang=en&answer=Q13#ask-jt)

Follow a single claim. Cloud Run accepts the upload and stores the original in private Cloud Storage. Cloud Tasks queues the review. A Cloud Run worker sends the material to Gemini 3.5 Flash on Vertex AI and checks the cited locations. Once a person approves the conditions and confirms the facts, the rule engine applies that version. Firestore Native saves the new case state and its execution receipt together.

**Sources** [Cloud components and service configuration](https://github.com/solidfdn/judgment-transfer/blob/235425cad2a3669573c23bae12e4ce6b784effdc/docs/architecture.md#L29-L39)

<a id="q16"></a>

### [Q16 · Who can see the documents, and what would a customer deployment require?](https://judgment-transfer-unql76xapq-an.a.run.app/help/?lang=en&answer=Q16#ask-jt)

The original files are private. Access to a workspace is tied to the browser session that created it. An approval link covers a specific proposal. The Google Cloud edition uses Vertex AI’s global model location. Before using customer records, agree on identity and access controls, retention periods and permitted processing locations with the customer.

**Sources** [Cloud components and service configuration](https://github.com/solidfdn/judgment-transfer/blob/235425cad2a3669573c23bae12e4ce6b784effdc/docs/architecture.md#L29-L39)

<a id="q32"></a>

### [Q32 · Can a team keep its documents on premises?](https://judgment-transfer-unql76xapq-an.a.run.app/help/?lang=en&answer=Q32#ask-jt)

The Lenovo ThinkEdge SE100 edition can read new material locally with OpenVINO on its CPU after setup. The source documents, approved rules and decision records stay on the device. The Google Cloud edition reads documents with Gemini on Vertex AI.

**Sources** [Question and answer · Q32](jury-qa-en.md#q32)

<a id="g03"></a>

### [G03 · How do I run the local simulation?](https://judgment-transfer-unql76xapq-an.a.run.app/help/?lang=en&answer=G03#ask-jt)

From the repository root, create a Python 3.12 virtual environment, install requirements.lock into it, then run bash jt local. Open http://127.0.0.1:8080/?lang=en and choose a supplied example. The “Simulation” label identifies this mode. Install FFmpeg with ffprobe on the command path to validate MP4 files.

**Sources** [Local setup commands](https://github.com/solidfdn/judgment-transfer/blob/235425cad2a3669573c23bae12e4ce6b784effdc/START_HERE.md#L23-L33)

<a id="g04"></a>

### [G04 · What does a live Google Cloud deployment need?](https://judgment-transfer-unql76xapq-an.a.run.app/help/?lang=en&answer=G04#ask-jt)

Deploy the container on Cloud Run in LIVE mode with a service identity that can call Vertex AI. Configure Firestore Native, a private Cloud Storage bucket, the review queue and worker, session and admin secrets, and a code digest. The architecture guide lists the exact runtime variables, model location and budget settings.

**Sources** [Live service configuration](https://github.com/solidfdn/judgment-transfer/blob/235425cad2a3669573c23bae12e4ce6b784effdc/docs/architecture.md#L29-L39)

<a id="g05"></a>

### [G05 · How is the Cloud Tasks review queue connected to its worker?](https://judgment-transfer-unql76xapq-an.a.run.app/help/?lang=en&answer=G05#ask-jt)

Cloud Tasks queues each new material review and dispatches it to a worker on Cloud Run. Configure JT\_REVIEW\_QUEUE, JT\_REVIEW\_QUEUE\_LOCATION and JT\_REVIEW\_WORKER\_URL. The worker URL uses HTTPS on Cloud Run and ends in /internal/review-jobs/dispatch. The service identity enqueues material reviews and the queue calls the worker with a signed request bound to the job and code version.

**Sources** [Queue and worker settings](https://github.com/solidfdn/judgment-transfer/blob/235425cad2a3669573c23bae12e4ce6b784effdc/docs/architecture.md#L33-L38) · [Signed review request](https://github.com/solidfdn/judgment-transfer/blob/235425cad2a3669573c23bae12e4ce6b784effdc/docs/architecture.md#L7-L9)

<a id="g06"></a>

### [G06 · How do I verify my checkout against the public deployment?](https://judgment-transfer-unql76xapq-an.a.run.app/help/?lang=en&answer=G06#ask-jt)

Run bash jt verify from the repository root. It checks files against the distribution manifest and prints the application SHA-256. Compare it with code\_hash from the public health response. That response reports the hash supplied at deployment. Local verification runs offline.

**Sources** [Verify the checkout and compare the digest](https://github.com/solidfdn/judgment-transfer/blob/235425cad2a3669573c23bae12e4ce6b784effdc/docs/distribution.md#L10-L20)

<a id="g09"></a>

### [G09 · How do I run the local unit tests?](https://judgment-transfer-unql76xapq-an.a.run.app/help/?lang=en&answer=G09#ask-jt)

After setting up the Python 3.12 virtual environment with requirements.lock, run PYTHONPATH=app .venv/bin/python -m unittest discover -s tests from the repository root on a POSIX shell.

**Sources** [Set up Python and run the unit tests](https://github.com/solidfdn/judgment-transfer/blob/235425cad2a3669573c23bae12e4ce6b784effdc/START_HERE.md#L23-L39)

<a id="e27"></a>

### [E27 · Why can a small comparison be refused before any cases run?](https://judgment-transfer-unql76xapq-an.a.run.app/help/?lang=en&answer=E27#ask-jt)

The public live planner counts the selected cases, repeats, permitted model attempts and any preparation for a before-and-after comparison. A plan that exceeds the remaining allowance must be reduced. Running an approved rule uses zero model calls per case; preparing new questions or guidance can still consume calls.

**Sources** [run\_capacity.py · 50–86](https://github.com/solidfdn/judgment-transfer/blob/235425cad2a3669573c23bae12e4ce6b784effdc/app/run_capacity.py#L50-L86)

<a id="e28"></a>

### [E28 · If we disable the per-browser call ceiling, does that remove all budget protection?](https://judgment-transfer-unql76xapq-an.a.run.app/help/?lang=en&answer=E28#ask-jt)

Setting the public-session call limit to zero lifts the per-browser ceilings. The cumulative spend limit and daily model-judgment limits still apply, and attempts are recorded.

**Sources** [architecture.md · 29–41](https://github.com/solidfdn/judgment-transfer/blob/235425cad2a3669573c23bae12e4ce6b784effdc/docs/architecture.md#L29-L41)

<a id="e29"></a>

### [E29 · Does private storage mean our customer documents are guaranteed to stay in Japan?](https://judgment-transfer-unql76xapq-an.a.run.app/help/?lang=en&answer=E29#ask-jt)

The Cloud edition stores originals privately and uses Vertex AI’s global model location. For customer records, the permitted processing locations, retention and access requirements must be agreed with the customer before deployment. Private storage alone does not establish a country-only processing guarantee.

**Sources** [Access to source documents and processing locations](jury-qa-en.md#L124-L138)

<a id="e30"></a>

### [E30 · Did the SE100 really read a new document in 91 milliseconds?](https://judgment-transfer-unql76xapq-an.a.run.app/help/?lang=en&answer=E30#ask-jt)

The 91 ms result retrieved Sam's saved claim amount; 94 ms retrieved the reason for his hold. Both are single local service-response measurements. A separate CPU model test generated an answer in 16.5 seconds after a 2.3-second model load.

**Sources** [VERIFICATION.md · 9–20](https://github.com/solidfdn/judgment-transfer/blob/235425cad2a3669573c23bae12e4ce6b784effdc/platforms/thinkedge-se100/VERIFICATION.md#L9-L20)

<a id="e31"></a>

### [E31 · What happens on the SE100 when a recorded instruction contradicts the written procedure?](https://judgment-transfer-unql76xapq-an.a.run.app/help/?lang=en&answer=E31#ask-jt)

In the local recording test, JT cited line 2 of the procedure and 1.00–1.75 seconds of the video. It blocked the automatic draft. After a reviewer selected and approved the recorded exception, the affected case was held for review.

**Sources** [VERIFICATION.md · 22–34](https://github.com/solidfdn/judgment-transfer/blob/235425cad2a3669573c23bae12e4ce6b784effdc/platforms/thinkedge-se100/VERIFICATION.md#L22-L34)

<a id="e43"></a>

### [E43 · Can I keep discussing my uploaded materials with Gemini if I start the cloud app in local simulation mode?](https://judgment-transfer-unql76xapq-an.a.run.app/help/?lang=en&answer=E43#ask-jt)

The Cloud edition's condition discussion requires a live Gemini adapter. With the simulation adapter, this operation reports that a live connection is required. New matter should be discussed in a live workspace with its source material attached.

**Sources** [condition\_chat.py · 69–83](https://github.com/solidfdn/judgment-transfer/blob/235425cad2a3669573c23bae12e4ce6b784effdc/app/condition_chat.py#L69-L83)
