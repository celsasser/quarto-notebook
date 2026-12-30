from functools import cached_property

from notebooks.errors import NotebooksError
from notebooks.process import run
from notebooks.yaml_document import YamlDocument

EXTENSION_PATH = "_extensions/celsasser/notebook"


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
        return YamlDocument(self.read("_quarto.yml"))

    @property
    def page_names(self):
        return sorted(path.name for path in self.path.glob("*.qmd"))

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
