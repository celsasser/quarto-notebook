from notebooks.commands.base import ChangeCommand
from notebooks.commands.theme import EXTENSION_SOURCE
from notebooks.errors import NotebooksError
from notebooks.process import run
from notebooks.yaml_document import YamlDocument

VERSION_PATH = "_extensions/notebook/_extension.yml"


class UpdateCommand(ChangeCommand):
    name = "update"
    help = "update the extension to the published version"

    def __init__(self):
        self._published = None

    @property
    def version_published(self):
        if self._published is None:
            text = run(
                [
                    "gh",
                    "api",
                    f"repos/{EXTENSION_SOURCE}/contents/{VERSION_PATH}",
                    "-H",
                    "Accept: application/vnd.github.raw",
                ]
            )
            self._published = YamlDocument(text).value("version")
        return self._published

    def collect(self, site, changes):
        installed = site.extension_version
        if installed is None:
            raise NotebooksError(f"{site.name}: convert it with theme first")
        if installed == self.version_published:
            changes.note(f"up to date at {installed}")
            return
        changes.note(f"{installed} -> {self.version_published}")
        changes.run("quarto", "add", EXTENSION_SOURCE, "--no-prompt")
