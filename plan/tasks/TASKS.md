# Milestone v0.1
The extension, an example site that exercises it, and sps-622 converted to it. See `SPEC.md` › Extension.

## [x] feat(extension): Create the `notebook-html` format
Package sps-622's styles, tooltips and link filter as a Quarto extension, laid out as in `SPEC.md` › Extension.

### Details
- `quarto add` and `quarto update` read the version from `_extension.yml`. Start at `0.1.0`.
- sps-622's `styles/site.scss` becomes `chrome.scss`.

### Test
1. In an empty Quarto website, run `quarto add <path to this repo> --no-prompt`: expect every file under `_extensions/notebook/` to be copied, including `tools/`.
2. Set `format: notebook-html` and render a page with an external link and a `data-tip` span: expect `target="_blank"` on the link and a call to `tippy("[data-tip]"` in the page.

## [x] feat(styles): Add per-site settings
Declare the sidebar-title properties and `$highlight-color` as `!default` variables in `settings.scss`. See `SPEC.md` › Per-site settings.

### Details
- The sidebar-title defaults are sps-622's current values.
- `$highlight-color` colors `.hl-default`. It defaults to yellow, but sps-622 uses green (`#d0f9e4`) today and has to set it.

### Test
1. In the example site, set `$sidebar-title-color: red;` under `scss:defaults` in `styles/site.scss` and render: expect a red sidebar title, with its font and shadow unchanged. Revert.

## [x] fix(styles): Supply the `.shouting` image from the extension
The stylesheet loads `images/shouting.png` from the site, and a site without that file fails to render. Embed the image in the stylesheet.

### Test
1. Confirm that `example/images/shouting.png` does not exist, then render the example site: expect the picture on the `.shouting` callout.

## [x] fix(links): Draw one arrow after an external link
Quarto's `link-external-icon` and the stylesheet's `a[target="_blank"]::after` rule draw two arrows on top of each other. Keep the stylesheet's.

### Test
1. Open the example site's links page: expect one arrow after each external link, the same for links to `celsasser.github.io` and to other hosts, and none after internal links.

## [x] feat(extension): Move shared page defaults into the extension
Every site repeats the same HTML options. Move the ones they agree on; a site's own value still wins.

### Details
- `grid` and `code-fold` differ between sites, so they stay in each `_quarto.yml`.
- The mermaid theme differs too, but `neutral` becomes the default for all of them.

### Test
1. Render the example site, which sets none of the shared options: expect a table of contents, a last-modified date and full page layout.
2. Open its code page: expect gray mermaid diagrams.
3. Set `toc: false` under `notebook-html` in its `_quarto.yml` and render: expect no table of contents. Revert.

## [x] feat(tools): Move `qbld.mak` and `qlv` into the extension
See `SPEC.md` › Build tools for the changes `qbld.mak` needs.

### Test
1. In the example site, run `make -f qbld.mak help`: expect one line per target, with no file names in front.
2. Run `make -f qbld.mak links` after a render: expect no broken links and exit code 0.
3. Add a link to `missing.html` to a page, render, and repeat: expect the page and link to be reported and a failure. Revert.
4. At least two seconds after a render, run `touch styles/site.scss`, then `make -n -f qbld.mak mods`: expect nothing to rebuild. Repeat with `MODE=release`: expect every page to be listed.

## [x] test(extension): Add an example site
A small site in `example/` that shows every callout, panel, highlight, annotation and utility class, plus links and tooltips. It has no code cells, so it renders with Quarto alone.

### Test
1. Compare the classes defined in `_extensions/notebook/styles/` with those used in `example/*.qmd`: expect every class an author types to be used. Classes that Quarto generates (`cell-output-*`, `sidebar`, `tippy-box`, ...) do not count.

## [x] docs: Define the milestone baseline and write the README
Replace "Not yet defined" in `GUIDE.md`, and explain in `README.md` how to install, configure and update the extension.

### Test
1. Follow the README in an empty Quarto website: expect a rendered page with the notebook styles.

## [x] refactor(sps-622): Convert the site to the extension
Replace the site's own styles, tooltips, filter and makefile with the extension. The site should look the same.

### Details
- The extension reaches `main` only with this milestone's PR. Until then, install it into `_extensions/celsasser/notebook/`, where `quarto add celsasser/quarto-notebook` will later put it.
- A full render is run by the owner, not by an agent (sps-622's `CLAUDE.md`).

### Test
1. In sps-622, compare the compiled CSS from before and after: expect no differences apart from the `.shouting` image path.
2. Run `make -f qbld.mak help`: expect the same targets as before, plus `links`.
3. After a full render, open `causality.html`: expect the `.shouting` picture, and one arrow after each external link.
4. Run `grep -L 'content="neutral"' $(grep -l mermaid-theme docs/*.html)`: expect no output. A page listed here did not use the extension.

## [x] fix(sps-622): Retarget links to sps-605
sps-605's site is gone. Point its links in the sidebar, the glossary and the math page at the math notebook, and drop the unused `_variables.yml` entry.

### Test
1. In sps-622, run `git grep sps-605-notes -- '*.qmd' '*.yml'`: expect no results.
2. Open each replacement link: expect the matching topic, not a 404.

## [x] fix(sps-622): Repair broken links
Eight links point at headings that were renamed or leave off `.qmd`, and `pca.qmd` shows a figure that was never added. They predate the extension.

### Test
1. In sps-622, run `make -f qbld.mak links`: expect no broken links and exit code 0.
