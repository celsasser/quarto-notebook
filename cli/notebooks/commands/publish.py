import re

from notebooks.commands.base import ChangeCommand
from notebooks.commands.freeze import FreezeCommand
from notebooks.errors import NotebooksError
from notebooks.style_compiler import REPOSITORY_PATH

WORKFLOW_PATH = ".github/workflows/publish.yml"
FOOTER = 'footer: "v{{< var version >}} ({{< env NOTEBOOK_BUILD dev >}})"'
SIDEBAR = re.compile(r"^(  )sidebar:[ \t]*\n(?=([ \t]+)\S)", re.MULTILINE)
VERSION_FIRST = "version: 0.1\n"


class PublishCommand(ChangeCommand):
    name = "publish"
    help = "add the publishing workflow and the version footer"

    def collect(self, site, changes):
        if site.extension_version is None:
            raise NotebooksError(f"{site.name}: convert it with theme first")
        changes.write(WORKFLOW_PATH, (REPOSITORY_PATH / "starter" / WORKFLOW_PATH).read_text(encoding="utf-8"))
        FreezeCommand().collect(site, changes)
        self._add_version(site, changes)
        self._add_footer(site, changes)
        changes.note("before pushing to main, set the Pages source of the repository to GitHub Actions")

    @staticmethod
    def _add_version(site, changes):
        variables = site.read("_variables.yml") or ""
        if not re.search(r"^version:", variables, re.MULTILINE):
            changes.write("_variables.yml", f"{VERSION_FIRST}\n{variables}" if variables else VERSION_FIRST)

    @staticmethod
    def _add_footer(site, changes):
        config = site.config
        if config.value("website", "sidebar", "footer") is not None:
            return
        text = changes.files.get("_quarto.yml", config.text)
        edited, count = SIDEBAR.subn(lambda match: f"{match.group(0)}{match.group(2)}{FOOTER}\n", text, count=1)
        if count == 0:
            raise NotebooksError(f"{site.name}: no website sidebar in _quarto.yml to put the footer in")
        changes.write("_quarto.yml", edited)


class UntrackCommand(ChangeCommand):
    name = "untrack"
    help = "take docs/ out of git once the workflow publishes the site"

    def collect(self, site, changes):
        if site.pages_build_type != "workflow":
            raise NotebooksError(
                f"{site.name}: GitHub Pages still serves the docs/ folder; switch it to GitHub Actions"
            )
        ignored = site.read(".gitignore") or ""
        if "/docs/" not in ignored.split():
            changes.write(".gitignore", f"{ignored.rstrip()}\n\n/docs/\n")
        if site.tracks_docs:
            changes.run("git", "rm", "-r", "-q", "--cached", "docs")
