# Judgment Transfer for Lenovo ThinkEdge SE100

[日本語](README_ja.md) · [Architecture](ARCHITECTURE.md) · [Installation](README-SE100-Application-EN.md) · [Operator guide](README-SE100-Workspace-EN.md) · [Verification](VERIFICATION.md)

**`1.0.98-se100.40` · SOLIFAN · Ubuntu Server 24.04 LTS (x86-64) · Python 3.12**

A travel policy says that a hotel receipt is usually addressed to the company. Under what conditions may Finance accept one addressed to the employee? With Judgment Transfer (JT), a reviewer checks the originals and explains the missing condition. An approver authorizes a version. Applying the original and revised conditions to the same cases shows which decisions change and why.

## What changed after approval?

Open the four-claim travel expense demo from the Japanese home page. Two receipts are both for ¥18,600 and both name the employee. Rei's folio confirms the employee payment. Ei's still needs a payment statement. Once the designated approver accepts the expense reviewer's clarification, only Rei's claim moves to manager review. The demo can also recheck Ei's claim with the additional statement.

![SE100 .40 compares two hotel folios with the same total and different employee-payment evidence](screenshots/domestic-payment-comparison-ja.png)

Local OpenVINO inference reads the two folios and provides applicable policy citations. The workspace explanation field and Ask JT accept Japanese and English dictation. The SE100 transcribes each recording and displays the editable text. [Example materials](app/fixtures/domestic_expense/) · [Help and dictation](README-SE100-Workspace-EN.md#help-and-dictation) · [Verification](VERIFICATION.md)

### Saved comparison

In the saved expense example, Sam is the only claimant whose document check moves from on hold to complete. The approved clarification specifies how to verify an employee-addressed receipt, including the guest, dates and employee payment. The expense then goes to the manager for approval.

![Four claims compared before and after approval; only Sam’s document check changes](screenshots/approved-comparison-en.jpg)

The workspace can answer why Sam’s claim was held and how much he claimed, with evidence from the saved comparison. On the physical SE100, the service returned those answers in **94 ms and 91 ms**, respectively, in one observation per question using the Japanese wording. In a separate stand-alone CPU inference test on the same SE100, generating a one-sentence answer about a policy took 16.5 seconds. [Measurement method and results](VERIFICATION.md#physical-device)

## Review a new case against its originals

In the meeting-room key return example, one document records zero minutes to acknowledgement and a second records eight. JT shows both originals for the reviewer to reconcile. The working case name and entered values are saved on the SE100 and can be reopened in the same browser. A case accepts up to five originals. [Operator guide](README-SE100-Workspace-EN.md)

![A resumed key-return case shows its saved entries and references for the conflicting elapsed times of zero and eight minutes](screenshots/case-review-resumed-en.jpg)

The saved expense comparison and key-return screenshots show the released `.20` application in a development browser. The expense comparison was originally saved on the Google Cloud edition. The key-return originals were uploaded to the SE100 edition.

## What runs on the SE100?

| Stage | Implementation and output |
| --- | --- |
| Read the material | JT extracts text from plain text and PDF files, uses OCR for images and recorded screens, and uses Whisper for speech. OpenVINO GenAI runs Qwen2.5-7B-Instruct INT4 on the CPU to propose items for review from the source passages. |
| Approve and apply conditions | A reviewer checks the facts against the originals. The approver authorizes the decision conditions. The shared rule engine applies the approved version to confirmed case facts and records the next action or a hold. |
| Inspect the result | Originals, approval history and the versions used for each decision stay on the SE100. A Windows browser connects over an SSH tunnel on the local network. |

The tested SE100 had an **Intel Core Ultra 5 225H and 32 GB of installed memory**. Inference ran on the CPU. Once models and dependencies are provisioned, the workspace can operate with the SE100 and a browser on the same local network. [Architecture and supported inputs](ARCHITECTURE.md) · [Application source](app/)

## Set up the SE100

Follow the steps for a fresh installation or an update from `.39`. The installation guide covers the model and package downloads, starting the service and connecting from Windows. [Installation guide](README-SE100-Application-EN.md) · [Operator guide](README-SE100-Workspace-EN.md) · [Verification procedure and results](VERIFICATION.md)
