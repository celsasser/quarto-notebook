import copy
import json
import re
from io import StringIO

from ruamel.yaml import YAML
from ruamel.yaml.error import YAMLError

from notebooks.errors import NotebooksError

FRONT_MATTER = re.compile(r"\A---[ \t]*\n(.*?)^---[ \t]*$", re.DOTALL | re.MULTILINE)
KEY = re.compile(r"^ *(\"[^\"]*\"|'[^']*'|[^\s#:'\"\-\[{][^:#]*?) *:(?=\s|$)")
INDENT_STEP = 2


def same_value(left, right):
    """Equality that tells true from 1, which Python and YAML disagree about."""
    return json.dumps(left, sort_keys=True, default=str) == json.dumps(right, sort_keys=True, default=str)


def is_filler(line):
    return not line.strip() or line.lstrip().startswith("#")


def indent_of(line):
    return len(line) - len(line.lstrip(" "))


class YamlDocument:
    """YAML text edited line by line, so that comments, quotes and spacing stay as they were.

    Every edit is checked: the new text has to parse to the old data plus exactly that edit.
    """

    def __init__(self, text, name="YAML"):
        self.text = text or ""
        self.name = name

    def data(self):
        try:
            data = YAML(typ="safe", pure=True).load(self.text)
        except YAMLError as error:
            raise NotebooksError(f"{self.name}: invalid YAML: {str(error).splitlines()[0]}") from error
        if data is None:
            return {}
        if not isinstance(data, dict):
            raise NotebooksError(f"{self.name}: expected settings, found {type(data).__name__}")
        return data

    def value(self, *keys):
        node = self.data()
        for key in keys:
            if not isinstance(node, dict) or key not in node:
                return None
            node = node[key]
        return node

    def has(self, *keys):
        node = self.data()
        for key in keys:
            if not isinstance(node, dict) or key not in node:
                return False
            node = node[key]
        return True

    def put(self, keys, value):
        """Replace the value at a path, or add it as the last entry of its parent."""
        lines = self.text.splitlines()
        span = self._span(lines, keys)
        if span:
            first, last = span
            lines[first:last] = self._render(keys[-1], value, indent_of(lines[first]))
        elif len(keys) == 1:
            lines += self._render(keys[0], value, 0)
        else:
            position, indent = self._child_position(lines, keys[:-1])
            lines[position:position] = self._render(keys[-1], value, indent)
        return self._edited(lines, lambda parent: parent.__setitem__(keys[-1], value), keys)

    def remove(self, keys):
        lines = self.text.splitlines()
        first, last = self._require_span(lines, keys)
        del lines[first:last]
        return self._edited(lines, lambda parent: parent.pop(keys[-1]), keys)

    def rename(self, keys, name):
        lines = self.text.splitlines()
        first, _ = self._require_span(lines, keys)
        start, end = KEY.match(lines[first]).span(1)
        lines[first] = lines[first][:start] + name + lines[first][end:]
        return self._edited(lines, lambda parent: parent.__setitem__(name, parent.pop(keys[-1])), keys)

    def insert_before(self, key, name, value):
        """Add a top-level entry above another one and the comments that introduce it."""
        lines = self.text.splitlines()
        first, _ = self._require_span(lines, (key,))
        while first > 0 and lines[first - 1].lstrip().startswith("#"):
            first -= 1
        lines[first:first] = [*self._render(name, value, 0), ""]
        return self._edited(lines, lambda parent: parent.__setitem__(name, value), (name,))

    def _edited(self, lines, edit, keys):
        expected = copy.deepcopy(self.data())
        parent = expected
        for key in keys[:-1]:
            if not isinstance(parent.get(key), dict):
                parent[key] = {}
            parent = parent[key]
        edit(parent)
        edited = YamlDocument("\n".join(lines) + "\n" if lines else "", self.name)
        if not same_value(self._without_empty(edited.data()), self._without_empty(expected)):
            raise NotebooksError(f"{self.name}: cannot edit {'.'.join(keys)} safely; change it by hand")
        return edited

    @classmethod
    def _without_empty(cls, node):
        if not isinstance(node, dict):
            return node
        cleaned = {key: cls._without_empty(value) for key, value in node.items()}
        return {key: value for key, value in cleaned.items() if value not in (None, {})}

    @staticmethod
    def _render(name, value, indent):
        yaml = YAML()
        yaml.width = 10000
        yaml.indent(mapping=INDENT_STEP, sequence=4, offset=2)
        stream = StringIO()
        yaml.dump({name: value}, stream)
        return [" " * indent + line for line in stream.getvalue().splitlines()]

    @staticmethod
    def _children(lines, first, last):
        """Yield (key, first line, last line) for the entries directly inside a range of lines."""
        found, indent = [], None
        for index in range(first, last):
            if is_filler(lines[index]):
                continue
            if indent is None:
                indent = indent_of(lines[index])
            match = KEY.match(lines[index]) if indent_of(lines[index]) == indent else None
            if match:
                found.append((match.group(1).strip("\"'"), index))
        for position, (key, start) in enumerate(found):
            end = found[position + 1][1] if position + 1 < len(found) else last
            while end > start + 1 and is_filler(lines[end - 1]):
                end -= 1
            yield key, start, end

    def _span(self, lines, keys):
        first, last, span = 0, len(lines), None
        for key in keys:
            span = next(((start, end) for name, start, end in self._children(lines, first, last) if name == key), None)
            if span is None:
                return None
            first, last = span[0] + 1, span[1]
        return span

    def _require_span(self, lines, keys):
        span = self._span(lines, keys)
        if span is None:
            raise NotebooksError(f"{self.name}: no {'.'.join(keys)} written on lines of its own")
        return span

    def _child_position(self, lines, keys):
        first, last = self._require_span(lines, keys)
        children = list(self._children(lines, first + 1, last))
        indent = indent_of(lines[children[0][1]]) if children else indent_of(lines[first]) + INDENT_STEP
        return last, indent


class Page:
    """A .qmd file split into its front matter and its body."""

    def __init__(self, text, name="page"):
        match = FRONT_MATTER.match(text)
        self.front_matter = YamlDocument(match.group(1), name) if match else None
        self.body = text[match.end(1) :] if match else text

    @property
    def format(self):
        return self.front_matter.value("format") if self.front_matter else None

    @property
    def uses_plain_html(self):
        return self.format == "html" or (isinstance(self.format, dict) and "html" in self.format)

    def with_front_matter(self, document):
        return f"---\n{document.text}{self.body}"
