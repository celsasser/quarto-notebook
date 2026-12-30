from notebooks.commands.base import ChangeCommand
from notebooks.markdown import LinkAttributes


class LinksCommand(ChangeCommand):
    name = "links"
    help = "strip hand-written target and rel attributes from Markdown links"

    def collect(self, site, changes):
        if site.extension_version is None:
            changes.note("install the extension before applying this; its filter replaces these attributes")
        for relative_path in [*site.page_names, "_variables.yml"]:
            text = site.read(relative_path)
            if text is None:
                continue
            attributes = LinkAttributes(text)
            changes.write(relative_path, attributes.stripped())
            for line, block in attributes.mixed:
                changes.note(f"edit by hand: {relative_path}:{line} {block}")
