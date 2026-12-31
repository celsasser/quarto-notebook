import contextlib
import io
import subprocess
import tempfile
import unittest
from pathlib import Path
from types import SimpleNamespace

from notebooks.change_set import ChangeSet
from notebooks.commands.audit import AuditCommand
from notebooks.commands.freeze import FreezeCommand
from notebooks.commands.history import HistoryCommand
from notebooks.commands.links import LinksCommand
from notebooks.commands.publish import PublishCommand, UntrackCommand
from notebooks.commands.theme import SITE_STYLES, ThemeCommand
from notebooks.errors import NotebooksError
from notebooks.ignore_file import IgnoreFile
from notebooks.main import main
from notebooks.site import EXTENSION_PATH, Site
from notebooks.yaml_document import YamlDocument

CONFIG = """project:
  type: website  # a comment that stays
  output-dir: docs

website:
  title: "Sample"
  sidebar:
    style: docked
    contents:
      - text: "Home"
        file: index.qmd

# Document defaults
format:
  html:
    code-fold: show
    css: styles.css
    date-format: "MMMM D, YYYY"
    link-external-newwindow: true
    mermaid:
      theme: forest
    theme: cosmo
    toc: true
    toc-depth: 5
"""

STYLES = """
div.sidebar-title { color: #123456; padding-right: 4pt; }
.local, .definition { color: red; }
.unused { color: blue; }
"""

INDEX = """---
title: "Home"
---

::: {.local}
[Quarto](https://quarto.org){target=_blank}
:::
"""


class CompilerStub:
    def compile_extension(self, site_scss):
        return SimpleNamespace(class_names={"definition"})


class SiteTestCase(unittest.TestCase):
    def setUp(self):
        directory = tempfile.TemporaryDirectory()
        self.addCleanup(directory.cleanup)
        self.root = Path(directory.name)
        self.site = Site("sample", self.root / "sample", "owner/sample")
        self.site.path.mkdir()
        self.write("_quarto.yml", CONFIG)
        self.write("styles.css", STYLES)
        self.write("index.qmd", INDEX)
        self.git("init", "-q", "-b", "main")
        self.git("config", "user.email", "test@example.com")
        self.git("config", "user.name", "Test")
        self.commit()

    def write(self, relative_path, text):
        path = self.site.file(relative_path)
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(text, encoding="utf-8")

    def git(self, *arguments):
        subprocess.run(["git", *arguments], cwd=self.site.path, check=True, capture_output=True)

    def commit(self):
        self.git("add", "-A")
        self.git("commit", "-q", "-m", "test")

    def install_extension(self):
        self.write(f"{EXTENSION_PATH}/_extension.yml", "title: Notebook\nversion: 0.2.0\n")
        self.commit()

    def changes(self, command):
        changes = ChangeSet(self.site)
        command.collect(self.site, changes)
        return changes


class ThemeTest(SiteTestCase):
    def theme(self):
        return self.changes(ThemeCommand(CompilerStub()))

    def test_format_keeps_only_what_differs_from_the_extension(self):
        config = YamlDocument(self.theme().files["_quarto.yml"])
        expected = {"code-fold": "show", "toc-depth": 5, "theme": [SITE_STYLES]}
        self.assertEqual(config.value("format"), {"notebook-html": expected})

    def test_text_outside_the_format_block_is_untouched(self):
        before, after = CONFIG.partition("format:")[0], self.theme().files["_quarto.yml"].partition("format:")[0]
        self.assertEqual(before, after)

    def test_sidebar_title_is_carried_over_and_unset_properties_are_neutral(self):
        styles = self.theme().files[SITE_STYLES]
        self.assertIn("$sidebar-title-color: #123456;", styles)
        self.assertIn("$sidebar-title-transform: none;", styles)
        self.assertIn("padding-right: 4pt;", styles)

    def test_only_used_classes_the_extension_lacks_are_carried_over(self):
        styles = self.theme().files[SITE_STYLES]
        self.assertIn(".local {", styles)
        self.assertNotIn(".definition", styles)
        self.assertNotIn(".unused", styles)

    def test_page_with_its_own_html_format_is_converted(self):
        self.write(
            "page.qmd",
            "---\ntitle: P\nformat:\n    html:\n        number-sections: true\n        toc: true\n---\nBody\n",
        )
        text = self.theme().files["page.qmd"]
        self.assertEqual(text, "---\ntitle: P\nformat:\n  notebook-html:\n    number-sections: true\n---\nBody\n")

    def test_page_format_that_only_repeats_shared_options_is_removed(self):
        self.write("page.qmd", "---\ntitle: P\nformat:\n  html:\n    mermaid:\n      theme: forest\n---\nBody\n")
        self.assertEqual(self.theme().files["page.qmd"], "---\ntitle: P\n---\nBody\n")

    def test_page_format_keeps_other_formats(self):
        self.write("page.qmd", "---\nformat:\n  html: default\n  pdf: default\n---\nBody\n")
        document = YamlDocument(self.theme().files["page.qmd"].split("---\n")[1])
        self.assertEqual(document.value("format"), {"notebook-html": "default", "pdf": "default"})

    def test_page_with_only_a_word_for_format_is_converted(self):
        self.write("page.qmd", "---\ntitle: P\nformat: html\n---\nBody\n")
        self.assertEqual(self.theme().files["page.qmd"], "---\ntitle: P\n---\nBody\n")


class FreezeTest(SiteTestCase):
    def test_adds_execute_block(self):
        text = self.changes(FreezeCommand()).files["_quarto.yml"]
        self.assertEqual(text, CONFIG.replace("website:\n", "execute:\n  freeze: auto\n\nwebsite:\n", 1))

    def test_replaces_other_value_and_keeps_siblings(self):
        self.write(
            "_quarto.yml", CONFIG.replace("website:\n", "execute:\n  echo: true\n  freeze: false\n\nwebsite:\n", 1)
        )
        changes = self.changes(FreezeCommand())
        execute = YamlDocument(changes.files["_quarto.yml"]).value("execute")
        self.assertEqual(execute, {"freeze": "auto", "echo": True})
        self.assertEqual(changes.notes, ["replaces freeze: false"])


class LinksTest(SiteTestCase):
    def strip(self, text):
        self.write("page.qmd", text)
        return self.changes(LinksCommand())

    def test_strips_every_written_form(self):
        for block in (
            "{target=_blank}",
            '{target="_blank" rel="noopener"}',
            '{target="_blank", rel="noopener"}',
            "{target=_begin}",
        ):
            with self.subTest(block):
                stripped = self.strip(f"[a](https://b.org){block} c\n").files["page.qmd"]
                self.assertEqual(stripped, "[a](https://b.org) c\n")

    def test_strips_links_with_parentheses_or_brackets_in_the_address(self):
        for destination in ("https://b.org/x_(y)", "<https://b.org/x>", 'https://b.org "a (long) title"'):
            with self.subTest(destination):
                stripped = self.strip(f"[a]({destination}){{target=_blank}}\n").files["page.qmd"]
                self.assertEqual(stripped, f"[a]({destination})\n")

    def test_leaves_links_to_the_sites_own_files_alone(self):
        for destination in ("reference/paper.pdf", "./apps/demo.html", "other.qmd#part", "#https:"):
            with self.subTest(destination):
                self.assertNotIn("page.qmd", self.strip(f"[a]({destination}){{target=_blank}}\n").files)

    def test_leaves_code_alone(self):
        link = "[a](https://b.org){target=_blank}"
        self.assertNotIn("page.qmd", self.strip(f"`{link}`\n\n```markdown\n{link}\n```\n").files)

    def test_reports_mixed_attributes(self):
        changes = self.strip("one\n[a](https://b.org){.button target=_blank}\n")
        self.assertNotIn("page.qmd", changes.files)
        self.assertIn("edit by hand: page.qmd:2 {.button target=_blank}", changes.notes)


class PublishTest(SiteTestCase):
    def test_requires_the_extension(self):
        with self.assertRaises(NotebooksError):
            self.changes(PublishCommand())

    def test_adds_workflow_version_freeze_and_footer(self):
        self.install_extension()
        files = self.changes(PublishCommand()).files
        config = YamlDocument(files["_quarto.yml"])
        self.assertIn("NOTEBOOK_BUILD", config.value("website", "sidebar", "footer"))
        self.assertEqual(config.value("execute", "freeze"), "auto")
        self.assertEqual(files["_variables.yml"], "version: 0.1\n")
        self.assertIn(".github/workflows/publish.yml", files)

    def test_running_it_twice_changes_nothing_more(self):
        self.install_extension()
        self.changes(PublishCommand()).apply()
        self.assertEqual(self.changes(PublishCommand()).files, {})


class ApplyTest(SiteTestCase):
    def test_refuses_uncommitted_changes(self):
        changes = self.changes(FreezeCommand())
        self.write("notes.txt", "work in progress")
        with self.assertRaisesRegex(NotebooksError, "sample: commit or stash"):
            changes.apply()

    def test_dry_run_writes_nothing(self):
        with contextlib.redirect_stdout(io.StringIO()):
            FreezeCommand().run(self.site, SimpleNamespace(apply=False))
        self.assertTrue(self.site.is_clean)


class HistoryTest(SiteTestCase):
    def setUp(self):
        super().setUp()
        self.git("clone", "-q", "--bare", ".", self.root / "origin.git")
        self.git("remote", "add", "origin", self.root / "origin.git")
        self.git("fetch", "-q")

    def history(self, apply=False, latest=()):
        options = SimpleNamespace(apply=apply, strip=[], latest=list(latest), backup=self.root / "backup")
        output = io.StringIO()
        with contextlib.redirect_stdout(output):
            HistoryCommand().run(self.site, options)
        return output.getvalue()

    def push(self):
        self.commit()
        self.git("push", "-q", "origin", "main")

    def test_refuses_while_docs_are_tracked(self):
        self.write("docs/index.html", "built")
        self.push()
        with self.assertRaisesRegex(NotebooksError, "still tracks docs/"):
            self.history()

    def test_refuses_unpushed_commits(self):
        self.write("page.qmd", "new")
        self.commit()
        with self.assertRaisesRegex(NotebooksError, "commit and push"):
            self.history()

    def test_refuses_a_latest_path_that_does_not_exist(self):
        with self.assertRaisesRegex(NotebooksError, "no such path: images/logo.afphoto"):
            self.history(latest=["images/logo.afphoto"])

    @unittest.skipIf(
        subprocess.run(["git", "filter-repo", "--version"], capture_output=True).returncode, "needs git-filter-repo"
    )
    def test_drops_old_builds_and_keeps_sources_and_current_versions(self):
        self.write("docs/index.html", "built")
        self.write("_freeze/index.json", "old")
        self.write("images/logo.afphoto", "large")
        self.write("images/logo.webp", "exported")
        self.push()
        self.git("rm", "-r", "-q", "docs")
        self.write("_freeze/index.json", "current")
        self.write("images/logo.afphoto", "small")
        self.push()
        self.history(apply=True, latest=["images/logo.afphoto"])
        rewritten = self.root / "backup" / "sample-rewritten"
        self.assertEqual((rewritten / "images/logo.afphoto").read_text(), "small")
        self.assertEqual((rewritten / "images/logo.webp").read_text(), "exported")
        log = subprocess.run(
            ["git", "log", "--all", "--name-only", "--format="], cwd=rewritten, capture_output=True, text=True
        )
        self.assertNotIn("docs/", log.stdout)
        self.assertEqual(log.stdout.count("_freeze/index.json"), 1)
        self.assertEqual(log.stdout.count("images/logo.afphoto"), 1)
        self.assertIn("index.qmd", log.stdout)
        self.assertEqual((rewritten / "_freeze/index.json").read_text(), "current")
        self.assertIn("docs/", self.site.git("log", "--name-only", "--format="))


class MainTest(SiteTestCase):
    def setUp(self):
        super().setUp()
        self.registry = self.root / "registry.toml"
        self.registry.write_text(f'[sites.sample]\npath = "{self.site.path}"\nremote = "owner/sample"\n')

    def main(self, *arguments):
        output, errors = io.StringIO(), io.StringIO()
        with contextlib.redirect_stdout(output), contextlib.redirect_stderr(errors):
            status = main(["--registry", str(self.registry), *arguments])
        return status, output.getvalue(), errors.getvalue()

    def test_lists_sites(self):
        self.assertEqual(self.main("list")[0:2], (0, f"{'sample':<14}{self.site.path}\n"))

    def test_unknown_site_is_an_error(self):
        status, _, errors = self.main("freeze", "nowhere")
        self.assertEqual(status, 2)
        self.assertIn("unknown site: nowhere", errors)

    def test_failure_in_a_site_sets_the_exit_code(self):
        status, _, errors = self.main("publish", "sample")
        self.assertEqual(status, 1)
        self.assertIn("convert it with theme first", errors)


class AuditTest(SiteTestCase):
    def test_reports_classes_the_extension_does_not_define(self):
        command = AuditCommand()
        command.provided = {"definition"}
        output = io.StringIO()
        with contextlib.redirect_stdout(output):
            command.run(self.site, None)
        self.assertRegex(output.getvalue(), r"undefined classes: +local \(1 pages\)")
        self.assertRegex(output.getvalue(), r"target= on web links: +1")

    def test_says_when_it_cannot_check_the_classes(self):
        self.site.file("styles.css").unlink()
        output = io.StringIO()
        with contextlib.redirect_stdout(output):
            AuditCommand().run(self.site, None)
        self.assertRegex(output.getvalue(), r"undefined classes: +not checked")


class SitePublished(Site):
    pages_build_type = "workflow"


class UntrackTest(SiteTestCase):
    def setUp(self):
        super().setUp()
        self.site = SitePublished(self.site.name, self.site.path, self.site.remote)

    def test_refuses_while_pages_serves_the_docs_folder(self):
        self.site.pages_build_type = "legacy"
        with self.assertRaisesRegex(NotebooksError, "still serves the docs/ folder"):
            self.changes(UntrackCommand())

    def test_adds_only_the_missing_ignore_entries(self):
        self.write(".gitignore", "# ours\n.DS_Store\nmine/\n")
        text = self.changes(UntrackCommand()).files[".gitignore"]
        self.assertTrue(text.startswith("# ours\n.DS_Store\nmine/\n\n"))
        self.assertEqual(text.count(".DS_Store"), 1)
        self.assertEqual(IgnoreFile(text).missing, [])

    def test_keeps_the_pages_and_takes_them_out_of_git(self):
        self.write("docs/index.html", "built")
        self.commit()
        self.changes(UntrackCommand()).apply()
        self.assertFalse(self.site.tracks_docs)
        self.assertTrue(self.site.file("docs/index.html").is_file())
        self.commit()
        self.assertTrue(self.changes(UntrackCommand()).is_empty)


if __name__ == "__main__":
    unittest.main()
