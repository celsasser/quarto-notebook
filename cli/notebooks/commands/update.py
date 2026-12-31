from notebooks.commands.base import ChangeCommand
from notebooks.errors import NotebooksError
from notebooks.extension import EXTENSION_SOURCE, Extension


class UpdateCommand(ChangeCommand):
    name = "update"
    help = "update the extension to the published version"

    def collect(self, site, changes):
        installed, published = site.extension_version, Extension.published().version
        if installed is None:
            raise NotebooksError(f"{site.name}: convert it with theme first")
        if installed == published:
            changes.note(f"up to date at {installed}")
            return
        changes.note(f"{installed} -> {published}")
        changes.run("quarto", "add", EXTENSION_SOURCE, "--no-prompt")
