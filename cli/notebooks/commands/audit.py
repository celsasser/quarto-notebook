from collections import Counter

from notebooks import markdown
from notebooks.commands.base import Command
from notebooks.process import run
from notebooks.style_compiler import REPOSITORY_PATH, StyleCompiler
from notebooks.stylesheet import Stylesheet
from notebooks.yaml_document import Page

IGNORE_SOURCE_PATH = REPOSITORY_PATH / "starter" / ".gitignore"
RETIRED_SITE = "sps-605-notes"


def ignore_entries(text):
    lines = (line.strip() for line in (text or "").splitlines())
    return {line for line in lines if line and not line.startswith("#")}


class AuditCommand(Command):
    name = "audit"
    help = "report what stands between a site and the shared setup"

    def __init__(self):
        self.provided = None

    def run(self, site, options):
        config = site.config
        texts = [*site.pages.values(), site.read("_variables.yml") or ""]
        engines = Counter(engine for text in site.pages.values() for engine in markdown.engines(text))
        report = {
            "extension": site.extension_version or "not installed",
            "git": self._git_state(site),
            "git size": self._git_size(site),
            "docs in git": "yes" if site.tracks_docs else "no",
            "engines": ", ".join(f"{name} ({count} pages)" for name, count in engines.most_common()) or "none",
            "freeze": config.value("execute", "freeze") if config.value("execute") else None,
            "page-layout": config.value("format", "html", "page-layout")
            if config.value("format", "html")
            else "shared",
            "version": self._version(site),
            "target= attributes": sum(len(markdown.LinkAttributes(text).matches) for text in texts),
            "retired sps-605 links": sum(text.count(RETIRED_SITE) for text in [*texts, config.text]),
            "pages skipping the format": ", ".join(self._pages_with_html(site)) or "none",
            "missing from .gitignore": ", ".join(self._ignore_missing(site)) or "none",
            "undefined classes": self._classes_undefined(site),
        }
        for name, value in report.items():
            print(f"  {name + ':':<27}{'not set' if value is None else value}")
        return True

    @staticmethod
    def _git_state(site):
        problems = [text for text, ok in (("uncommitted", site.is_clean), ("unpushed", site.is_pushed)) if not ok]
        return ", ".join(problems) or "clean"

    @staticmethod
    def _git_size(site):
        return run(["du", "-sh", ".git"], site.path).split()[0]

    @staticmethod
    def _version(site):
        text = site.read("_variables.yml")
        for line in (text or "").splitlines():
            if line.startswith("version:"):
                return line.partition(":")[2].strip()
        return None

    @staticmethod
    def _pages_with_html(site):
        for name, text in site.pages.items():
            front_matter = Page(text).front_matter
            value = front_matter.value("format") if front_matter else None
            if value == "html" or (isinstance(value, dict) and "html" in value):
                yield name

    @staticmethod
    def _ignore_missing(site):
        return sorted(ignore_entries(IGNORE_SOURCE_PATH.read_text()) - ignore_entries(site.read(".gitignore")))

    def _classes_undefined(self, site):
        """Classes the pages use, the site styles itself, and the extension does not define."""
        css = site.read("styles.css")
        if css is None:
            return "none"
        if self.provided is None:
            self.provided = StyleCompiler().compile_extension("/*-- scss:rules --*/\n").class_names
        candidates = Stylesheet(css).class_names - self.provided
        counts = Counter(name for text in site.pages.values() for name in markdown.class_names(text) & candidates)
        return ", ".join(f"{name} ({count} pages)" for name, count in counts.most_common()) or "none"
