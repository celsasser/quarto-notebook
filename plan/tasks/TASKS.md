# Milestone v0.3
The other nine sites, one at a time. Each goes through every step in `SPEC.md` › Steps per site, and is finished before the next one starts.

A site is done when `bin/notebooks audit <site>` shows no `docs` in git, `freeze: auto` and no `target=` on web links, and its published pages show the shared look, the build hash and their real dates.

## [x] refactor(llms): Convert, publish and rewrite

### Details
- It has no styles of its own to settle, so it goes first.
- Three `.afphoto` originals, already shrunk to 17 MB. Pass each to `history` with `--latest`.

### Test
1. Run `bin/notebooks audit llms`: expect the site to be done as described above.
2. Open the published introduction page: expect the four boxes with a header bar and `v1.0` in the sidebar.

## [ ] refactor(language): Convert, publish and rewrite

### Details
- `lint.lua` is its own filter and stays in the site.
- Its highlights change from light blue to the shared yellow.
- `rust-in.qmd` has a broken Wikipedia link.
- The repository becomes private. Check that its site still publishes.

### Test
1. Run `bin/notebooks audit language`: expect the site to be done as described above.
2. Render `latex.qmd`: expect the same lint warnings as before.

## [ ] refactor(ucsd-sigsys): Convert, publish and rewrite

### Details
- GitHub has an old branch, `copilot/sub-pr-14`, that keeps the old history alive. Delete it with the command `history` prints.
- `b-course.qmd` and `graphs.qmd` set their own format, so `theme` changes them and their code runs again.

### Test
1. Run `bin/notebooks audit ucsd-sigsys`: expect the site to be done as described above.

## [ ] refactor(ucsd-appdsp): Convert, publish and rewrite

### Details
- The version is `0.10`.
- `glossary.qmd` has two broken Wikipedia links.

### Test
1. Run `bin/notebooks audit ucsd-appdsp`: expect the site to be done as described above.
2. Open a page with a link to a PDF in `reference/`: expect it to open in its own tab.

## [ ] refactor(math): Convert, publish and rewrite

### Details
- `proof1` becomes `proof-ce` on 31 pages, and proofs change from cream to gray, like theorems.
- It sets `freeze: false` on purpose and has to change to `auto`. The first full render runs all of its code, in Python and R.
- It does not set `page-layout`, so its pages become wider.

### Test
1. Run `bin/notebooks audit math`: expect the site to be done as described above.
2. Open three pages with proofs: expect one look for all of them.

## [ ] refactor(sps-624): Convert, publish and rewrite

### Details
- R only. It has no version and does not set `page-layout`.
- `rg-nlinear.qmd` overrides the site's `toc-expand` and has to keep doing so.

### Test
1. Run `bin/notebooks audit sps-624`: expect the site to be done as described above.

## [ ] refactor(sps-607): Convert, publish and rewrite

### Details
- R only. It has no version and does not set `page-layout`.
- It has two stashes. `history` refuses until they are applied or dropped.

### Test
1. Run `bin/notebooks audit sps-607`: expect the site to be done as described above.

## [ ] refactor(sps-606): Convert, publish and rewrite

### Details
- 387 hand-written link attributes, the most of any site.
- R and Python. It has no version and does not set `page-layout`.
- `glossary.qmd` has a broken Wikipedia link.

### Test
1. Run `bin/notebooks audit sps-606`: expect the site to be done as described above.

## [ ] refactor(sps-602): Convert, publish and rewrite

### Details
- It has no version and does not set `page-layout`.
- It has one stash. `history` refuses until it is applied or dropped.

### Test
1. Run `bin/notebooks audit sps-602`: expect the site to be done as described above.

## [ ] fix(links): Repair broken links and restore two figures
Every site but sps-624 has broken local links: ucsd-appdsp 64, ucsd-sigsys 34, sps-602 8, sps-607 5, math 3, language 3, sps-606 2. Fix each site's while converting it.

### Details
- `make -f qbld.mak links` lists them after a render. Most point at a heading whose name differs, often only in capitals.
- math, ucsd-appdsp and sps-606 each lack two figures, the residual histograms and the R² scatterplots. sps-622 has both, as `images/acc-01.png` and `images/acc-02.png`. Copy them in under the names each page uses: `error-00.png` and `error-01.png`, or `accuracy-rmse-residuals.png` and `accuracy-r-squared-fit.png` in sps-606.
- ucsd-appdsp also lacks `images/dconv-fig-3-6.png`. Its original has not been found.

### Test
1. In each site, run `make -f qbld.mak links` after a full render: expect no broken links and exit code 0.

## [~] refactor(styles): Settle the list of styles
Give every style that a page uses one home: the extension, or its own site. Extension 0.3.0 has the shared ones. Rename the rest while converting each site, before `theme`.

### Details
Added to the extension: `algorithm`, `analysis`, `dialogue`, `dive`, `enlighten`, `failure`, `gossip`, `image-border`, `interpretation`, `quote`, `tldr`. The handwriting font of `oracle` and `dialogue` is embedded, because it was only installed on one machine.

| Old name | New name | Sites |
|---|---|---|
| `brat` | `dialogue` | sps-602, sps-624 |
| `generic-code-block`, `genericCode` | `generic-code` | sps-602, sps-622 |
| `h-hi`, `h-md`, `h-lo` | `hl-blue`, `hl-green`, `hl-yellow` | ucsd-appdsp |
| `highlight-h5`, `highlight-r` | `highlight` | ucsd-appdsp, sps-606 |
| `hl-default-l`, `hl-default-d` | `hl-default` | language |
| `outline-image` | `image-border` | ucsd-appdsp |
| `panel-h2` to `panel-h6` | `panel-hd` | math, ucsd-appdsp, ucsd-sigsys |
| `proof1` | `proof-ce` | math |
| `reminder` | `note` with `data-label="Reminder 💡"` | language |
| `see-more-nude` | `see-more` | sps-606 |
| `subsection`, `u-subheading` | `subheading` | ucsd-appdsp, language |

Staying in their own site: `centerH-700w` and `important` (ucsd-appdsp), `rounded-28pt` (language), `table-250px` and `table-500px` (math).

### Test
1. Open the example site's callouts page: expect a box for every name added above.
2. Open it on a machine without the font installed: expect `.oracle` and `.dialogue` in handwriting.
3. Search the pages of every converted site for an old name: expect no results.

## [ ] fix(links): Repair four Wikipedia links
The `{target=_blank}` block sits inside the link's address, before the closing `)`, so the link opens a page that does not exist. Delete the block. `links` cannot do it, because it looks for a block after the link.

- sps-606, `glossary.qmd`: `Moment_(mathematics)`
- ucsd-appdsp, `glossary.qmd`: `Flip-flop_(electronics)` and `Normalized_frequency_(signal_processing)`
- language, `rust-in.qmd`: `Function_(computer_programming)`

### Test
1. Click each link after its site is rendered: expect the Wikipedia article.
