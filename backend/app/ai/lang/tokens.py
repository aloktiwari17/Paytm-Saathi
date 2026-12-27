"""Unicode-aware matching with original Python character offsets."""
from dataclasses import dataclass
import unicodedata as ud


@dataclass(frozen=True, slots=True)
class Token:
    start: int
    end: int
    raw: str
    key: str


def _kind(char):
    if char.isspace():
        return 'space'
    if char.isdecimal():
        return 'digit'
    if char.isalpha() or ud.category(char).startswith('M') or char in '\u200c\u200d':
        return 'word'
    return 'symbol'


def _normalize(raw):
    return ud.normalize('NFC', ''.join(str(ud.decimal(c)) if c.isdecimal() else c for c in raw))


class Transcript:
    """Retain source offsets while matching normalized Unicode tokens."""

    def __init__(self, source: str):
        self.source = source
        self.tokens = []
        self.boundaries = {0: 0}
        pieces = []
        i = offset = 0
        while i < len(source):
            start = i
            kind = _kind(source[i])
            i += 1
            if kind != 'symbol':
                while i < len(source) and _kind(source[i]) == kind:
                    i += 1
            raw = source[start:i]
            part = _normalize(raw)
            pieces.append(part)
            if kind != 'space':
                self.tokens.append(Token(start, i, raw, part.casefold()))
            if len(raw) == len(part):
                for j in range(1, len(part)):
                    self.boundaries[offset + j] = start + j
            offset += len(part)
            self.boundaries[offset] = i
        self.text = ''.join(pieces)
        self.keys = tuple(t.key for t in self.tokens)
        self.words = frozenset(self.keys)

    def original(self, start, end):
        while start not in self.boundaries and start > 0:
            start -= 1
        while end not in self.boundaries and end < len(self.text):
            end += 1
        return self.source[self.boundaries[start]:self.boundaries[end]]

    def has_any(self, phrases):
        for phrase in phrases:
            keys = _normalize(phrase).casefold().split()
            if not keys or keys[0] not in self.words:
                continue
            if len(keys) == 1 or any(self.keys[i:i + len(keys)] == tuple(keys) for i in range(len(self.keys))):
                return True
        return False
