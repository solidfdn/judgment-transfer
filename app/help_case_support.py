"""Bilingual inputs and explanations for the simulated support triage case."""

LABEL = ("Support triage", "サポートの優先度")
FIXTURE = "support_triage"
POLICY_FILE = "domain_v1_reference.json"
SOURCE_FILES = {
    "support_sop": "source_sop.txt",
    "support_teaching": "expert_teaching_reference.txt",
}

UNKNOWN = ("unknown", "Unknown", "不明")
FIELDS = [
    ("verified", "Incident evidence", "障害の証拠", [
        ("yes", "Verified", "検証済み"), ("no", "Unverified", "未検証"), UNKNOWN]),
    ("interrupted", "Service interruption", "サービスの停止", [
        ("yes", "Interrupted", "停止あり"), ("no", "Service available", "停止なし"), UNKNOWN]),
    ("affected_users", "Affected users in the report", "報告された影響人数", [
        ("19", "19 users", "19人"), ("20", "20 users", "20人"), UNKNOWN]),
    ("time_critical", "Is a time-critical task blocked?", "時間制約の厳しい業務が止まっていますか", [
        ("yes", "Yes", "はい"), ("no", "No", "いいえ"), UNKNOWN]),
    ("hours_to_deadline", "Time until the business deadline", "業務の締め切りまでの時間", [
        ("119m", "1 hour 59 minutes", "1時間59分"),
        ("120m", "Exactly 2 hours", "ちょうど2時間"),
        ("121m", "2 hours 1 minute", "2時間1分"), UNKNOWN]),
    ("workaround", "Viable workaround", "実行可能な回避策", [
        ("yes", "Available", "あり"), ("no", "None", "なし"), UNKNOWN]),
]

ACTIONS = {
    "route_high": ("Route to high priority", "高優先度に振り分ける"),
    "route_standard": ("Route to standard priority", "通常優先度に振り分ける"),
    "hold_case": ("Hold for clarification", "確認が済むまで保留する"),
}

RULES = {
    "sup_wide": (
        "The interruption is verified and affects at least 20 people. The procedure assigns high priority.",
        "検証済みのサービス停止で、影響は20人以上です。手順書では高優先度に振り分けます。"),
    "sup_available": (
        "The evidence confirms that the service is available. The procedure assigns standard priority.",
        "サービスが利用できることを証拠で確認済みです。手順書では通常優先度に振り分けます。"),
    "sup_critical": (
        "Fewer than 20 people are affected, but a time-critical task is blocked, its deadline is "
        "within two hours, and there is no viable workaround. The owner’s guidance assigns high priority.",
        "影響は20人未満ですが、時間制約の厳しい業務が止まり、締め切りまで2時間以内で、"
        "実行可能な回避策もありません。担当者の判断基準では高優先度です。"),
    "sup_workaround": (
        "For this smaller interruption the business impact and deadline are known, and a viable "
        "workaround is available. The owner’s guidance assigns standard priority.",
        "20人未満の停止で、業務への影響と締め切りは確認済みです。実行可能な回避策があるため、"
        "担当者の判断基準では通常優先度です。"),
    "sup_not_critical": (
        "This smaller interruption does not block a time-critical task. The deadline and workaround "
        "status are known, so the owner’s guidance assigns standard priority.",
        "20人未満の停止で、時間制約の厳しい業務は止まっていません。締め切りと回避策の有無も"
        "確認できているため、担当者の判断基準では通常優先度です。"),
    "sup_later": (
        "For this smaller interruption, the task impact and workaround status are known. The deadline "
        "is more than two hours away, so the owner’s guidance assigns standard priority.",
        "20人未満の停止で、業務への影響と回避策の有無は確認済みです。締め切りまで2時間を"
        "超えているため、担当者の判断基準では通常優先度です。"),
}


def facts(choices):
    """Convert displayed minutes to the hours required by the native policy."""
    boolean = {"yes": True, "no": False, "unknown": None}
    return {
        "verified": boolean[choices["verified"]],
        "interrupted": boolean[choices["interrupted"]],
        "affected_users": {"19": 19, "20": 20, "unknown": None}[choices["affected_users"]],
        "time_critical": boolean[choices["time_critical"]],
        "hours_to_deadline": {"119m": 119 / 60, "120m": 2, "121m": 121 / 60,
                              "unknown": None}[choices["hours_to_deadline"]],
        "workaround": boolean[choices["workaround"]],
    }


def default_reason(choices, facts, lang):
    """Explain the first unresolved triage step for the supplied facts."""
    ja = lang == "ja"
    if choices["verified"] == "no":
        return ("障害の報告は未検証です。優先度を付ける前に、報告内容を証拠と照合してください。"
                if ja else "The incident report is unverified. Check it against the evidence before assigning priority.")
    if facts["verified"] is None:
        return ("障害の証拠を検証したかどうかが不明です。まず検証状況を確認してください。"
                if ja else "The verification status is unknown. Establish whether the incident evidence has been checked.")
    if facts["interrupted"] is None:
        return ("サービスが停止したかどうかが不明です。停止の有無を確認してください。"
                if ja else "The record does not establish whether the service was interrupted. Confirm its availability.")
    if facts["affected_users"] is None:
        return ("影響人数が不明です。20人以上の停止かを判定するため、人数を確認してください。"
                if ja else "The affected-user count is unknown. Confirm it to establish whether the 20-user threshold is met.")
    details = {
        "time_critical": ("whether a time-critical task is blocked", "時間制約の厳しい業務が止まっているか"),
        "hours_to_deadline": ("the time remaining until the deadline", "締め切りまでの時間"),
        "workaround": ("whether a viable workaround exists", "実行可能な回避策の有無"),
    }
    missing = [(japanese if ja else english) for key, (english, japanese) in details.items()
               if facts[key] is None]
    if missing:
        if ja:
            return "20人未満の停止です。" + "、".join(missing) + "を確認してから振り分けてください。"
        checks = missing[0] if len(missing) == 1 else ", ".join(missing[:-1]) + " and " + missing[-1]
        return "This interruption affects fewer than 20 people. Confirm " + checks + " before routing."
    return ("元の手順書では、20人未満の停止は業務への影響を確認するため保留します。"
            if ja else "The original procedure holds smaller interruptions for clarification of the business impact.")
