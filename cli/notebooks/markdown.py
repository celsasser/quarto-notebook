import re

FENCE = re.compile(r"^ {0,3}(`{3,}|~{3,}).*?(?:^ {0,3}\1[`~]*[ \t]*$|\Z)", re.DOTALL | re.MULTILINE)
CODE_INLINE = re.compile(r"(?<!`)(`+)(?!`).+?(?<!`)\1(?!`)")
ENGINE_CELL = re.compile(r"^ {0,3}`{3,}\{(\w+)", re.MULTILINE)
ATTRIBUTES = re.compile(r"\{([^{}\n]*)\}")
ATTRIBUTE_CLASS = re.compile(r"(?:^|\s)\.([A-Za-z][\w-]*)")
HTML_CLASS = re.compile(r"\bclass=[\"']([^\"']+)[\"']")
DIV_BARE = re.compile(r"^ *:{3,} *([A-Za-z][\w-]*) *:*$", re.MULTILINE)
LINK_ATTRIBUTES = re.compile(r"(?<=\))\{([^{}\n]*\b(?:target|rel)\s*=[^{}\n]*)\}")
LINK_ONLY = re.compile(r"(?:[\s,]*\b(?:target|rel)\s*=\s*(?:\"[^\"]*\"|'[^']*'|[^\s,\"']+))+[\s,]*")


def prose(text):
    """The text with code blocks and inline code blanked out."""
    return CODE_INLINE.sub("", FENCE.sub("", text))


def engines(text):
    return {name.lower() for name in ENGINE_CELL.findall(text)}


def class_names(text):
    text = prose(text)
    names = {name for block in ATTRIBUTES.findall(text) for name in ATTRIBUTE_CLASS.findall(block)}
    names |= {name for value in HTML_CLASS.findall(text) for name in value.split()}
    return names | set(DIV_BARE.findall(text))


class LinkAttributes:
    """Finds hand-written target and rel attributes on Markdown links, outside code."""

    def __init__(self, text):
        self.text = text
        self._protected = [match.span() for pattern in (FENCE, CODE_INLINE) for match in pattern.finditer(text)]

    def _is_protected(self, match):
        return any(start <= match.start() < end for start, end in self._protected)

    @property
    def matches(self):
        return [match for match in LINK_ATTRIBUTES.finditer(self.text) if not self._is_protected(match)]

    @staticmethod
    def _is_removable(match):
        return LINK_ONLY.fullmatch(match.group(1)) is not None

    @property
    def mixed(self):
        """(line number, attribute block) for blocks that hold something else as well."""
        return [
            (self.text.count("\n", 0, match.start()) + 1, match.group(0))
            for match in self.matches
            if not self._is_removable(match)
        ]

    def stripped(self):
        pieces, position = [], 0
        for match in self.matches:
            if self._is_removable(match):
                pieces.append(self.text[position : match.start()])
                position = match.end()
        return "".join(pieces) + self.text[position:]
