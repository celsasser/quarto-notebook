# Quarto Notebook Spec

## Purpose

Eleven Quarto notebook sites began from one template and have drifted apart. Each has its own stylesheet, its own copy of the build makefile and its own way of opening external links. Years of committed `docs/` builds have bloated their histories.

This repo gives them one shared look and behavior, a few per-site settings, a scripted way to stay current, and smaller repos.

## Rules

1. **A notebook never depends on files outside its own folder.** It renders, builds and checks its links from a plain clone, plus installed programs (Quarto, Python, R, make).
2. **If we will want to update a file later, it goes in the extension.** The starter writes a file once; after that the site owns it and edits it directly.
3. **Nobody edits a site's `_extensions/` by hand.** The next update overwrites it.
4. **Generated pages are not committed.** `docs/` is built locally and in CI, and git ignores it. `_freeze/` is committed.

## Architecture

One standalone, public repo with three parts:

| Part | Reaches a site through | Covers |
|---|---|---|
| Extension (`_extensions/notebook/`) | `quarto add`, `quarto update` | Styles, tooltips, link filter, shared HTML options, `qbld.mak`, `qlv` |
| Starter (`starter/`) | `notebooks new`, once per site | Files a site owns and edits after creation |
| CLI (`bin/notebooks`) | Never; it runs from this repo | Creating, updating, auditing and converting sites, history pruning |

`quarto add` copies the extension into the site, where it is committed. Each site is therefore pinned to a known version. Updating is deliberate: a change here affects nothing until a site runs `quarto update`.

It is not a submodule. That would add an init step on every machine and in CI, and a pointer commit in eleven repos for each change, to do a job `quarto add` already does.

## Extension

```
_extensions/notebook/
  _extension.yml        # html format: theme layers, filter, tooltips, link options
  styles/
    settings.scss       # default value of every per-site setting
    embedded-fonts.scss
    embedded-images.scss
    base.scss
    chrome.scss         # sidebar, tooltips, mermaid, code output
    annotations.scss
    utility-classes.scss
    callouts.scss
    panels.scss
  filters/              # Lua filters that run at render time
    url-filter.lua
  includes/             # HTML added to every page
    tooltips.html
  tools/                # programs run by hand
    qbld.mak
    qlv
```

Quarto requires `_extension.yml` at the top. Everything else is grouped by what it does.

A site selects it with `format: notebook-html`. It requires Quarto 1.9 or later.

`_extension.yml` carries `theme`, `filters`, `include-after-body: includes/tooltips.html`, `link-external-newwindow: true` and `embed-resources: false`. It also sets the page defaults the sites agree on: `callout-appearance`, `date`, `date-format`, `page-layout: full`, `toc`, `toc-depth` and `toc-expand`, plus the neutral mermaid theme. A site's own value wins, so converting a site also removes its own mermaid theme. `grid` and `code-fold` differ between sites, so they stay in each `_quarto.yml`. sps-602, sps-606, sps-607, sps-624 and math do not set `page-layout` today; check their pages when converting them.

### Styles

- The source is sps-622's `styles/`. Its `site.scss` holds shared rules, so it becomes `chrome.scss`, with the hard-coded sidebar-title values moved to `settings.scss`.
- `settings.scss` is new. sps-622 has no `!default` variables today.
- A callout with a custom title (`data-label`) names its type in small print on the right, such as "Explanation". It is left out when the title is the default, where it would only repeat it. `data-kind` replaces the name.
- Fonts and images are embedded as data, in `embedded-fonts.scss` and `embedded-images.scss`. Keep each font's license in `licenses/`. Quarto resolves a stylesheet `url()` against the site's root, never the extension, and the render fails if the file is missing.
- Do not name a layer after a Bootstrap partial (`utilities`, `helpers`, `variables`, `mixins`, `images`, ...). Bootstrap's `@import` picks it up instead of its own. The build then fails or, worse, succeeds with rules missing.

### Per-site settings

Each site has a `styles/site.scss` that overrides the `!default` variables in `settings.scss`, plus any styling only that site needs:

- `$sidebar-title-color`, and any other sidebar-title properties that differ. The title text stays in `_quarto.yml`.
- `$highlight-color`, which defaults to the muted yellow `#fff8e5`.

The site lists only its own file, `theme: [styles/site.scss]`. Quarto merges that list with the extension's, and the site's values win (tested on 1.9.38).

### Tooltips

An element with a `data-tip` attribute shows a styled tooltip. `tooltips.html` uses the copy of tippy that Quarto loads for its own hover features (citations, footnotes, cross-references). Those are on by default; a site that turns them all off loses the tooltips.

### External links

Every external link opens in its own tab. That takes two mechanisms:

- `url-filter.lua` sets `target="_blank"` on every Markdown `http(s)` link at render time.
- `link-external-newwindow` covers raw HTML `<a>` tags in the browser. It is not enough alone: it treats links to the current host as internal, and all the notebooks share `celsasser.github.io`. About 200 links from one notebook to another depend on the filter.

The arrow after an external link comes from the stylesheet. `link-external-icon` stays off: it draws a second arrow on top of the first, and skips links between published notebooks.

Sidebar links in `_quarto.yml` are covered by neither and keep `target: _blank` by hand. Hand-written `{target=_blank}` and `rel` attributes on web links are redundant once a site has the extension. On a link to one of the site's own files, such as a PDF or an app, `{target=_blank}` still does its job and stays.

### Build tools

| Tool | Decision |
|---|---|
| `qbld.mak` | Moves here from `~/Develop/machine/bin`. The sites' eleven copies exist in five versions |
| `qlv` (broken local links) | Moves here from `~/Develop/machine/bin` |
| `qbld`, `qclean`, `qscrub` | Retire; `qbld.mak` replaces them |
| `pyenvaudit` | Stays in `machine`; it is not Quarto-specific |

Each site keeps a one-line `qbld.mak` that includes `_extensions/celsasser/notebook/tools/qbld.mak`, so `make -f qbld.mak site` works as it does today. Installing from a local clone uses `_extensions/notebook/` instead, which matters when testing unpublished changes.

Changes `qbld.mak` needs:

- Release mode watches `styles/` and `_extensions/` instead of `styles.css`.
- `help` uses `grep -h`, because `$(MAKEFILE_LIST)` now holds two files.
- A new target, `links`, runs `qlv`.
- A new target, `dates`, dates each page by its last commit. Pages show the file's modification time, which in a fresh clone is the time of the clone.

## Starter

Files a new site gets once and then owns:

- `_quarto.yml`: title, sidebar skeleton, `freeze: auto`, `format: notebook-html`
- `_variables.yml`: `version: "0.1"`
- `index.qmd`, with the version in its title
- `styles/site.scss`: the per-site settings, ready to fill in
- `qbld.mak`: the one-line include
- `.gitignore`: the eleven existing files merged into one, plus `/docs/`
- `.github/workflows/publish.yml`
- `favicon.png` and `images/logo.png`: placeholders to replace

`notebooks new` delivers it. Quarto's own commands do not fit: `quarto create project` has no hook for our files, and `quarto use template` skips dotfiles such as `.gitignore`.

## CLI

`bin/notebooks` is a Python CLI; its code is in `cli/` and needs Python 3.11 or later and ruamel.yaml. The site registry (name, path, remote) lives in the private `machine` repo at `~/Develop/machine/etc/notebooks.toml`. Commands take one or more site names, or `all`.

A command that edits a site prints a diff by default, and `--apply` writes the changes. It refuses a site with uncommitted changes, so commit after each step.

The CLI edits files that people wrote by hand, so it prefers stopping to guessing. YAML is changed line by line, and each edit is checked: the new text has to parse to the old settings plus exactly that change. `theme` and `compare` use the extension the site has, or the published one, never unpublished work in this repository.

| Subcommand | Does |
|---|---|
| `list` | Lists the sites in the registry |
| `new` | Creates a site: copies `starter/`, fills in the title, runs `quarto add` |
| `update` | Installs the published version of the extension if it is newer. Never touches files the site owns |
| `audit` | Reports per site: Quarto and extension versions, git size, dirty or unpushed state, engines, `target=` count, freeze setting, missing `.gitignore` entries, and classes used in `.qmd` files that the extension does not define |
| `theme` | Converts a site: adds the extension, switches the format, removes keys and files the extension now owns, writes `styles/site.scss` from the current sidebar-title values, and replaces `qbld.mak` with the include |
| `compare` | Renders an empty site with the old styles and one with the new, and reports property differences per selector, for the classes the site uses |
| `links` | Strips `target` and `rel` attribute blocks after Markdown links to web pages, including the `target=_begin` typo. Lists blocks that hold other attributes for hand edits |
| `freeze` | Sets `execute: freeze: auto` |
| `publish` | Adds `publish.yml`, `freeze: auto`, the version footer, and a version if there is none. Puts an existing version in quotes |
| `untrack` | Adds the shared entries that `.gitignore` lacks and takes `docs/` out of git. Refuses while GitHub Pages still serves that folder |
| `history` | Backs up a site and does the [history rewrite](#history-rewrite) in a separate clone. Refuses a site with stashes, tags, or a branch with work that is not in `main`. Checks that every current file survived. Never pushes; it prints the commands to run |

## Publishing

### Workflow

`publish.yml` renders the site and publishes it to GitHub Pages on every push to `main`, whether from a direct commit or a merged PR. Working directly on `main` is normal; branches are for larger work and do not publish.

- **Routine:** edit, render locally (`make -f qbld.mak mods`), commit the page with its `_freeze/` changes, push.
- **CI installs Quarto and nothing else.** A page whose code was not rendered locally makes the build fail, which leaves the live site as it was.
- **`publish.yml` stays thin.** GitHub requires it in `.github/workflows/`, where extension updates cannot reach it. It checks out the full history, which `dates` needs, installs a pinned Quarto version, runs `make -f qbld.mak dates site`, and deploys.
- A new push cancels a build still in progress.
- After a fresh clone, run `make -f qbld.mak site` before `mods`. There is no `docs/` yet, so `mods` would execute every page.

Expected cost is zero (checked 2026-12-30). The first real run, on jrn-tech, took under a minute from push to live: 9 seconds to build seven pages, the rest to install Quarto and deploy. sps-622 takes about three and a half minutes, two of them to build 62 pages. A Linux runner costs $0.006 per minute against a monthly allowance of $12 on Free or $18 on Pro, which is about 300 ten-minute builds on Pro. Public repos are free. Uploaded sites count toward artifact storage (500 MB on Free, 1 GB on Pro), so keep them for one day.

### Freeze

- Every site sets `freeze: auto` and commits `_freeze/`. In sps-622 it is 73 MB, against 270 MB for `docs/`.
- Quarto hashes the whole `.qmd` to decide whether a saved result is current. Any edit to a page with code, even a typo fix, needs a local render before the push.
- Freeze applies only to full site renders. Rendering a single file always executes it and updates its `_freeze/` entry.
- math sets `freeze: false # Always re-execute everything` on purpose. It has to change to `auto` to publish through CI.

## Versioning

- `_variables.yml` holds `version:`, and `index.qmd` shows it in the title. sps-622 is the model. Write it in quotes (`version: "0.10"`); without them YAML reads a number and shows `0.1`.
- Sites that already have a version: sps-622, jrn-tech, language, llms, math, ucsd-appdsp. Sites that need one: sps-602, sps-606, sps-607, sps-624, ucsd-sigsys.
- The sidebar footer shows the version and the build hash (short commit SHA) on every page, at the bottom of the window or below a longer menu. The workflow puts the hash in the `NOTEBOOK_BUILD` environment variable, which the footer reads with Quarto's `env` shortcode; a local build shows `dev`.

## Migration

### Sites

Measured 2026-11-23.

| Site | Path | Engine | `.git` | `target=` attrs | Notes |
|---|---|---|---|---|---|
| sps-602 | `school/sps-602/notes` | Python | 215 MB | 6 | |
| sps-606 | `school/sps-606/notes` | R + Python | 219 MB | 287 | |
| sps-607 | `school/sps-607/notes` | R | 104 MB | 0 | |
| sps-622 | `school/sps-622/notes` | Python | 1.0 GB | 2 | already SCSS, freeze, tooltips |
| sps-624 | `school/sps-624/notes` | R | 183 MB | 0 | |
| ucsd-appdsp | `school/ucsd-appdsp/notes` | Python | 427 MB | 208 | 13 with `rel="noopener"` |
| ucsd-sigsys | `school/ucsd-sigsys/notes` | Python | 157 MB | 1 | |
| jrn-tech | `school/jrn-tech` | none | 51 MB | 25 | |
| language | `school/language` | Python | 141 MB | 287 | has its own `lint.lua` filter |
| llms | `school/llms` | Python | 95 MB | 63 | |
| math | `school/math` | Python + R | 281 MB | 0 | `freeze: false` |

Out of scope: sps-605 (retired), `nb-map`, the `assigned/` and `labs/` sub-projects, `projects/`, `prototypes/`, and standardizing Python and R versions.

### Steps per site

On `working`:

1. `audit`, then settle each class the extension does not define. A generic one goes in the extension, usually as one entry in `$callouts`. A site-specific one goes in `styles/site.scss`.
2. `theme`, then `compare`. The owner approves the visual differences. `theme` also has to change `format: html` in a page's own front matter to `notebook-html`; a page that keeps `html` skips the extension without any warning. sps-602, sps-607, sps-624, ucsd-appdsp, ucsd-sigsys and math have pages that set `format`.
3. `links`, then `publish`, which also covers `freeze` and a missing version.
4. Retarget any [sps-605 links](#sps-605-links).
5. Render the full site, which executes all code and needs the site's Python or R environment. Spot check, commit, and squash-merge to `main`.
6. [Switch to the workflow](#switching-to-the-workflow).
7. [Rewrite the history](#history-rewrite).

### Switching to the workflow

The order matters, so the site never goes down:

1. Commit a current `_freeze/`.
2. Change the repo's Pages source from the `docs/` folder to GitHub Actions.
3. Merge to `main`, which runs the workflow, and confirm that the published site is right.
4. Run `untrack`.

### History rewrite

A one-time job per site that keeps the `.qmd` history and drops old builds. It needs `git-filter-repo` from conda-forge.

1. Confirm that the site publishes from the workflow, the tree is clean, and everything is pushed.
2. In a fresh clone, run `git filter-repo --analyze` to find other large paths, such as old PDFs or data.
3. Run `history --apply`, with `--strip <path>` for each one to drop, or `--latest <path>` to keep only its current version. Affinity originals (`.afphoto`) stay in git, so shrink them first and use `--latest`. The command makes a mirror backup and a rewritten clone in `~/Develop/backup/`, keeps the current `_freeze/`, and reports both sizes.
4. Check the rewritten clone, then force-push `main` and a new `working` from it, using the commands it prints.
5. **Re-clone on the other machines. Do not pull.** GitHub's reported size shrinks only after its own garbage collection.

### sps-605 links

sps-605 is retired; its content moved to sps-606 and math, and its site is gone. These links still point at it:

- ucsd-appdsp: `references.qmd`, `statistics.qmd`
- ucsd-sigsys: `precalc.qmd`
- language: `_variables.yml`, `shell.qmd`
- jrn-tech, llms, math: `_variables.yml`

## Milestones

| Milestone | Delivers |
|---|---|
| v0.1 | The extension, an example site in this repo that exercises every style, and sps-622 converted to the extension |
| v0.2 | The CLI's conversion commands and the workflow. jrn-tech goes through every migration step, including the history rewrite. sps-622 switches to the workflow, which tests frozen results in CI |
| v0.3 | The other nine sites, one at a time |
| v0.4 | The starter and `notebooks new` |

The example site is also the basis for the `Milestone Baseline` in `GUIDE.md`.

## Acceptance

- **Styles:** sps-622 looks the same before and after conversion. Elsewhere, `compare` shows only approved differences. Check one page for each of: callouts, panels, `see-more`, highlights, `.shouting`.
- **Links:** every external Markdown link in the rendered pages has `target="_blank"`, and no link to another page of the site does. On a published site, a link to another notebook opens in a new tab. `audit` finds no `target=` on web links.
- **Tooltips:** a `data-tip` element shows its tooltip in every site.
- **Self-contained:** a fresh clone of a site, on a machine without this repo, renders and runs `qbld.mak`.
- **Freeze:** a second full render executes no code.
- **Workflow:** a push to `main` updates the published site, and `git ls-files docs` returns nothing.
- **History:** `git count-objects -vH` shows the reduction, a fresh clone renders, and the published site loads after the force-push.

## Open Questions

| Question | Settle in |
|---|---|
| When does a site's version get bumped, now that work on `main` has no milestone PR? A `notebooks version` command is one option | v0.2 |

## Not Planned

Ideas to pick up if they earn it:

- Shipping `language`'s `lint.lua` in the extension, switched on per site. It warns about suspect tables and code blocks.
- One shared list of links to the other notebooks, instead of a copy in each site's `_variables.yml`.
