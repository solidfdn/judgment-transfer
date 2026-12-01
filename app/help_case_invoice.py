"""Invoice routing examples for the read-only JT help simulation."""

LABEL = ("Supplier invoice routing", "仕入先請求書の承認回付")
FIXTURE = "invoice_routing"
POLICY_FILE = "domain_v1_reference.json"
SOURCE_FILES = {"invoice_sop": "source_sop.txt", "invoice_teaching": "expert_teaching_reference.txt"}

# The slugs map directly to the three truth values interpreted by JT.
_TRUTH_VALUES = {"yes": True, "no": False, "unknown": None}


def options(positive, negative, positive_ja, negative_ja):
    return [("yes", positive, positive_ja), ("no", negative, negative_ja),
            ("unknown", "Evidence missing", "判断に使う記録がない")]


FIELDS = [
    ("supplier_verified", "Supplier identity", "仕入先の本人確認",
     options("Verified", "Verification failed", "確認済み", "確認失敗")),
    ("delivery_verified", "Delivery evidence", "納品の確認",
     options("Verified", "Verification failed", "確認済み", "確認失敗")),
    ("number_repeated", "Invoice number", "請求書番号",
     options("Previously used", "No previous use", "既出", "初出")),
    ("staged_agreement", "Active staged-billing agreement", "有効な分割請求契約",
     options("In place", "No agreement", "あり", "なし")),
    ("distinct_delivery", "Delivery reference compared with earlier invoice", "前回請求との納品参照の比較",
     options("Different delivery", "Same delivery", "別の納品", "同じ納品")),
]
ACTIONS = {
    "hold_case": ("Hold the invoice for clarification.", "請求書を保留し、担当者に確認します。"),
    "route_approval": ("Route the invoice to the approval queue.", "請求書を承認待ちに回します。"),
}
RULES = {
    "inv_regular": (
        "The supplier and delivery are verified, and this invoice number is new. The original procedure permits routing it for approval.",
        "仕入先と納品が確認済みで、請求書番号は初出です。元の手順に従って承認待ちに回せます。",
    ),
    "inv_staged": (
        "The invoice number was used before. The supplier and delivery are verified, a staged-billing agreement is active and this delivery differs from the earlier one. The reference exception permits approval routing. Finance retains payment authority.",
        "請求書番号は既出ですが、仕入先と納品は確認済みです。有効な分割請求契約があり、前回と別の納品であるため、補足条件に従って承認待ちに回せます。支払を決めるのは経理です。",
    ),
}


def facts(choices):
    return {field: _TRUTH_VALUES[choices[field]] for field, *_ in FIELDS}


def default_reason(choices, values, lang):
    ja = lang == "ja"
    for key, label, label_ja, _ in FIELDS[:2]:
        if values[key] is not True:
            if values[key] is None:
                return (f"{label_ja}の記録がありません。承認待ちに回す前に担当者の確認が必要です。" if ja else
                        f"The record does not establish {label.lower()}. Verification is required before routing the invoice.")
            return (f"{label_ja}に失敗しています。承認待ちに回す条件を満たしません。" if ja else
                    f"The check for {label.lower()} failed. The invoice does not meet the routing conditions.")
    if values["number_repeated"] is None:
        return ("番号が既出かを判断する記録がありません。請求書番号の履歴を確認します。" if ja else
                "The billing record does not establish whether the number is new. Check the invoice-number history.")
    if values["staged_agreement"] is not True:
        if values["staged_agreement"] is False:
            return ("請求書番号が既出で、有効な分割請求契約がありません。" if ja else
                    "The invoice number was used before, and there is no active staged-billing agreement.")
        return ("請求書番号が既出です。分割請求契約の有効性を示す記録が必要です。" if ja else
                "The invoice number was used before. Evidence of an active staged-billing agreement is missing.")
    if values["distinct_delivery"] is False:
        return ("請求書番号が既出で、前回と同じ納品です。別の納品を対象とする補足条件を満たしません。" if ja else
                "The number and delivery both repeat. The staged-billing exception requires a different delivery.")
    return ("請求書番号が既出です。前回と別の納品を示す記録を確認します。" if ja else
            "The number was used before. Evidence that this delivery differs from the earlier one is missing.")
