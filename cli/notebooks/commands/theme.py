from notebooks.commands.base import ChangeCommand
from notebooks.markdown import class_names
from notebooks.site import EXTENSION_PATH
from notebooks.style_compiler import EXTENSION_SOURCE_PATH, StyleCompiler
from notebooks.stylesheet import Stylesheet
from notebooks.yaml_document import Page, YamlDocument

EXTENSION_SOURCE = "celsasser/quarto-notebook"
FORMAT = "notebook-html"
SITE_STYLES = "styles/site.scss"
BUILD_FILE = f"include {EXTENSION_PATH}/tools/qbld.mak\n"
OPTIONS_RETIRED = ("css", "include-after-body", "link-external-icon", "mermaid", "theme")
SIDEBAR_TITLE = "div.sidebar-title"
SIDEBAR_TITLE_UNSET = {
    "color": "inherit",
    "font-family": "inherit",
    "font-size": "inherit",
    "font-weight": "inherit",
    "letter-spacing": "normal",
    "text-shadow": "none",
    "transform": "none",
}


class SiteStyles:
    """Builds the site.scss that carries over what the extension does not provide."""

    def __init__(self, stylesheet, class_names_used, class_names_provided):
        self.stylesheet = stylesheet
        self.class_names_missing = (class_names_used & stylesheet.class_names) - class_names_provided

    def render(self):
        title = dict(self.stylesheet.rules.get(SIDEBAR_TITLE) or self.stylesheet.rules.get(".sidebar-title") or {})
        settings = {f"$sidebar-title-{name}": title.pop(name, unset) for name, unset in SIDEBAR_TITLE_UNSET.items()}
        title.pop("text-align", None)
        rules = {SIDEBAR_TITLE: title} if title else {}
        rules |= self.stylesheet.rules_for_classes(self.class_names_missing)
        defaults = "".join(f"{name}: {value};\n" for name, value in settings.items())
        return f"/*-- scss:defaults --*/\n{defaults}\n/*-- scss:rules --*/\n{Stylesheet.render(rules)}"


class ThemeCommand(ChangeCommand):
    name = "theme"
    help = "convert a site to the shared extension"

    def __init__(self, compiler=None):
        self.compiler = compiler or StyleCompiler()

    @property
    def options_shared(self):
        extension = YamlDocument((EXTENSION_SOURCE_PATH / "_extension.yml").read_text(encoding="utf-8"))
        return extension.value("contributes", "formats", "html")

    def collect(self, site, changes):
        if site.extension_version is None:
            changes.run("quarto", "add", EXTENSION_SOURCE, "--no-prompt")
        self._convert_config(site, changes)
        self._convert_pages(site, changes)
        self._convert_styles(site, changes)
        changes.write("qbld.mak", BUILD_FILE)

    def _convert_config(self, site, changes):
        config = site.config
        options = config.value("format", "html")
        if options is None:
            return
        if "page-layout" not in options:
            changes.note("the site did not set page-layout; it becomes full, so check the page widths")
        self._remove_shared(options)
        options["theme"] = [SITE_STYLES]
        changes.write("_quarto.yml", config.block_replace("format", {FORMAT: options}).text)

    def _remove_shared(self, options):
        shared = self.options_shared
        for name in list(options):
            if name in OPTIONS_RETIRED or (name in shared and shared[name] == options[name]):
                del options[name]

    def _convert_pages(self, site, changes):
        for name, text in site.pages.items():
            page = Page(text)
            value = page.front_matter.value("format") if page.front_matter else None
            if value is None:
                continue
            if value != "html" and not (isinstance(value, dict) and "html" in value):
                continue
            options = value["html"] if isinstance(value, dict) else None
            changes.write(name, page.with_front_matter(self._page_format(page.front_matter, value, options)))
            changes.note(f"{name} changes, so its code runs again on the next render")

    def _page_format(self, front_matter, value, options):
        if isinstance(options, dict):
            self._remove_shared(options)
        others = {name: value[name] for name in value if name != "html"} if isinstance(value, dict) else {}
        if isinstance(options, dict) and options:
            others = {FORMAT: options, **others}
        elif others:
            others = {FORMAT: "default", **others}
        return front_matter.block_replace("format", others or None)

    def _convert_styles(self, site, changes):
        css = site.read("styles.css")
        if css is None:
            return
        used = set().union(*(class_names(text) for text in site.pages.values()))
        provided = self.compiler.compile_extension("/*-- scss:rules --*/\n").class_names
        styles = SiteStyles(Stylesheet(css), used, provided)
        changes.write(SITE_STYLES, styles.render())
        changes.delete("styles.css")
        if styles.class_names_missing:
            names = ", ".join(sorted(styles.class_names_missing))
            changes.note(f"carried into {SITE_STYLES}, consider for the extension: {names}")
