import shutil
from pathlib import Path

from notebooks.commands.base import Command
from notebooks.errors import NotebooksError
from notebooks.process import run

BACKUP_PATH_DEFAULT = Path("~/Develop/backup")
STRIP_PATHS = ("docs", "_freeze")


class HistoryCommand(Command):
    name = "history"
    help = "rewrite a site's history without its old builds, in a separate clone"

    def configure(self, parser):
        parser.add_argument("--apply", action="store_true", help="make the backup and the rewritten clone")
        parser.add_argument("--strip", action="append", default=[], metavar="PATH", help="another path to drop")
        parser.add_argument("--backup", type=Path, default=BACKUP_PATH_DEFAULT, help="folder for both clones")

    def run(self, site, options):
        self._check(site)
        paths = [*STRIP_PATHS, *options.strip]
        folder = options.backup.expanduser()
        mirror, rewritten = folder / f"{site.name}.git", folder / f"{site.name}-rewritten"
        print(f"back up to {mirror}\nrewrite in {rewritten}\ndrop from history: {', '.join(paths)}")
        if options.apply:
            self._rewrite(site, mirror, rewritten, paths)
        return True

    @staticmethod
    def _check(site):
        if not site.is_clean or not site.is_pushed:
            raise NotebooksError(f"{site.name}: commit and push everything first")
        if site.tracks_docs:
            raise NotebooksError(f"{site.name}: still tracks docs/; run untrack first")

    def _rewrite(self, site, mirror, rewritten, paths):
        run(["git", "filter-repo", "--version"])
        for path in (mirror, rewritten):
            if path.exists():
                raise NotebooksError(f"already exists, move it away first: {path}")
        origin = site.git("remote", "get-url", "origin").strip()
        mirror.parent.mkdir(parents=True, exist_ok=True)
        run(["git", "clone", "--mirror", origin, mirror])
        run(["git", "clone", "--single-branch", "--branch", "main", "--no-local", mirror, rewritten])
        self._strip(rewritten, paths)
        run(["git", "remote", "add", "origin", origin], rewritten)
        print(f"size: {self._size(mirror)} -> {self._size(rewritten / '.git')}")
        print(f"nothing is pushed yet. Check {rewritten}, then run there:")
        print("  git push --force origin main\n  git switch -c working\n  git push --force origin working")
        print("Then clone the repository again on every machine. Do not pull.")

    @staticmethod
    def _strip(rewritten, paths):
        kept = rewritten / ".git" / "freeze-kept"
        freeze = rewritten / "_freeze"
        if freeze.is_dir():
            shutil.copytree(freeze, kept)
        arguments = [argument for path in paths for argument in ("--path", path)]
        run(["git", "filter-repo", "--force", "--invert-paths", *arguments], rewritten)
        if kept.is_dir():
            shutil.move(kept, freeze)
            run(["git", "add", "_freeze"], rewritten)
            run(["git", "commit", "-q", "-m", "chore(build): re-add freeze results"], rewritten)

    @staticmethod
    def _size(path):
        return run(["du", "-sh", path]).split()[0]
