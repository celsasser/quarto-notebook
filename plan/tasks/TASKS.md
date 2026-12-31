# Milestone v0.3
The other nine sites, one at a time. Each goes through every step in `SPEC.md` › Steps per site, and is finished before the next one starts.

A site is done when `bin/notebooks audit <site>` shows no `docs` in git, `freeze: auto` and no `target=` on web links, and its published pages show the shared look, the build hash and their real dates.

## [ ] refactor(llms): Convert, publish and rewrite

### Details
- It has no styles of its own to settle, so it goes first.
- `introduction.qmd` has four `panel-h3` boxes. Change them to `panel-hd` before the small panels are removed.
- The version is `0.10`, which only shows correctly in quotes. `publish` adds them.
- Three `.afphoto` originals (about 20 MB). Pass each to `history` with `--latest`.
- It has a branch rule, "defend main". Decide whether it goes before the first direct push.

### Test
1. Run `bin/notebooks audit llms`: expect the site to be done as described above.
2. Open the published introduction page: expect the four boxes with a header bar and `v0.10` in the sidebar.

## [ ] refactor(language): Convert, publish and rewrite

### Details
- `lint.lua` is its own filter and stays in the site.
- Six styles to settle: `hl-default-d`, `hl-default-l`, `quote`, `reminder`, `rounded-28pt`, `u-subheading`.
- `rust-in.qmd` has a broken Wikipedia link.
- It has a branch rule, "defend main". The repository is public.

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
- Nine styles to settle, several of them for images and layout: `centerH-700w`, `h-hi`, `h-lo`, `h-md`, `highlight-h5`, `image-border`, `important`, `outline-image`, `subsection`.
- The version is `0.10`.
- `glossary.qmd` has two broken Wikipedia links.

### Test
1. Run `bin/notebooks audit ucsd-appdsp`: expect the site to be done as described above.
2. Open a page with a link to a PDF in `reference/`: expect it to open in its own tab.

## [ ] refactor(math): Convert, publish and rewrite

### Details
- `enlighten` (34 pages) and `proof1` (31 pages) are used too widely to stay in the site. Settle both in the extension first.
- It sets `freeze: false` on purpose and has to change to `auto`. The first full render runs all of its code, in Python and R.
- It does not set `page-layout`, so its pages become wider.

### Test
1. Run `bin/notebooks audit math`: expect the site to be done as described above.
2. Open three pages with proofs: expect one look for all of them.

## [ ] refactor(sps-624): Convert, publish and rewrite

### Details
- Four styles to settle: `algorithm`, `analysis`, `brat`, `tldr`.
- R only. It has no version and does not set `page-layout`.
- `rg-nlinear.qmd` overrides the site's `toc-expand` and has to keep doing so.

### Test
1. Run `bin/notebooks audit sps-624`: expect the site to be done as described above.

## [ ] refactor(sps-607): Convert, publish and rewrite

### Details
- One style to settle: `failure`.
- R only. It has no version and does not set `page-layout`.
- It has two stashes. `history` refuses until they are applied or dropped.

### Test
1. Run `bin/notebooks audit sps-607`: expect the site to be done as described above.

## [ ] refactor(sps-606): Convert, publish and rewrite

### Details
- Four styles to settle: `analysis`, `dive`, `highlight-r`, `see-more-nude`.
- 387 hand-written link attributes, the most of any site.
- R and Python. It has no version and does not set `page-layout`.
- `glossary.qmd` has a broken Wikipedia link.

### Test
1. Run `bin/notebooks audit sps-606`: expect the site to be done as described above.

## [ ] refactor(sps-602): Convert, publish and rewrite

### Details
- Six styles to settle: `analysis`, `brat`, `dive`, `generic-code-block`, `gossip`, `interpretation`.
- It has no version and does not set `page-layout`.
- It has one stash. `history` refuses until it is applied or dropped.

### Test
1. Run `bin/notebooks audit sps-602`: expect the site to be done as described above.

## [ ] refactor(styles): Settle the list of callouts
Add the callouts that several sites need and remove the ones that nobody uses. Decide them as each site is converted, since its pages change then anyway.

### Details
Uses across all eleven sites, counted on 2026-12-30:

- **Remove `panel-h2` to `panel-h6`**: 20 uses, nearly all on the `styles.qmd` test pages of math, ucsd-appdsp and ucsd-sigsys. The only real pages are `introduction.qmd` in llms and `sp-audio.qmd` in math. `panel-hd` has 19 uses and looks the same as `panel-h5`, so it stays.
- **Merge math's `proof1` with `proof-ce`**: 103 uses against 4. Both names avoid a clash with Quarto's own `.proof`. They look different today, so pick one look.
- **Add**: `analysis` (23 uses, 3 sites), `dive` (16, 2 sites), `failure` (6, 2 sites), `brat` (4, 2 sites).
- **Decide**: `enlighten` (37, math), `interpretation` (8, sps-602), `gossip` (7, sps-602), `algorithm` (3, sps-624), `tldr` (2, sps-624), `quote` and `reminder` (1 each, language), `important` (1, ucsd-appdsp).
- **Keep the plurals** (`definitions`, `examples`). They differ from the singular only in title, but cost one line each.

### Test
1. For each site, compare its last `styles.css` with the published look: expect every callout its pages use to have a style.
2. Search every site's pages for a removed name: expect no results.

## [ ] fix(links): Repair four Wikipedia links
The `{target=_blank}` block sits inside the link's address, before the closing `)`, so the link opens a page that does not exist. Delete the block. `links` cannot do it, because it looks for a block after the link.

- sps-606, `glossary.qmd`: `Moment_(mathematics)`
- ucsd-appdsp, `glossary.qmd`: `Flip-flop_(electronics)` and `Normalized_frequency_(signal_processing)`
- language, `rust-in.qmd`: `Function_(computer_programming)`

### Test
1. Click each link after its site is rendered: expect the Wikipedia article.
