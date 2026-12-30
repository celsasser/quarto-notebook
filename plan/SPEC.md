# Notebook Standardization Plan

> Brainstorming document. We collect everything here first, then convert it into the spec.

## Decisions Needed

None right now. Smaller open points are in [Versioning](#versioning-open-task) and the wish list candidates.

## Decided

- **2026-12-30: this repo will be public**, so `quarto add celsasser/quarto-notebook` works from any machine. The site registry stays out of it, in the private `machine` repo.
- **2026-12-30: a GitHub workflow builds and publishes each site** on every push to `main`, straight to GitHub Pages. Working directly on `main` becomes normal; branches remain for larger work. See [Build workflow](#build-workflow).
- **2026-12-30: `docs/` is no longer committed.** It is still built locally, but git ignores it. `_freeze/` is committed.
- **2026-12-30: render locally before pushing.** CI installs only Quarto and does not execute code.
- **2026-12-30: one standalone repo with three parts**, an extension, a starter and a CLI. Not a submodule. See [What This Repo Is](#what-this-repo-is).
- **2026-12-30: a notebook never depends on files outside its own folder.** It renders, builds and checks its links from a plain clone, plus installed programs (Quarto, Python, R, make).
- **2026-12-30: if we will want to update a file later, it goes in the extension, not the starter.** The starter writes a file once; after that the site owns it and edits it directly.
- **2026-12-30: `qbld.mak` and `qlv` ship in the extension.** The `notebooks` CLI lives in this repo, not in `~/Develop/machine`. See [Quarto tools](#quarto-tools).
- **2026-12-29: `qbld`, `qclean` and `qscrub` retire.**

## Wish List

| # | Item | Priority | Where it stands |
|---|---|---|---|
| 1 | Shared styles | core | Designed: [Shared extension](#shared-extension-celsasserquarto-notebook) |
| 2 | Tooltips | core | Designed: `tooltips.html` ships in the extension |
| 3 | External links open in their own tab | core | Designed: sps-622's `url-filter.lua` ships in the extension. See [External links](#external-links) |
| 4 | Freeze | core | Designed: [Freeze](#freeze) |
| 5 | Version shown on every site | core | sps-622's model, open details: [Versioning](#versioning-open-task) |
| 6 | Build hash next to the version | core | Raised from low, because CI builds make it accurate and useful: [Versioning](#versioning-open-task) |
| 7 | New-site starter: `_quarto.yml`, `.gitignore`, `favicon.png`, `images/logo.png` | core | New: [New-site starter](#new-site-starter) |
| 8 | GitHub workflow that builds and publishes the site | core | Decided: [Build workflow](#build-workflow) |
| 9 | Move the Quarto tools here from `~/Develop/machine/bin` | core | Decided: [Quarto tools](#quarto-tools) |
| 10 | History pruning | core | Designed: [History rewrite](#history-rewrite) |
| 11 | Convert the eleven existing sites | core | Designed: [Execution Order](#execution-order) |

Candidates not asked for yet:

- **Markdown lint**: `language` has a `lint.lua` filter that warns about suspect tables and code blocks. It could ship in the extension, switched on per site.
- **Shared `_variables.yml` links**: sps-622 keeps links to the other notebooks there. One shared list would mean one edit when a site moves.
- **Shared page defaults**: `grid`, `toc-*`, `page-layout`, `date-format`, `code-fold` and the mermaid theme are repeated in every `_quarto.yml`.
- **Example site** in this repo that exercises every style. It would double as the test for `/milestone-test`.

## What This Repo Is

One standalone repo with three parts, not a submodule.

| Part | Reaches a site through | Covers |
|---|---|---|
| Extension (`_extensions/notebook/`) | `quarto add`, `quarto update` | Styles, tooltips, link filter, shared HTML options, `qbld.mak`, `qlv` |
| Starter (`starter/`) | `notebooks new`, once per site | Files a site owns and edits after creation |
| CLI (`bin/notebooks`) | Never; it runs from this repo | Creating, updating, auditing and converting sites, history pruning |

No site needs the CLI to build. A machine without this repo can still do everything except those management chores.

Why not a submodule:

- Quarto already has a distribution mechanism. `quarto add` copies the extension into the site, where it is committed. Each site is pinned to a known version and builds from a plain clone.
- A submodule needs an init step on every machine and in CI, and a pointer commit in eleven repos for each change.
- Quarto looks for extensions in `_extensions/`, so a submodule holding the starter and tools as well would need links or copies anyway.

The cost is that updates are not automatic: each site runs `quarto update`. `notebooks update` does that for one site or all eleven.

## Context

There are eleven Quarto notebook sites. They began from one template and have drifted apart. Each has its own `styles.css`. Only sps-622 uses freeze and tooltips. External links are forced open in a new window by hand, using about 690 `{target=_blank}` attributes. Repo histories are bloated by years of committed `docs/` builds, including the old embedded-resource HTML. The goal is one shared look and behavior with a few per-site settings, scripted wherever possible, and smaller repos. A GitHub workflow replaces the committed `docs/` as the deploy mechanism.

Already true everywhere: no embedded resources, sidebar navigation, `output-dir: docs`, `link-external-newwindow: true`. Python and R versions are not standardized and are out of scope.

## Inventory (2026-11-23)

| Repo | Path | Engine | `.git` | `target=` attrs | Notes |
|---|---|---|---|---|---|
| sps-602 | `school/sps-602/notes` | Python | 215 MB | 6 | |
| sps-606 | `school/sps-606/notes` | R + Python | 219 MB | 287 | |
| sps-607 | `school/sps-607/notes` | R | 104 MB | 0 | |
| sps-622 | `school/sps-622/notes` | Python | 1.0 GB | 2 | already SCSS, freeze, tooltips |
| sps-624 | `school/sps-624/notes` | R | 183 MB | 0 | |
| ucsd-appdsp | `school/ucsd-appdsp/notes` | Python | 427 MB | 208 | 13 with `rel="noopener"` |
| ucsd-sigsys | `school/ucsd-sigsys/notes` | Python | 157 MB | 1 | |
| jrn-tech | `school/jrn-tech` | none | 51 MB | 25 | |
| language | `school/language` | Python | 141 MB | 287 | |
| llms | `school/llms` | Python | 95 MB | 63 | |
| math | `school/math` | Python + R | 281 MB | 0 | `freeze: false` set deliberately |

Out of scope: sps-605 ([retired](#sps-605-retirement-open-task)), `nb-map`, the `assigned/` and `labs/` sub-projects, and `projects/`/`prototypes/`.

## Design

### Shared extension: `celsasser/quarto-notebook`

A Quarto format extension in its own repo, built from sps-622's `styles/` and `tooltips.html`:

```
_extensions/notebook/
  _extension.yml        # format: html; theme layers, filters, include-after-body, link options
  styles/settings.scss, base.scss, chrome.scss, annotations.scss, utility-classes.scss, callouts.scss, panels.scss
  tooltips.html
  url-filter.lua
  qbld.mak              # the real makefile; the site's own qbld.mak only includes it
  tools/qlv             # broken-link check
```

- `settings.scss` is new. It declares the default value of every per-site setting; sps-622 has no `!default` variables today.
- `chrome.scss` is sps-622's `styles/site.scss` renamed. It holds shared rules (sidebar, tooltips, mermaid, code output), with its hard-coded sidebar-title values moved to `settings.scss`. After the rename, `site.scss` always means the site's own file.
- Nobody edits a site's `_extensions/` by hand; the next update overwrites it.
- `quarto add` copies every file in the extension folder, and running it again refreshes them (tested 2026-12-30, including a makefile reached through `include`).

- Each site uses `format: notebook-html` and runs `quarto add celsasser/quarto-notebook` once. `quarto update` pulls changes. The files are vendored into `_extensions/` and committed, so there is no submodule state to manage on each machine.
- `_extension.yml` carries the shared HTML options: `theme`, `include-after-body: tooltips.html`, `link-external-newwindow: true`, `link-external-icon`, `embed-resources: false`, and `quarto-required: ">=1.9"`.
- **Per-site settings** live in `styles/site.scss` in each repo, as Sass `scss:defaults` overrides of the `!default` variables in the extension's `settings.scss`. The starter (or the `theme` command, for existing sites) writes the file once; after that, edit it directly:
  - `$sidebar-title-color` (plus any other sidebar-title properties that differ). The title text itself stays in `_quarto.yml`.
  - `$highlight-color`, defaulting to the muted yellow `#fff8e5`.
- Do not name any layer after a Bootstrap partial (`utilities`, `helpers`, `variables`, `mixins`, ...). Bootstrap's `@import` will pick it up and the build fails.
- **Theme lists merge** (tested 2026-12-29, Quarto 1.9.38). A site that sets `theme: [styles/site.scss]` under `notebook-html` keeps `cosmo` and the extension's layers, and its `scss:defaults` override the extension's `!default` variables. Sites list only their own file.

### Script: `bin/notebooks`

A Python CLI in this repo (ruamel.yaml for comment-preserving `_quarto.yml` edits). The site registry (name, path, remote) lives in `~/Develop/machine/etc/notebooks.toml`, because this repo will be public. Every subcommand defaults to a dry run that prints a diff; `--apply` writes the changes.

| Subcommand | Does |
|---|---|
| `new` | Creates a site: copies `starter/`, fills in the title, runs `quarto add` |
| `update` | Runs `quarto update` for the extension in one site or all of them. Never touches files the site owns |
| `audit` | Per repo: Quarto version, extension version, git size, dirty or unpushed state, engines, `target=` count, freeze setting, entries missing from `.gitignore`, `.class` names used in `.qmd` that the extension does not define |
| `links` | Strips the `{target=...}` attribute block after `](...)` links: `target=_blank`, `target="_blank"`, `rel="noopener"` variants, and the `target=_begin` typo. Refuses blocks that contain other attributes and lists them for hand edits |
| `freeze` | Sets `execute: freeze: auto` in `_quarto.yml` |
| `theme` | `quarto add` the extension, switches to `format: notebook-html`, removes `css: styles.css` and keys now owned by the extension, writes `styles/site.scss` seeded with the repo's current sidebar-title values, replaces `qbld.mak` with the one-line include, and `git rm`s `styles.css` and any local `tooltips.html` or `url-filter.lua` |
| `compare` | Compiles the repo's old `styles.css` and the new extension + `site.scss` with Quarto's bundled dart-sass, then reports per-selector property differences (the check used for sps-622) |
| `history` | Runs the history rewrite below for one repo, gated on a clean, pushed, backed-up repo |

### Style merge (the one judgment step)

For each repo, `audit` lists the classes its `.qmd` files use that the extension does not define. For each one:

- If it's generic, add it to the extension; usually that's one map entry in `$callouts`.
- If it's site-specific, put it in that repo's `styles/site.scss`.

Then `compare` shows what will change visually, and you approve it.

### External links

- **Keep sps-622's `url-filter.lua`.** `link-external-newwindow` is not enough on its own. It runs in the browser and treats any link to the current host as internal. All the notebooks share `celsasser.github.io`, so links from one published notebook to another open in the same tab. About 200 body links are of this kind. The filter sets `target="_blank"` at render time for every Markdown `http(s)` link.
- With the filter in place, the hand-written attributes are redundant. Run `links` on a site only after it has the extension.
- The filter does not see raw HTML `<a>` tags; `link-external-newwindow` still covers those, so keep both.
- Neither one covers sidebar links in `_quarto.yml`. Those keep `target: _blank` by hand.
- Browsers apply `noopener` to `target="_blank"` by default, so the `rel` attributes are also redundant.
- **Pilot:** check whether `link-external-icon: true` and the CSS rule `a[target="_blank"]::after { content: " ↗" }` both draw an arrow. Keep one, matching what sps-622 shows today.

### Freeze

- Add `freeze: auto`. The first full render executes everything and needs each repo's environment working (R repos need their packages; mixed R + Python repos go through knitr + reticulate).
- Commit `_freeze/`; CI depends on it. In sps-622 it is 73 MB, so it still adds some repo growth, though far less than the 270 MB `docs/` did.
- Freeze applies only to full site renders. `quarto render <file>` always executes, so `qbld.mak mods` re-executes every file it rebuilds and updates its `_freeze/` entry.
- Quarto decides whether a frozen result is current by hashing the whole `.qmd`. Any edit to a page with code, even a typo fix, needs a local render before the push.
- **math** sets `freeze: false # Always re-execute everything` on purpose. It has to switch to `auto`, because the workflow cannot execute code.

### History rewrite

Keep the `.qmd` source history and drop the build output from past commits. Since `docs/` is no longer committed, this is a one-time job per site.

1. Preconditions: standardization is merged to `main`, the site publishes from the workflow, the tree is clean, and everything is pushed.
2. Back up with `git clone --mirror <remote> ~/Develop/backup/<repo>.git`.
3. Run `git filter-repo --analyze` and review the largest paths and blobs. Add any other bloat paths (for example old PDFs or data) to the strip list.
4. Copy the current `_freeze/` aside. Run `git filter-repo --invert-paths --path docs --path _freeze [--path ...]`. Restore `_freeze/` and commit `chore(build): re-add freeze results`.
5. Re-add `origin` (filter-repo removes it), then `git push --force origin main`. Recreate `working` from `main` and force-push it.
6. Run `git reflog expire --expire=now --all && git gc --prune=now --aggressive`, then compare sizes before and after.
7. **Other machines must re-clone. Do not pull.** GitHub's reported repo size shrinks only after its own garbage collection.

Install `git-filter-repo` from conda-forge.

### Versioning (open task)

Give every site a version where it doesn't have one, then decide how versions get bumped. Details to be settled at rollout time.

- **Today (2026-12-10):** six repos have `version:` in `_variables.yml` (sps-622, jrn-tech, language, llms, math, ucsd-appdsp). Five do not: sps-602, sps-606, sps-607, sps-624, ucsd-sigsys.
- **Model:** sps-622, which works well enough. `_variables.yml` holds `version: 1.17`, `index.qmd`'s title shows `v{{< var version >}}`, and each milestone gets a `Bump version (vX.Y)` commit before the `Working (vX.Y) -> main` PR. A footer line (`footer: "v{{< var version >}}"`) is already in `_quarto.yml`, commented out.
- **Options to weigh:**
  - How the build hash (short commit SHA) reaches the page. The workflow knows the commit it is building, so it can pass the hash to the render. A local build has to show something else, such as `dev`.
  - When to bump the version. Today a bump goes with each milestone PR; work done directly on `main` has no such moment.
  - Once all sites are standardized, a workflow that bumps the minor or major version automatically, e.g. a `notebooks version --minor|--major` subcommand.
- **Footer:** it was commented out because a version change needs a full build to reach every page. The workflow always does a full build, so the footer can come back and is a natural place for the version and hash.

### New-site starter

Files a new site gets once and then owns:

- `_quarto.yml`: title, sidebar skeleton, `freeze: auto`, `format: notebook-html`
- `_variables.yml`: `version: 0.1`
- `.gitignore`: the eleven existing files are near copies of one R template plus Quarto and Python entries. Merge them into one and add `/docs/`.
- `.github/workflows/publish.yml`: see [Build workflow](#build-workflow)
- `favicon.png` (root) and `images/logo.png`: generic placeholders to replace
- `index.qmd` with the version in its title
- `styles/site.scss`: the per-site settings, ready to fill in
- `qbld.mak`: one line that includes the extension's makefile

`notebooks new <path> --title ...` delivers it: it copies `starter/`, fills in the title, and runs `quarto add`. It is a one-time step, not an update agent; `notebooks update` handles updates.

Quarto's own commands do not fit:

- `quarto create project website` makes a bare site. It has no hook for our own files.
- `quarto use template` skips dotfiles by default, including `.gitignore`, and would copy this repo's `plan/` and `bin/` unless they are listed in `.quartoignore`.

### Build workflow

A GitHub workflow in each site renders and publishes when `main` changes, whether by a direct commit or a merged PR. Branches do not publish.

- **Routine:** edit, render locally (`make -f qbld.mak mods`), commit the page with its `_freeze/` changes, push.
- **CI needs only Quarto.** If a page with code was not rendered locally, CI tries to execute it and fails. A failed build leaves the live site as it was.
- **Keep `publish.yml` thin.** GitHub requires it in `.github/workflows/`, so the extension cannot carry it. It should install Quarto, run `make -f qbld.mak site`, and deploy; the build logic stays in the extension's `qbld.mak`, which updates can reach.
- Pin the Quarto version so CI matches the local machines.
- A new push cancels a build still in progress.
- **Switching a site over, in this order**, so it never goes down:
  1. Commit a current `_freeze/`.
  2. Change the repo's Pages source from the `docs/` folder to GitHub Actions.
  3. Push the workflow and confirm that the published site is right.
  4. Add `/docs/` to `.gitignore` and run `git rm -r --cached docs`.
- **Fresh clones have no `docs/`.** Run `make -f qbld.mak site` first, which uses the frozen results. Running `mods` first would execute every page.

Cost (checked 2026-12-30): expected to be zero.

- Private repos get a monthly allowance: $12 on Free, $18 on Pro. A Linux runner costs $0.006 per minute, so Pro covers about 3,000 minutes, or 300 ten-minute builds. Public repos are free.
- Use Linux runners; macOS costs about ten times as much.
- Uploaded sites count toward artifact storage (500 MB on Free, 1 GB on Pro) until they expire. Keep them for one day.

### Quarto tools

In `~/Develop/machine/bin` today:

| Tool | Does | Decision |
|---|---|---|
| `qbld` | Build script with clean, scrub and modified-only options | Retire; `qbld.mak` replaced it |
| `qbld.mak` | Makefile build, copied into every site | Move into the extension. The eleven copies exist in five different versions |
| `qclean`, `qscrub` | Remove intermediate files, or all build output | Retire; `qbld.mak` has `clean` and `scrub` targets |
| `qlv` | Finds broken local links in a rendered site | Move into the extension |
| `pyenvaudit` | Audits Python environments, reads `.qmd` among others | Leave in `machine`; it is not Quarto-specific |

- Each site keeps a one-line `qbld.mak` that includes the extension's, so `make -f qbld.mak site` works as it does today. Updates reach every machine through the site's own git repo.
- Sites install from GitHub, so the include line points at `_extensions/celsasser/notebook/qbld.mak`. Installing from a local clone puts it in `_extensions/notebook/` instead, which matters when testing unpublished changes.
- The `help` target greps `$(MAKEFILE_LIST)`, which now holds two files. It needs `grep -h`.
- Add a target to `qbld.mak` that runs `qlv`.
- `qbld.mak` release mode watches `styles.css`, which goes away. It should watch `styles/` and `_extensions/`.

### sps-605 retirement (open task)

sps-605 is retired. Its content was dispersed to sps-606 and math, and its GitHub repo and published site are gone. The local copy stays only as a reference in case we find gaps.

- **Links to retarget:** these still point at `celsasser.github.io/sps-605-notes`, which returns 404:
  - sps-622: `_quarto.yml` (sidebar), `_variables.yml`, `glossary.qmd` (two), `math.qmd`
  - ucsd-appdsp: `references.qmd`, `statistics.qmd`
  - ucsd-sigsys: `precalc.qmd`
  - language: `_variables.yml`, `shell.qmd`
  - jrn-tech, llms, math: `_variables.yml`
- **math:** `docs/search.json` still lists the deleted `linear-algebra.html` until the next full site render.

## Execution Order

1. **Prereqs:** check `quarto --version` on every machine. Install git-filter-repo. Write `notebooks` with `audit` and run it.
2. **Build the extension** from sps-622. Review what `plan/` and its git history reveal (private repo names, local paths), then make `celsasser/quarto-notebook` public.
3. **Pilot on sps-622:** switch to the extension. `compare` should show no differences, and the site should look identical. Settle the link-icon question.
4. **Pilot on jrn-tech** (smallest repo, no code): run the full pipeline end to end, including the workflow and `history`. Then switch sps-622 to the workflow, which tests frozen results in CI and gives a real build time.
5. **Roll out to the other nine, one at a time, on `working`:**
   - `audit`, style merge, `theme`, `compare`
   - `links`, `freeze`
   - add `version:` to `_variables.yml` if missing (see [Versioning](#versioning-open-task))
   - full render, spot check, commit
   - PR, squash-merge to `main`
   - switch to the workflow (see [Build workflow](#build-workflow))
6. **History:** run `history` on each repo after its merge, then re-clone on the other machines.

## Verification

- **Styles:** `compare` shows only approved differences. Spot-check one page per callout family: callouts, panels, `see-more`, highlights, `.shouting` (checks the image path).
- **Links:** in the rendered `docs/`, every external Markdown link has `target="_blank"` and no internal link has it. On the published site, a link to another notebook opens in a new tab. `grep -r 'target=' --include='*.qmd'` returns nothing.
- **Self-contained:** a fresh clone of a site, on a machine without this repo, renders and runs `qbld.mak`.
- **Tooltips:** a `data-tip` element shows its tooltip in every site.
- **Workflow:** a push to `main` updates the published site, CI executes no code, and `git ls-files docs` returns nothing.
- **Freeze:** a second full render executes no code and finishes quickly. `_freeze/` is committed.
- **History:** `git count-objects -vH` shows the reduction, a fresh clone renders, and the GitHub Pages site loads after the force-push.
