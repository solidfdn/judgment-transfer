# Grand Finale evidence

[English walkthrough](../README.md) · [日本語の実演案内](../README_ja.md) · [Case-by-case data and file hashes](finale-recheck.json)

## What Gemini read

Sam Rivera claimed **$348** for a hotel stay. Page 2 of his receipt names Sam as both guest and addressee. Line 10 of the policy asks the owner to supply the missing acceptance conditions for an employee-addressed receipt. The material review identified that gap and showed both source locations. In a separate document-reading test, the employee payment was changed to **$349** while the claim stayed at **$348**. Gemini identified the **$1 difference** between the two documents and pointed to line 8 of the policy for the correction rule.

[Policy, line 10](../app/fixtures/expense_review_usd139/source_sop.txt#L10) · [Original claim and receipt, page 2](https://judgment-transfer-unql76xapq-an.a.run.app/assets/samples/receipts/USD-261002.pdf#page=2) · [Recorded result of the $1 test](../docs/screenshots/06-changed-amount-en.jpg)

## What the approved conditions did

The task owner approved a specific version of the receipt guidance. The confirmation covered the guest, addressee, stay dates, employee-paid amount and payment status. A completed document check sends the claim to a manager for the spending decision.

| Claim and supporting PDF | Before the clarification | With the approved clarification |
|---|---|---|
| [Alex Morgan](../app/web/samples/receipts/USD-261001.pdf) | Ready for manager approval | Ready for manager approval |
| [Sam Rivera](../app/web/samples/receipts/USD-261002.pdf) | Hold for the receipt acceptance conditions | Ready for manager approval |
| [Jordan Chen](../app/web/samples/receipts/USD-261003-R2.pdf) | Awaiting the hotel receipt | Awaiting the hotel receipt |
| [Taylor Brooks](../app/web/samples/receipts/USD-261004.pdf) | Manager to review the changed stay | Manager to review the changed stay |
| [Casey Lee](../app/web/samples/receipts/USD-261005.pdf) | Reserved for first use | Ready for manager approval |
| [Jamie Patel](../app/web/samples/receipts/USD-261006.pdf) | Reserved for first use | Return for correction. Of the $424 claimed, the employee paid $264 and the company prepaid $160. |

The November 28 workspace test on v1.0.98 reused the recorded owner guidance and human-checked case facts. A test approval applied that guidance in the new workspace. Its ten actions matched the public example and a separate evaluation of the reference rules. The total comprises four cases before clarification, the same four after clarification, and two cases entering for the first time. This measures agreement on these six claims. Document reading is demonstrated separately above.

The public exhibit was first recorded on v1.0.39. Eight displayed actions come from the original runs. For Jordan, the exhibit replays both rule versions against a revised attachment that contains only a booking confirmation. The original preparation recorded two model attempts. The ten rule actions required no model calls.

[Public comparison record](https://judgment-transfer-unql76xapq-an.a.run.app/api/v1/demo/expense) · [Case-by-case recheck](finale-recheck.json) · [Revised booking attachment handling](../app/expense_demo_replay.py)
