import shutil
import tempfile
from pathlib import Path

from notebooks.commands.base import Command
from notebooks.errors import NotebooksError
from notebooks.process import run

BACKUP_PATH_DEFAULT = Path("~/Develop/backup")
PATHS_DROPPED = ("docs",)
PATHS_LATEST = ("_freeze",)


class HistoryCommand(Command):
    name = "history"
    help = "rewrite a site's history without its old builds, in a separate clone"

    def configure(self, parser):
        parser.add_argument("--apply", action="store_true", help="make the backup and the rewritten clone")
        parser.add_argument("--strip", action="append", default=[], metavar="PATH", help="another path to drop")
        parser.add_argument(
            "--latest", action="append", default=[], metavar="PATH", help="a path to keep only the current version of"
        )
        parser.add_argument("--backup", type=Path, default=BACKUP_PATH_DEFAULT, help="folder for both clones")

    def run(self, site, options):
        self._check(site)
        missing = [path for path in options.latest if not site.file(path).exists()]
        if missing:
            raise NotebooksError(f"{site.name}: no such path: {', '.join(missing)}")
        dropped, latest = [*PATHS_DROPPED, *options.strip], [*PATHS_LATEST, *options.latest]
        folder = options.backup.expanduser()
        mirror, rewritten = folder / f"{site.name}.git", folder / f"{site.name}-rewritten"
        print(f"back up to {mirror}\nrewrite in {rewritten}")
        print(f"drop from history: {', '.join(dropped)}\nkeep only the current version: {', '.join(latest)}")
        if options.apply:
            self._rewrite(site, mirror, rewritten, dropped, latest)
        return True

    @staticmethod
    def _check(site):
        if not site.is_clean or not site.is_pushed:
            raise NotebooksError(f"{site.name}: commit and push everything first")
        if site.tracks_docs:
            raise NotebooksError(f"{site.name}: still tracks docs/; run untrack first")

    def _rewrite(self, site, mirror, rewritten, dropped, latest):
        run(["git", "filter-repo", "--version"])
        for path in (mirror, rewritten):
            if path.exists():
                raise NotebooksError(f"already exists, move it away first: {path}")
        origin = site.git("remote", "get-url", "origin").strip()
        mirror.parent.mkdir(parents=True, exist_ok=True)
        run(["git", "clone", "--mirror", origin, mirror])
        run(["git", "clone", "--single-branch", "--branch", "main", "--no-local", mirror, rewritten])
        self._strip(rewritten, dropped, latest)
        run(["git", "remote", "add", "origin", origin], rewritten)
        print(f"size: {self._size(mirror)} -> {self._size(rewritten / '.git')}")
        print(f"nothing is pushed yet. Check {rewritten}, then run there:")
        print("  git push --force origin main\n  git switch -c working\n  git push --force origin working")
        print("Then clone the repository again on every machine. Do not pull.")

    @staticmethod
    def _strip(rewritten, dropped, latest):
        current = [path for path in latest if (rewritten / path).exists()]
        arguments = [argument for path in [*dropped, *latest] for argument in ("--path", path)]
        with tempfile.TemporaryDirectory() as directory:
            kept = Path(directory)
            for path in current:
                HistoryCommand._copy(rewritten / path, kept / path)
            run(["git", "filter-repo", "--force", "--invert-paths", *arguments], rewritten)
            for path in current:
                HistoryCommand._copy(kept / path, rewritten / path)
        if current:
            run(["git", "add", "--", *current], rewritten)
            run(["git", "commit", "-q", "-m", "chore(build): re-add current large files"], rewritten)

    @staticmethod
    def _copy(source, target):
        target.parent.mkdir(parents=True, exist_ok=True)
        if source.is_dir():
            shutil.copytree(source, target)
        else:
            shutil.copy2(source, target)

    @staticmethod
    def _size(path):
        return run(["du", "-sh", path]).split()[0]
