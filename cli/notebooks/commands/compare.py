from itertools import groupby

from notebooks.change_set import ChangeSet
from notebooks.commands.base import Command
from notebooks.commands.theme import SITE_STYLES, ThemeCommand
from notebooks.errors import NotebooksError
from notebooks.extension import Extension
from notebooks.markdown import class_names
from notebooks.style_compiler import StyleCompiler
from notebooks.stylesheet import Stylesheet, differences, selector_classes

REFERENCE_DEFAULT = "origin/main"


class CompareCommand(Command):
    name = "compare"
    help = "show what the extension changes in a site's look"

    def configure(self, parser):
        parser.add_argument("--all", action="store_true", help="include classes that no page uses")
        parser.add_argument(
            "--reference",
            default=REFERENCE_DEFAULT,
            help=f"commit to read styles.css from once the site is converted (default: {REFERENCE_DEFAULT})",
        )

    def run(self, site, options):
        compiler = StyleCompiler(Extension.for_site(site), site.file("images"))
        css = self._css_before(site, options.reference)
        before = compiler.compile_site_css(css)
        after = compiler.compile_extension(self._site_styles(site))
        used = set().union(*(class_names(text) for text in site.pages.values()))
        custom = compiler.compile_site_css("").class_names
        changes = [
            change
            for change in differences(before, after)
            if options.all or not (selector_classes(change[0]) - custom - used)
        ]
        self._print(changes)
        for statement in Stylesheet(css).statements:
            print(f"not compared: {' '.join(statement.split())[:60]}")
        return True

    @staticmethod
    def _css_before(site, reference):
        css = site.read("styles.css")
        if css is not None:
            return css
        try:
            return site.git("show", f"{reference}:styles.css")
        except NotebooksError as error:
            raise NotebooksError(f"{site.name}: no styles.css here or in {reference}") from error

    @staticmethod
    def _site_styles(site):
        text = site.read(SITE_STYLES)
        if text is not None:
            return text
        planned = ChangeSet(site)
        ThemeCommand().collect(site, planned)
        return planned.files[SITE_STYLES]

    @staticmethod
    def _print(changes):
        selectors = 0
        for selector, group in groupby(changes, key=lambda change: change[0]):
            selectors += 1
            print(selector)
            for _, name, old, new in group:
                print(f"  {name}: {old or '(unset)'} -> {new or '(unset)'}")
        print(f"{selectors} selectors differ")
