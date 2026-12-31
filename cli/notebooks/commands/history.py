import shutil
import tempfile
from pathlib import Path

from notebooks.commands.base import Command
from notebooks.errors import NotebooksError
from notebooks.process import run

BACKUP_PATH_DEFAULT = Path("~/Develop/backup")
PATHS_DROPPED = ("docs",)
PATHS_LATEST = ("_freeze",)
PATHS_GENERATED = (*PATHS_DROPPED, *PATHS_LATEST)
LOCAL_REGENERATED = ("docs", ".quarto", ".DS_Store", "__pycache__", ".ruff_cache")
BRANCH_MAIN = "main"
BRANCH_WORKING = "working"


def is_inside(path, folders):
    return any(path == folder or path.startswith(f"{folder}/") for folder in folders)


class Tree:
    """The files of one commit, as {path: blob id}."""

    def __init__(self, repository, commit):
        entries = run(["git", "ls-tree", "-r", "-z", commit], repository).split("\0")
        self.blobs = {
            path: details.split()[2] for details, path in (entry.split("\t", 1) for entry in entries if entry)
        }

    def without(self, folders):
        return {path: blob for path, blob in self.blobs.items() if not is_inside(path, folders)}


class RemoteState:
    """What GitHub holds for a site, checked for anything a rewrite of main would leave behind."""

    def __init__(self, site):
        self.site = site
        site.git("fetch", "--quiet", "--prune", "origin")
        self.heads = self._list("--heads", "refs/heads/")
        self.tags = self._list("--tags", "refs/tags/")

    def _list(self, option, prefix):
        lines = self.site.git("ls-remote", option, "origin").splitlines()
        return {name.removeprefix(prefix): commit for commit, name in (line.split("\t") for line in lines)}

    @property
    def branches_extra(self):
        return sorted(set(self.heads) - {BRANCH_MAIN, BRANCH_WORKING})

    def files_only_on(self, branch):
        """Files on a branch whose content never appears in main's history, generated files aside."""
        listed = self.site.git("rev-list", "--objects", f"origin/{BRANCH_MAIN}").splitlines()
        known = {line.split(" ", 1)[0] for line in listed}
        files = Tree(self.site.path, f"origin/{branch}").without(PATHS_GENERATED)
        return sorted(path for path, blob in files.items() if blob not in known)

    def check(self):
        if BRANCH_MAIN not in self.heads:
            raise NotebooksError(f"{self.site.name}: no {BRANCH_MAIN} branch on GitHub")
        if self.tags:
            raise NotebooksError(f"{self.site.name}: has tags, which keep the old history: {', '.join(self.tags)}")
        for branch in sorted(set(self.heads) - {BRANCH_MAIN}):
            files = self.files_only_on(branch)
            if files:
                shown = ", ".join(files[:5]) + (", ..." if len(files) > 5 else "")
                raise NotebooksError(f"{self.site.name}: branch {branch} has work that is not in main: {shown}")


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
        self._check(site, options)
        remote = RemoteState(site)
        remote.check()
        dropped, latest = [*PATHS_DROPPED, *options.strip], [*PATHS_LATEST, *options.latest]
        folder = options.backup.expanduser()
        mirror, rewritten = folder / f"{site.name}.git", folder / f"{site.name}-rewritten"
        print(f"back up to {mirror}\nrewrite in {rewritten}")
        print(f"drop from history: {', '.join(dropped)}\nkeep only the current version: {', '.join(latest)}")
        self._print_local_only(site)
        if options.apply:
            self._rewrite(site, mirror, rewritten, dropped, latest)
            self._print_steps(remote, rewritten)
        return True

    @staticmethod
    def _check(site, options):
        if not site.is_clean or not site.is_pushed:
            raise NotebooksError(f"{site.name}: commit and push everything first")
        if site.git("stash", "list").strip():
            raise NotebooksError(f"{site.name}: has stashes, which a fresh clone would lose; apply or drop them first")
        if site.tracks_docs:
            raise NotebooksError(f"{site.name}: still tracks docs/; run untrack first")
        missing = [path for path in options.latest if not site.file(path).exists()]
        if missing:
            raise NotebooksError(f"{site.name}: no such path: {', '.join(missing)}")

    @staticmethod
    def _print_local_only(site):
        ignored = site.git("ls-files", "--others", "--ignored", "--exclude-standard", "--directory").splitlines()
        kept = [path for path in ignored if path.rstrip("/").split("/")[-1] not in LOCAL_REGENERATED]
        if kept:
            print(f"not in git, so copy them to the fresh clone if you need them: {', '.join(kept)}")

    def _rewrite(self, site, mirror, rewritten, dropped, latest):
        run(["git", "filter-repo", "--version"])
        for path in (mirror, rewritten):
            if path.exists():
                raise NotebooksError(f"already exists, move it away first: {path}")
        origin = site.git("remote", "get-url", "origin").strip()
        mirror.parent.mkdir(parents=True, exist_ok=True)
        run(["git", "clone", "--mirror", origin, mirror])
        run(["git", "clone", "--single-branch", "--branch", BRANCH_MAIN, "--no-tags", "--no-local", mirror, rewritten])
        self._strip(rewritten, dropped, latest)
        self._verify(mirror, rewritten, dropped)
        run(["git", "remote", "add", "origin", origin], rewritten)
        print(f"size: {self._size(mirror)} -> {self._size(rewritten / '.git')}")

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
            run(["git", "add", "--force", "--", *current], rewritten)
            run(["git", "commit", "-q", "-m", "chore(build): re-add current large files"], rewritten)

    @staticmethod
    def _verify(mirror, rewritten, dropped):
        before = Tree(mirror, BRANCH_MAIN).without(dropped)
        after = Tree(rewritten, "HEAD").blobs
        changed = sorted(path for path in before.keys() | after.keys() if before.get(path) != after.get(path))
        if changed:
            raise NotebooksError(f"the rewritten clone differs from main, so do not push it: {', '.join(changed[:10])}")
        print("every current file is the same in the rewritten clone")

    @staticmethod
    def _print_steps(remote, rewritten):
        def push(branch):
            return f"  git push --force-with-lease={branch}:{remote.heads.get(branch, '')} origin {branch}"

        print(f"nothing is pushed yet. Check {rewritten}, then run there:")
        print(f"{push(BRANCH_MAIN)}\n  git switch -c {BRANCH_WORKING}\n{push(BRANCH_WORKING)}")
        for branch in remote.branches_extra:
            print(f"  git push origin --delete {branch}")
        print("A push that is rejected as stale means GitHub changed since the backup. Start again from a new one.")
        print("Then clone the repository again on every machine. Do not pull.")

    @staticmethod
    def _copy(source, target):
        target.parent.mkdir(parents=True, exist_ok=True)
        if source.is_dir():
            shutil.copytree(source, target, symlinks=True)
        else:
            shutil.copy2(source, target)

    @staticmethod
    def _size(path):
        return run(["du", "-sh", path]).split()[0]
