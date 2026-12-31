import tomllib
from pathlib import Path

from notebooks.errors import NotebooksError
from notebooks.site import Site

REGISTRY_PATH_DEFAULT = Path("~/Develop/machine/etc/notebooks.toml")


class Registry:
    """The sites the CLI manages, read from a TOML file."""

    def __init__(self, sites):
        self.sites = sites

    @classmethod
    def load(cls, path):
        path = Path(path).expanduser()
        if not path.is_file():
            raise NotebooksError(f"registry not found: {path}")
        try:
            entries = tomllib.loads(path.read_text(encoding="utf-8")).get("sites", {})
        except tomllib.TOMLDecodeError as error:
            raise NotebooksError(f"{path}: {error}") from error
        return cls({name: cls._site_create(name, entry) for name, entry in entries.items()})

    @staticmethod
    def _site_create(name, entry):
        missing = [key for key in ("path", "remote") if key not in entry]
        if missing:
            raise NotebooksError(f"registry entry {name} is missing: {', '.join(missing)}")
        return Site(name, Path(entry["path"]).expanduser(), entry["remote"])

    def select(self, names):
        if not names:
            return list(self.sites.values())
        unknown = [name for name in names if name not in self.sites]
        if unknown:
            raise NotebooksError(f"unknown site: {', '.join(unknown)}. Known: {', '.join(self.sites)}")
        return [self.sites[name] for name in names]
