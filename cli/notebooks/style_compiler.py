import shutil
import tempfile
from pathlib import Path

from notebooks.extension import FORMAT, Extension
from notebooks.process import run
from notebooks.stylesheet import Stylesheet

CONFIG = "project:\n  type: website\n  output-dir: docs\nwebsite:\n  title: Styles\n  sidebar:\n    title: Styles\n"
PAGE = "---\ntitle: Styles\n---\n"
SITE_STYLES_EMPTY = "/*-- scss:rules --*/\n"


class StyleCompiler:
    """Compiles styles by letting Quarto render an empty site, so the result is what a reader gets."""

    def __init__(self, extension=None, images_path=None):
        self.extension = extension or Extension.local()
        self.images_path = images_path

    def compile_site_css(self, css):
        """The styles of a site that lays its own CSS over cosmo."""
        return self._compile("html", "[cosmo, site.scss]", f"{SITE_STYLES_EMPTY}{css}\n")

    def compile_extension(self, site_scss=SITE_STYLES_EMPTY):
        """The styles of a site that uses the extension with the given site.scss."""
        return self._compile(FORMAT, "[site.scss]", site_scss)

    def _compile(self, format_name, theme, layer):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            (root / "_quarto.yml").write_text(f"{CONFIG}format:\n  {format_name}:\n    theme: {theme}\n")
            (root / "index.qmd").write_text(PAGE)
            (root / "site.scss").write_text(layer, encoding="utf-8")
            shutil.copytree(self.extension.path, root / "_extensions" / "notebook")
            if self.images_path and self.images_path.is_dir():
                (root / "images").symlink_to(self.images_path)
            run(["quarto", "render"], root)
            compiled = next((root / "docs/site_libs/bootstrap").glob("bootstrap-*.min.css"))
            return Stylesheet(compiled.read_text(encoding="utf-8"))
