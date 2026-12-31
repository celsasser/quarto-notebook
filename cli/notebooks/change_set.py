import difflib

from notebooks.errors import NotebooksError
from notebooks.process import run


class ChangeSet:
    """Edits to one site, collected first so they can be shown before they are made.

    Programs run before any file changes, so a failed download leaves the site's own files alone.
    """

    def __init__(self, site):
        self.site = site
        self.files = {}
        self.programs = []
        self.notes = []

    def write(self, relative_path, text):
        if text != self.site.read(relative_path):
            self.files[relative_path] = text

    def delete(self, relative_path):
        if self.site.file(relative_path).is_file():
            self.files[relative_path] = None

    def run(self, *arguments):
        self.programs.append(list(arguments))

    def note(self, text):
        self.notes.append(text)

    @property
    def is_empty(self):
        return not self.files and not self.programs

    def describe(self):
        parts = [f"run: {' '.join(program)}\n" for program in self.programs]
        parts += [self._describe_file(path, text) for path, text in sorted(self.files.items())]
        parts += [f"note: {note}\n" for note in self.notes]
        return "".join(parts)

    def _describe_file(self, relative_path, text):
        before = self.site.read(relative_path)
        if text is None:
            return f"delete: {relative_path} ({len(before.splitlines())} lines)\n"
        lines = difflib.unified_diff(
            (before or "").splitlines(keepends=True),
            text.splitlines(keepends=True),
            "/dev/null" if before is None else f"a/{relative_path}",
            f"b/{relative_path}",
            n=1,
        )
        return "".join(line if line.endswith("\n") else f"{line}\n" for line in lines)

    def apply(self):
        if not self.site.is_clean:
            raise NotebooksError(f"{self.site.name}: commit or stash its changes first")
        for program in self.programs:
            run(program, self.site.path)
        for relative_path, text in self.files.items():
            path = self.site.file(relative_path)
            if text is None:
                path.unlink()
                continue
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_text(text, encoding="utf-8")
