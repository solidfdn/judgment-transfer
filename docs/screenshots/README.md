# Inside the Judgment Transfer demo

[Project overview](../../README.md) · [日本語](README_ja.md)

These frames come from the English and Japanese Grand Finale recordings. The expense walkthrough is available on Cloud Run. The contractor invoice example was recorded in the local application used for the final.

## What did Gemini read?

The owner uploaded the expense policy (`expense_policy.txt`) and Sam Rivera’s claim and hotel receipt (`USD-261002.pdf`) to the same workspace. Both files are visible before **Organize the work** starts the review.

![The two uploaded files and the button that starts the review](00-uploaded-documents.jpg)

The receipt lists Sam’s payment. The policy says when a company-addressed receipt is acceptable, but leaves employee-addressed receipts to the task owner. Gemini asks about that gap and points to line 10. After the owner clarifies the rule, the approval record shows who approved version 1 and when.

[Gemini’s question and policy excerpt](01-missing-rule.jpg) · [The approved version](02-approved-guidance.jpg) · [Open the policy and receipt in the public walkthrough](https://judgment-transfer-unql76xapq-an.a.run.app/assets/demo/index.html?lang=en#1)

To test whether the actual file contents mattered, the team changed one receipt field. The claim stayed at **$348** and the receipt’s employee-paid amount became **$349**. This detail from the recording pairs the payment lines with Gemini’s question and its citation of policy line 8.

![Claim amount of $348, employee payment of $349, and Gemini’s question about returning the claim for correction](06-changed-amount-en.jpg)

## Which decisions changed?

Sam’s original **$348** claim moved from hold to manager review. Three other claims kept their outcomes. In two subsequent cases, Casey’s documents passed and Jamie’s claim was returned because it included a company prepayment.

| Inspect the recording | What to verify |
|---|---|
| [The same four claims](02-verify-change.jpg) | Document checks complete rose from one to two. Sam’s record gives the reason and next action. |
| [Jamie’s correction](03-new-cases-handover.jpg) | The claim is $424. The employee paid $264, and the company prepaid $160. The record cites line 8. |

[Compare the original four](https://judgment-transfer-unql76xapq-an.a.run.app/assets/demo/index.html?lang=en#2) · [Try the two additional claims](https://judgment-transfer-unql76xapq-an.a.run.app/assets/demo/index.html?lang=en#3)

## What happens with a contractor invoice?

The service agreement gives a monthly fee. The owner supplies the missing rule for a partial first month. With calendar-day proration, invoice **014** matches the calculated **¥45,000** and can proceed to draft journal review. For invoice **016**, the calculated fee is **¥33,333** and the contractor billed **¥34,000**. The **¥667** difference stays with a person for review.

![Invoice 016 remains on hold after approval, with the monthly fee, billed amount, and prorated calculation visible](07-invoice-on-hold-en.jpg)

[Contract fields and link to the original PDF (Japanese screen)](05-contract-evidence-ja.jpg) · [Matching invoice 014](04-contractor-invoice-en.jpg)
