import re

from notebooks.commands.base import ChangeCommand
from notebooks.commands.freeze import FreezeCommand
from notebooks.errors import NotebooksError
from notebooks.extension import EXTENSION_PATH, REPOSITORY_PATH
from notebooks.ignore_file import IgnoreFile

WORKFLOW_PATH = ".github/workflows/publish.yml"
FOOTER = 'footer: "v{{< var version >}} ({{< env NOTEBOOK_BUILD dev >}})"'
SIDEBAR = re.compile(r"^(  )sidebar:[ \t]*\n(?=([ \t]+)\S)", re.MULTILINE)
DATES_TARGET = re.compile(r"^dates:", re.MULTILINE)
VERSION = re.compile(r"^version:", re.MULTILINE)
VERSION_UNQUOTED = re.compile(r"^(version:[ \t]*)([^\s\"'#][^\s#]*)", re.MULTILINE)
VERSION_FIRST = 'version: "0.1"\n'


class PublishCommand(ChangeCommand):
    name = "publish"
    help = "add the publishing workflow and the version footer"

    def collect(self, site, changes):
        if site.extension_version is None:
            raise NotebooksError(f"{site.name}: convert it with theme first")
        if not DATES_TARGET.search(site.read(f"{EXTENSION_PATH}/tools/qbld.mak") or ""):
            raise NotebooksError(f"{site.name}: its extension is too old for the workflow; run update first")
        changes.write(WORKFLOW_PATH, (REPOSITORY_PATH / "starter" / WORKFLOW_PATH).read_text(encoding="utf-8"))
        FreezeCommand().collect(site, changes)
        self._add_version(site, changes)
        self._add_footer(site, changes)
        changes.note("before pushing to main, set the Pages source of the repository to GitHub Actions")

    @staticmethod
    def _add_version(site, changes):
        """Quote the version, because YAML reads 0.10 as the number 0.1."""
        variables = site.read("_variables.yml") or ""
        if VERSION.search(variables):
            changes.write("_variables.yml", VERSION_UNQUOTED.sub(r'\1"\2"', variables))
        else:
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
    help = "complete .gitignore and take docs/ out of git, once the workflow publishes the site"

    def collect(self, site, changes):
        if site.pages_build_type != "workflow":
            raise NotebooksError(
                f"{site.name}: GitHub Pages still serves the docs/ folder; switch it to GitHub Actions"
            )
        changes.write(".gitignore", IgnoreFile(site.read(".gitignore")).with_missing())
        if site.tracks_docs:
            changes.run("git", "rm", "-r", "-q", "--cached", "docs")
