import atexit
import shutil
import tempfile
from functools import cache
from pathlib import Path

from notebooks.process import run
from notebooks.yaml_document import YamlDocument

REPOSITORY_PATH = Path(__file__).resolve().parents[2]
EXTENSION_SOURCE = "celsasser/quarto-notebook"
EXTENSION_PATH = "_extensions/celsasser/notebook"
FORMAT = "notebook-html"


class Extension:
    """One copy of the notebook extension on disk."""

    def __init__(self, path):
        self.path = Path(path)

    @classmethod
    def local(cls):
        """The copy in this repository, including unpublished work."""
        return cls(REPOSITORY_PATH / "_extensions" / "notebook")

    @classmethod
    @cache
    def published(cls):
        """The copy `quarto add` installs, downloaded once per run."""
        root = Path(tempfile.mkdtemp())
        atexit.register(shutil.rmtree, root, ignore_errors=True)
        (root / "_quarto.yml").write_text("project:\n  type: website\n")
        run(["quarto", "add", EXTENSION_SOURCE, "--no-prompt"], root)
        return cls(root / EXTENSION_PATH)

    @classmethod
    def for_site(cls, site):
        """The copy the site has, or the one it would get."""
        installed = site.file(EXTENSION_PATH)
        return cls(installed) if installed.is_dir() else cls.published()

    @property
    def _description(self):
        path = self.path / "_extension.yml"
        return YamlDocument(path.read_text(encoding="utf-8"), str(path))

    @property
    def version(self):
        return self._description.value("version")

    @property
    def options(self):
        return self._description.value("contributes", "formats", "html")
