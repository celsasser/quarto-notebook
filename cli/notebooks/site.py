from functools import cached_property

from notebooks.errors import NotebooksError
from notebooks.extension import EXTENSION_PATH
from notebooks.process import run
from notebooks.yaml_document import YamlDocument


FOLDERS_GENERATED = ("docs", "_extensions", "_freeze")


class Site:
    """One notebook site: a Quarto project in its own git repository."""

    def __init__(self, name, path, remote):
        self.name = name
        self.path = path
        self.remote = remote

    def require_exists(self):
        if not (self.path / "_quarto.yml").is_file():
            raise NotebooksError(f"{self.name}: no Quarto project at {self.path}")

    def file(self, relative_path):
        return self.path / relative_path

    def read(self, relative_path):
        path = self.file(relative_path)
        return path.read_text(encoding="utf-8") if path.is_file() else None

    @property
    def config(self):
        return YamlDocument(self.read("_quarto.yml"), "_quarto.yml")

    @property
    def page_names(self):
        """Every .qmd file that git does not ignore, in subfolders too, apart from generated folders."""
        listed = self.git("ls-files", "-z", "--cached", "--others", "--exclude-standard", "--", "*.qmd").split("\0")
        return sorted(
            name
            for name in set(listed) - {""}
            if name.split("/")[0] not in FOLDERS_GENERATED and self.file(name).is_file()
        )

    @cached_property
    def pages(self):
        return {name: self.read(name) for name in self.page_names}

    @property
    def extension_version(self):
        text = self.read(f"{EXTENSION_PATH}/_extension.yml")
        return YamlDocument(text).value("version") if text else None

    def git(self, *arguments):
        return run(["git", *arguments], self.path)

    @property
    def is_clean(self):
        return not self.git("status", "--porcelain").strip()

    @property
    def is_pushed(self):
        return not self.git("log", "--branches", "--not", "--remotes", "--oneline").strip()

    @property
    def tracks_docs(self):
        return bool(self.git("ls-files", "docs").strip())

    @property
    def pages_build_type(self):
        return run(["gh", "api", f"repos/{self.remote}/pages", "--jq", ".build_type"]).strip()
