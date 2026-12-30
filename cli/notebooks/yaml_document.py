import re
from io import StringIO

from ruamel.yaml import YAML

FRONT_MATTER = re.compile(r"\A---\n(.*?)^---[ \t]*$", re.DOTALL | re.MULTILINE)


def yaml_create():
    yaml = YAML()
    yaml.preserve_quotes = True
    yaml.width = 10000
    yaml.indent(mapping=2, sequence=4, offset=2)
    return yaml


class YamlDocument:
    """YAML text edited one top-level block at a time, so every other line stays as it was."""

    def __init__(self, text):
        self.text = text

    def data(self):
        return yaml_create().load(self.text) or {}

    def value(self, *keys):
        node = self.data()
        for key in keys:
            if not isinstance(node, dict) or key not in node:
                return None
            node = node[key]
        return node

    def _block_match(self, key):
        return re.search(rf"^{re.escape(key)}:.*\n?(?:(?:[ \t]+.*|[ \t]*)(?:\n|\Z))*", self.text, re.MULTILINE)

    def block_replace(self, key, value):
        """Replace a top-level block, or remove it when value is None."""
        match = self._block_match(key)
        if match is None:
            raise KeyError(key)
        block = match.group(0)
        spacing = block[len(block.rstrip()) :].lstrip("\n") if value is None else block[len(block.rstrip()) :]
        rendered = "" if value is None else self._render({key: value}).rstrip()
        return YamlDocument(self.text[: match.start()] + rendered + spacing + self.text[match.end() :])

    def block_insert_before(self, key, name, value):
        match = self._block_match(key)
        if match is None:
            raise KeyError(key)
        rendered = self._render({name: value})
        return YamlDocument(self.text[: match.start()] + rendered + "\n" + self.text[match.start() :])

    @staticmethod
    def _render(data):
        stream = StringIO()
        yaml_create().dump(data, stream)
        return stream.getvalue()


class Page:
    """A .qmd file split into its front matter and its body."""

    def __init__(self, text):
        match = FRONT_MATTER.match(text)
        self.front_matter = YamlDocument(match.group(1)) if match else None
        self.body = text[match.end(1) :] if match else text

    def with_front_matter(self, document):
        return f"---\n{document.text}{self.body}"
