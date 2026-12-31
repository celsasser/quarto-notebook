import re

FENCE_PREFIX = r"^(?:[ \t>]|[-*+][ \t]|\d+[.)][ \t])*"
FENCE = re.compile(
    rf"{FENCE_PREFIX}(?P<mark>`{{3,}}(?=[^`\n]*$)|~{{3,}})(?P<info>[^\n]*)(?:\n|\Z).*?(?:^[ \t>]*(?P=mark)[`~]*[ \t]*$|\Z)",
    re.DOTALL | re.MULTILINE,
)
CODE_INLINE = re.compile(r"(?<!`)(`+)(?!`).+?(?<!`)\1(?!`)")
ENGINE_CELL = re.compile(rf"{FENCE_PREFIX}`{{3,}}\{{(\w+)", re.MULTILINE)
ATTRIBUTES = re.compile(r"\{([^{}\n]*)\}")
ATTRIBUTE_CLASS = re.compile(r"(?:^|\s)\.([A-Za-z][\w-]*)")
HTML_CLASS = re.compile(r"\bclass=[\"']([^\"']+)[\"']")
DIV_BARE = re.compile(r"^ *:{3,} *([A-Za-z][\w-]*) *:*$", re.MULTILINE)
EXTERNAL = re.compile(r"https?:")
LINK_ATTRIBUTES = re.compile(r"(?<=\))\{([^{}\n]*\b(?:target|rel)\s*=[^{}\n]*)\}")
LINK_ONLY = re.compile(r"(?:[\s,]*\b(?:target|rel)\s*=\s*(?:\"[^\"]*\"|'[^']*'|[^\s,\"']+))+[\s,]*")


def link_destination(text, end):
    """The destination of the Markdown link whose closing parenthesis ends at `end`, or None."""
    depth = 0
    for index in range(end - 1, -1, -1):
        if text[index] == ")":
            depth += 1
        elif text[index] == "(":
            depth -= 1
            if depth == 0:
                return text[index + 1 : end - 1].strip(" <>") if text[index - 1 : index] == "]" else None
    return None


def prose(text):
    """The text without inline code or the contents of code blocks. The line that opens a block stays."""
    return CODE_INLINE.sub("", FENCE.sub(lambda match: match.group("info"), text))


def engines(text):
    return {name.lower() for name in ENGINE_CELL.findall(text)}


def class_names(text):
    text = prose(text)
    names = {name for block in ATTRIBUTES.findall(text) for name in ATTRIBUTE_CLASS.findall(block)}
    names |= {name for value in HTML_CLASS.findall(text) for name in value.split()}
    return names | set(DIV_BARE.findall(text))


class LinkAttributes:
    """Finds hand-written target and rel attributes on links to web pages, outside code.

    Links to a site's own files are left out, because the extension does not open those in a new tab.
    """

    def __init__(self, text):
        self.text = text
        self._protected = [match.span() for pattern in (FENCE, CODE_INLINE) for match in pattern.finditer(text)]

    def _is_protected(self, match):
        return any(start <= match.start() < end for start, end in self._protected)

    def _is_external(self, match):
        return EXTERNAL.match(link_destination(self.text, match.start()) or "") is not None

    @property
    def matches(self):
        candidates = LINK_ATTRIBUTES.finditer(self.text)
        return [match for match in candidates if not self._is_protected(match) and self._is_external(match)]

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
