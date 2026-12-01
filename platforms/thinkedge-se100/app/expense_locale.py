"""Japanese display text for the published expense example."""

import json
from pathlib import Path


JAPANESE = json.loads(Path(__file__).with_name('expense_ja.json').read_text(encoding='utf-8'))


def translated_lines(lines):
    """Return a line-aligned translation only if every source line is covered."""
    if not all(line in JAPANESE for line in lines):
        return None
    return [JAPANESE[line] for line in lines]
