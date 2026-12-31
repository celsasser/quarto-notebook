import os
import subprocess
import tempfile
import time
import unittest
from pathlib import Path

from notebooks.extension import Extension


class DatesTargetTest(unittest.TestCase):
    """The makefile target that gives pages their real dates in a fresh clone."""

    def setUp(self):
        directory = tempfile.TemporaryDirectory()
        self.addCleanup(directory.cleanup)
        self.root = Path(directory.name)
        (self.root / "qbld.mak").write_text(f"include {Extension.local().path}/tools/qbld.mak\n")
        self.git("init", "-q")
        self.git("config", "user.email", "test@example.com")
        self.git("config", "user.name", "Test")

    def git(self, *arguments, **environment):
        subprocess.run(["git", *arguments], cwd=self.root, check=True, env={**os.environ, **environment})

    def test_each_page_gets_the_date_of_its_last_commit(self):
        for name, date in (("old page.qmd", "2020-03-16T12:00:00"), ("new.qmd", "2024-07-01T23:30:00")):
            (self.root / name).write_text("text")
            self.git("add", name)
            self.git("commit", "-q", "-m", name, GIT_COMMITTER_DATE=f"{date}-0500", GIT_AUTHOR_DATE=f"{date}-0500")
        subprocess.run(["make", "-f", "qbld.mak", "dates"], cwd=self.root, check=True, capture_output=True)
        dates = {
            page.name: time.strftime("%Y-%m-%d", time.localtime(page.stat().st_mtime))
            for page in self.root.glob("*.qmd")
        }
        self.assertEqual(dates, {"old page.qmd": "2020-03-16", "new.qmd": "2024-07-01"})


if __name__ == "__main__":
    unittest.main()
