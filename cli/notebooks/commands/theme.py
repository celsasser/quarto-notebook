from notebooks.commands.base import ChangeCommand
from notebooks.errors import NotebooksError
from notebooks.extension import EXTENSION_PATH, EXTENSION_SOURCE, FORMAT, Extension
from notebooks.markdown import class_names
from notebooks.style_compiler import StyleCompiler
from notebooks.stylesheet import Stylesheet
from notebooks.yaml_document import Page, same_value

SITE_STYLES = "styles/site.scss"
SITE_STYLESHEET = "styles.css"
SITE_TOOLTIPS = "tooltips.html"
THEME_STOCK = "cosmo"
BUILD_FILE = f"include {EXTENSION_PATH}/tools/qbld.mak\n"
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


def as_list(value):
    return value if isinstance(value, list) else [value]


class SiteStyles:
    """Builds the site.scss that carries over what the extension does not provide."""

    def __init__(self, stylesheet, class_names_used, class_names_provided):
        self.stylesheet = stylesheet
        self.class_names_missing = (class_names_used & stylesheet.class_names) - class_names_provided

    def render(self):
        rules = self.stylesheet.rules
        title_selector = SIDEBAR_TITLE if SIDEBAR_TITLE in rules else ".sidebar-title"
        title = dict(rules.get(title_selector, {}))
        settings = {f"$sidebar-title-{name}": title.pop(name, unset) for name, unset in SIDEBAR_TITLE_UNSET.items()}
        title.pop("text-align", None)
        carried = {title_selector: title} if title else {}
        carried |= self.stylesheet.rules_for_classes(self.class_names_missing)
        defaults = "".join(f"{name}: {value};\n" for name, value in settings.items())
        statements = "".join(f"{statement}\n\n" for statement in self.stylesheet.statements)
        return (
            f"/*-- scss:defaults --*/\n{defaults}\n/*-- scss:rules --*/\n{statements}{self.stylesheet.render(carried)}"
        )


class FormatConverter:
    """Turns the html options in one YAML document into notebook-html options."""

    def __init__(self, document, inherited, changes):
        self.document = document
        self.inherited = inherited
        self.changes = changes

    def convert(self):
        """Drop every option that would be inherited anyway. The key itself is renamed by the caller."""
        options = self.document.value("format", "html")
        if not isinstance(options, dict):
            return self.document
        for name, value in options.items():
            handler = getattr(self, f"_convert_{name.replace('-', '_')}", self._convert_other)
            handler(("format", "html", name), value)
        return self.document

    def _note(self, text):
        self.changes.note(f"{self.document.name}: {text}")

    def _remove(self, path):
        self.document = self.document.remove(path)

    def _convert_other(self, path, value):
        name = path[-1]
        if name in self.inherited and same_value(self.inherited[name], value):
            self._remove(path)

    def _convert_css(self, path, value):
        kept = [entry for entry in as_list(value) if entry != SITE_STYLESHEET]
        if not kept:
            self._remove(path)
        elif len(kept) < len(as_list(value)):
            self.document = self.document.put(path, kept)
        if kept:
            self._note(f"keeps css: {', '.join(kept)}, so check it against the extension's styles")

    def _convert_theme(self, path, value):
        if as_list(value) != [THEME_STOCK]:
            raise NotebooksError(f"{self.document.name}: only the {THEME_STOCK} theme can be converted, not {value}")
        self._remove(path)

    def _convert_include_after_body(self, path, value):
        if value == SITE_TOOLTIPS:
            self._remove(path)
        else:
            self._note("keeps its own include-after-body, so check that the tooltips still work")

    def _convert_link_external_icon(self, path, value):
        self._remove(path)

    def _convert_mermaid(self, path, value):
        if not isinstance(value, dict) or set(value) <= {"theme"}:
            self._remove(path)
        elif "theme" in value:
            self.document = self.document.remove((*path, "theme"))


class ThemeCommand(ChangeCommand):
    name = "theme"
    help = "convert a site to the shared extension"

    def __init__(self, extension=None, compiler=None):
        self._extension = extension
        self._compiler = compiler

    def collect(self, site, changes):
        extension = self._extension or Extension.for_site(site)
        if site.extension_version is None:
            changes.run("quarto", "add", EXTENSION_SOURCE, "--no-prompt")
        config = self._convert_config(site, extension, changes)
        changes.write("_quarto.yml", config.text)
        self._convert_pages(site, extension.options | (config.value("format", FORMAT) or {}), changes)
        self._convert_styles(site, extension, changes)
        changes.write("qbld.mak", BUILD_FILE)

    @staticmethod
    def _convert_config(site, extension, changes):
        config = site.config
        value = config.value("format")
        if isinstance(value, dict) and FORMAT in value:
            return config
        if value == "html":
            changes.note("the site set no options; check the page widths")
            return config.put(("format",), {FORMAT: {"theme": [SITE_STYLES]}})
        if not isinstance(value, dict) or "html" not in value:
            raise NotebooksError(f"{site.name}: _quarto.yml has no html format to convert")
        options = value["html"] if isinstance(value["html"], dict) else {}
        if "page-layout" not in options:
            changes.note("the site did not set page-layout; it becomes full, so check the page widths")
        config = FormatConverter(config, extension.options, changes).convert()
        if isinstance(config.value("format", "html"), dict) or config.value("format", "html") is None:
            config = config.put(("format", "html", "theme"), [SITE_STYLES])
        else:
            config = config.put(("format", "html"), {"theme": [SITE_STYLES]})
        return config.rename(("format", "html"), FORMAT)

    @staticmethod
    def _convert_pages(site, inherited, changes):
        for name, text in site.pages.items():
            page = Page(text, name)
            if not page.uses_plain_html:
                continue
            document = FormatConverter(page.front_matter, inherited, changes).convert()
            value = document.value("format")
            options = value.get("html") if isinstance(value, dict) else None
            if isinstance(options, dict) and options:
                document = document.rename(("format", "html"), FORMAT)
            elif isinstance(value, dict) and set(value) - {"html"}:
                document = document.put(("format", "html"), "default").rename(("format", "html"), FORMAT)
            else:
                document = document.remove(("format",))
            changes.write(name, page.with_front_matter(document))
            changes.note(f"{name} changes, so its code runs again on the next render")

    def _convert_styles(self, site, extension, changes):
        css = site.read(SITE_STYLESHEET)
        if css is None:
            return
        used = set().union(*(class_names(text) for text in site.pages.values()))
        compiler = self._compiler or StyleCompiler(extension)
        styles = SiteStyles(Stylesheet(css), used, compiler.compile_extension().class_names)
        changes.write(SITE_STYLES, styles.render())
        changes.delete(SITE_STYLESHEET)
        if styles.class_names_missing:
            names = ", ".join(sorted(styles.class_names_missing))
            changes.note(f"carried into {SITE_STYLES}, consider for the extension: {names}")
        for statement in styles.stylesheet.statements:
            changes.note(f"copied as is into {SITE_STYLES}: {' '.join(statement.split())[:60]}")
