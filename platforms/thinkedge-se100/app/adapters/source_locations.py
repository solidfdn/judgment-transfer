"""Bind a model-selected passage to its literal text and saved source version."""
import io
import re

from pypdf import PdfReader

from core.models import JTError


LOCATION_SCHEMA = {
    'type': 'object',
    'properties': {
        'source_id': {'type': 'string', 'minLength': 1, 'maxLength': 64},
        'locator': {'type': 'string', 'minLength': 1, 'maxLength': 48},
    },
    'required': ['source_id', 'locator'],
    'additionalProperties': False,
}
LOCATION_INSTRUCTION = (
    'Select the exact source_id and locator of the supporting passages from the supplied materials. '
    'Copy passage labels as printed, including a #number if present. Each label is local to its own source. '
    'Return only source_id and locator in each reference. Keep conditions, exceptions and negation attached '
    'to their outcomes; cite all passages needed. Leave a point unresolved if the evidence does not establish it.'
)
PART = re.compile(r'((?:line:[1-9]\d{0,7}|page:[1-9]\d{0,5}|human:1|image:1))#([1-9]\d{0,6})')
PASSAGE_CHARS = 420
BREAK = re.compile(r'[。！？!?]|\.(?=\s|$)|\n')


def split_passage(text):
    """Prefer complete sentences. Every segment is a slice of the original Unicode text."""
    begin = 0
    while len(text) - begin > PASSAGE_CHARS:
        limit = begin + PASSAGE_CHARS
        end = max((m.end() for m in BREAK.finditer(text, begin, limit)), default=0)
        # Avoid splitting through a word, and prefer complete sentences to trailing qualifiers.
        if end <= begin:
            whitespace = max(text.rfind(' ', begin, limit), text.rfind('\t', begin, limit))
            end = whitespace + 1 if whitespace >= begin else limit
        yield text[begin:end]
        begin = end
    if begin < len(text):
        yield text[begin:]


class SourceLocations:
    def __init__(self, sources, blobs):
        self.sources = {source['source_id']: source for source in sources}
        self.blobs = blobs
        self.contents = {}
        self.fragments = {}
        self.media = {}

    def media_content(self, source):
        sid = source['source_id']
        if sid not in self.media:
            from adapters.local_media import read_media
            self.media[sid] = read_media(source, self.blobs)
        return self.media[sid]

    def parents(self, source):
        sid = source['source_id']
        if sid not in self.contents:
            data = self.blobs.get(source['blob_id'])
            if source['mime'] == 'application/pdf':
                blocks = [p.extract_text() or '' for p in PdfReader(io.BytesIO(data)).pages]
            else:
                text = data.decode('utf-8-sig')
                blocks = [text] if source.get('human') else text.splitlines()
            self.contents[sid] = blocks
        return self.contents[sid]

    def pieces(self, source, locator, text):
        key = (source['source_id'], locator)
        if key not in self.fragments:
            self.fragments[key] = list(split_passage(text))
        return self.fragments[key]

    def passages(self, source):
        mime = source['mime']
        if mime in ('application/pdf', 'text/plain'):
            prefix = 'human' if source.get('human') else 'page' if mime == 'application/pdf' else 'line'
            blocks = ((f'{prefix}:{i}', text) for i, text in enumerate(self.parents(source), 1))
        else:
            media = self.media_content(source)
            blocks = {**dict.fromkeys(media['visual'], ''), **media['passages']}.items()
        for label, text in blocks:
            if len(text) <= PASSAGE_CHARS or mime == 'video/mp4':
                yield {'locator': label, 'text': text}
            else:
                for j, piece in enumerate(self.pieces(source, label, text), 1):
                    yield {'locator': f'{label}#{j}', 'text': piece}

    def whole_statement(self, reference):
        part = PART.fullmatch(reference['locator'])
        if not part:
            return True
        source = self.sources[reference['source_id']]
        label, number = part[1], int(part[2])
        text = self.excerpt(source, label)
        pieces = self.pieces(source, label, text)
        def terminated(piece):
            return piece.rstrip().endswith(('.', '!', '?', '。', '！', '？'))
        return (number == 1 or terminated(pieces[number-2])) and (
            number == len(pieces) or terminated(pieces[number-1]))

    def resolve(self, selection):
        source = self.sources.get(selection['source_id'])
        if source is not None:
            quote = self.excerpt(source, selection['locator'])
            if quote is not None and len(quote.encode('utf-8')) <= 16384:
                return {**selection, 'version_hash': source['version_hash'], 'quote': quote}
        raise JTError('INVALID_EVIDENCE', 'The selected evidence location is unavailable.')

    def excerpt(self, source, locator):
        mime = source['mime']
        if source.get('local_media'):
            part = PART.fullmatch(locator)
            label = part[1] if part else locator
            media = self.media_content(source)
            text = media['passages'].get(label, '' if label in media['visual'] else None)
            if part and text and len(text) > PASSAGE_CHARS:
                pieces = self.pieces(source, label, text)
                index = int(part[2]) - 1
                return pieces[index] if index < len(pieces) else None
            return text if not part else None
        if mime in ('text/plain', 'application/pdf'):
            part = PART.fullmatch(locator)
            label = part[1] if part else locator
            blocks = self.parents(source)
            if source.get('human'):
                if label != 'human:1': return None
                quote = blocks[0]
            elif mime == 'text/plain':
                match = re.fullmatch(r'line:([1-9][0-9]{0,7})(?:-([1-9][0-9]{0,7}))?', label)
                if not match: return None
                first, last = int(match[1]), int(match[2] or match[1])
                if not 1 <= first <= last <= len(blocks): return None
                quote = '\n'.join(blocks[first-1:last])
            else:
                match = re.fullmatch(r'page:([1-9][0-9]{0,5})', label)
                if not match or not 1 <= int(match[1]) <= len(blocks): return None
                quote = blocks[int(match[1])-1]
            if part:
                if len(quote) <= PASSAGE_CHARS: return None
                pieces = self.pieces(source, label, quote)
                index = int(part[2]) - 1
                if index >= len(pieces): return None
                quote = pieces[index]
            return quote if quote.strip() else None
        if mime.startswith('image/'):
            return '' if locator == 'image:1' else None
        if mime == 'video/mp4':
            match = re.fullmatch(r'seconds:([0-9]{1,3}(?:\.[0-9]{1,8})?)-([0-9]{1,3}(?:\.[0-9]{1,8})?)', locator)
            if match and 0 <= float(match[1]) < float(match[2]) <= source['duration']:
                return ''
        return None
