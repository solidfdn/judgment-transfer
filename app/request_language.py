"""Output language for generated prose. Quotes and typed records stay literal."""
from contextvars import ContextVar

# Per request. Existing direct backend callers do not depend on Flask.
_request_language = ContextVar('jt_request_language', default=None)


def select_language(header):
    return _request_language.set(header if header in ('en', 'ja') else None)


def clear_language(token):
    _request_language.reset(token)


def language():
    return _request_language.get()


def localized(instruction, default=None):
    language = _request_language.get() or default
    if language is None:
        return instruction
    name = 'Japanese' if language == 'ja' else 'English'
    return (instruction+' Write newly generated user-facing prose in clear '+name+
            ', including summaries, findings, questions, reasons and new display labels. '
            'Keep all source quotations and recorded string values verbatim in their original language. '
            'Preserve existing labels, identifiers, enum values, schema keys and declared actions.')
