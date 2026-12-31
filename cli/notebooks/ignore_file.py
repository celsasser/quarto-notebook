from notebooks.style_compiler import REPOSITORY_PATH

IGNORE_SOURCE_PATH = REPOSITORY_PATH / "starter" / ".gitignore"


class IgnoreFile:
    """The text of a .gitignore, compared with the one every site should cover."""

    def __init__(self, text):
        self.text = text or ""

    @property
    def entries(self):
        lines = (line.strip() for line in self.text.splitlines())
        return [line for line in lines if line and not line.startswith("#")]

    @property
    def missing(self):
        shared = IgnoreFile(IGNORE_SOURCE_PATH.read_text(encoding="utf-8")).entries
        present = set(self.entries)
        return [entry for entry in shared if entry not in present]

    def with_missing(self):
        if not self.missing:
            return self.text
        added = "\n".join(self.missing)
        return f"{self.text.rstrip()}\n\n{added}\n".lstrip()
