"""Hospitality expense what-ifs for the receipt revision 139 reference policies.

Each combination is a hypothetical case. The caller selects one policy version
and the common JT evaluator selects the action. No workspace state is changed.
"""

LABEL = ('Hotel expense claims', '宿泊費の精算')
FIXTURE = 'expense_review_usd139'
POLICY_FILE = 'rules_v1_reference.json'
SOURCE_FILES = {
    'expense_sop': 'source_sop.txt',
    'expense_teaching_draft': 'expert_teaching_reference.txt',
}

FIELDS = [
    ('bill_to', 'Who is the receipt billed to?', '領収書の宛名は誰ですか。',
     [('company', 'The employer named in the procedure', '規程に記載された勤務先'),
      ('claimant', 'The employee making the claim', '申請者本人'),
      ('other', 'A different organization', '別の会社'),
      ('missing', 'No addressee is shown', '宛名の記載なし')]),
    ('guest', 'Who stayed at the hotel?', '領収書の宿泊者欄には誰が記載されていますか。',
     [('claimant', 'The claimant is listed as the guest', '申請者本人'),
      ('other', 'A different guest is listed', '申請者とは別の人'),
      ('missing', 'The guest name is missing', '宿泊者名の記載なし')]),
    ('stay', 'How does the stay compare with the approved dates?', '承認済みの日程と領収書の宿泊日は一致しますか。',
     [('match', 'Both dates match', '到着日・出発日とも一致'),
      ('early_arrival', 'Arrived one day early', '到着日が1日早い'),
      ('late_arrival', 'Arrived one day late', '到着日が1日遅い'),
      ('early_departure', 'Left one day early', '出発日が1日早い'),
      ('late_departure', 'Stayed one extra night', '出発日が1日遅い（延泊）'),
      ('start_missing', 'Arrival date missing', '到着日の記載なし'),
      ('end_missing', 'Departure date missing', '出発日の記載なし')]),
    ('amount', 'How much is claimed, and what amount is listed for the employee?', '申請額と、領収書に記載された本人負担額はいくらですか。',
     [('match', '$80 claimed; $80 listed for the employee', '申請80ドル、本人負担80ドル'),
      ('above', '$100 claimed; $80 for the employee and $20 prepaid by the company', '申請100ドル、本人負担80ドル、会社前払20ドル'),
      ('below', '$60 claimed; $80 listed for the employee', '申請60ドル、本人負担80ドル'),
      ('missing', '$80 claimed; employee amount missing, $100 total and $20 company prepayment shown', '申請80ドル、本人負担額の記載なし。総額100ドル、会社前払20ドル')]),
    ('payment', 'What payment status does the receipt show for the employee?', '領収書に記載された本人負担分の支払状況はどうですか。',
     [('paid', 'Paid', '支払済み'),
      ('due', 'Payment outstanding', '未払い'),
      ('missing', 'No payment status shown', '支払状況の記載なし')]),
]

# These names and dates are illustrative, not transcriptions of the six
# historical cases. Amounts are USD. The company prepaid $20 of the $100 bill.
_CLAIMANT = 'Lee Park'
_DATE_RANGE = {
    'match': ('2026-09-15', '2026-09-20'),
    'early_arrival': ('2026-09-14', '2026-09-20'),
    'late_arrival': ('2026-09-16', '2026-09-20'),
    'early_departure': ('2026-09-15', '2026-09-19'),
    'late_departure': ('2026-09-15', '2026-09-21'),
    'start_missing': (None, '2026-09-20'),
    'end_missing': ('2026-09-15', None),
}


def facts(choices):
    start, end = _DATE_RANGE[choices['stay']]
    claimed, employee = {'match': (80, 80), 'above': (100, 80),
                         'below': (60, 80), 'missing': (80, None)}[choices['amount']]
    return {
        'claimant_name': _CLAIMANT,
        'claimed_amount_usd': claimed,
        'approved_stay_start': _DATE_RANGE['match'][0],
        'approved_stay_end': _DATE_RANGE['match'][1],
        'receipt_addressee_name': {'company': 'Cedarline Services', 'claimant': _CLAIMANT,
                                   'other': 'Metro Travel Services', 'missing': None}[choices['bill_to']],
        'receipt_guest_name': {'claimant': _CLAIMANT, 'other': 'Riley Kim', 'missing': None}[choices['guest']],
        'receipt_stay_start': start,
        'receipt_stay_end': end,
        'employee_payment_amount_usd': employee,
        'employee_payment_status': {'paid': 'PAID', 'due': 'UNPAID', 'missing': None}[choices['payment']],
        'receipt_total_usd': 100,
        'company_payment_amount_usd': 20,
        'exception_note': '',
    }


ACTIONS = {
    'hold_case': ('Hold the claim for review.', '申請を保留します。'),
    'return_for_correction': ('Return the claim for correction.', '申請を訂正に戻します。'),
    'ready_for_approval': ('Forward the checked documents to the manager for the spending decision.',
                           '書類確認を終え、支出承認のため上長に回します。'),
}

RULES = {
    'expense_changed_stay': (
        'A hotel stay date differs from the approved trip. The manager must review the changed stay first.',
        '領収書の宿泊日程が承認内容と異なります。まず上長が変更後の日程を確認します。'),
    'expense_guest_mismatch': (
        'The named guest differs from the employee claiming the expense. Ask for a corrected claim or guest record.',
        '領収書の宿泊者名が申請者と異なります。申請内容または宿泊者の記録を訂正する必要があります。'),
    'expense_company_amount_mismatch': (
        'The company-addressed receipt identifies an employee payment marked paid. The amount claimed differs from that payment.',
        '会社宛の領収書に記載された本人の支払済み金額と、申請額が一致しません。'),
    'expense_personal_amount_mismatch': (
        'The employee is both addressee and guest, but the claim differs from the employee payment marked paid. Apply the amount-correction rule.',
        '宛名・宿泊者とも申請者本人ですが、本人の支払済み金額と申請額が異なるため、金額の訂正が必要です。'),
    'expense_company_complete': (
        'The receipt is billed to the employer. The guest and stay dates match, and the employee payment marked paid equals the claim.',
        '宛名は勤務先です。宿泊者と日程が一致し、領収書に支払済みと記載された本人支払額と申請額も一致します。'),
    'expense_personal_complete': (
        'Under the clarified rule, a receipt billed to the claimant qualifies when the guest and dates match and the stated employee payment is marked paid and equals the claim.',
        '補足後の条件では本人宛も受け付けます。宿泊者は本人で日程も一致し、支払済みの本人支払額が申請額と一致します。'),
}


def default_reason(choices, facts, lang):
    """Explain the first blocking fact for the clarified reference policy."""
    if facts['receipt_stay_start'] is None:
        message = ('Ask for the missing hotel arrival date before checking the approved trip.',
                   '承認済みの日程に照合するため、領収書にない到着日を確認します。')
    elif facts['receipt_stay_end'] is None:
        message = ('Ask for the missing hotel departure date before checking the approved trip.',
                   '承認済みの日程に照合するため、領収書にない出発日を確認します。')
    elif facts['receipt_guest_name'] is None:
        message = ('The hotel document does not name its guest. Obtain the guest name to match it to the claimant.',
                   '宿泊者名が記載されていません。申請者と照合できる宿泊記録を確認します。')
    elif choices['bill_to'] == 'missing':
        message = ('Verify the addressee. The receipt does not show whether it was billed to the employer or the claimant.',
                   '領収書の宛名が不明です。勤務先宛か申請者本人宛かを確認します。')
    elif choices['bill_to'] == 'other':
        message = ('The receipt is billed to a different organization. Neither covered addressee matches, so clarification is needed.',
                   '宛名は別の会社で、勤務先宛・申請者本人宛のどちらの受付条件にも該当しません。扱いを確認します。')
    elif choices['payment'] == 'due':
        message = ('The employee portion is outstanding. Obtain evidence of payment before completing the document check.',
                   '本人負担分は未払いです。書類確認を完了するには、本人が支払ったことを示す資料が必要です。')
    elif choices['payment'] == 'missing':
        message = ('The employee payment status is unstated. Obtain evidence showing whether the employee has paid.',
                   '本人負担分の支払状況が不明です。本人が支払済みかを確認できる資料が必要です。')
    elif facts['employee_payment_amount_usd'] is None:
        message = ('Obtain the amount explicitly paid by the employee. The $100 total and $20 company prepayment cannot replace that evidence.',
                   '本人が支払った額の記載が必要です。総額100ドルと会社前払20ドルの差額からは確定できません。')
    else:
        message = ('The original procedure covers company-addressed receipts. It refers employee-addressed receipts to the task owner.',
                   '当初の規程は勤務先宛の領収書を対象にしています。本人宛の扱いは業務担当者に確認します。')
    return message[1 if lang == 'ja' else 0]
