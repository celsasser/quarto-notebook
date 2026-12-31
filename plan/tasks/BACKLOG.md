# Milestone v0.3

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
1. Run `bin/notebooks audit all`: expect "undefined classes: none" for every site, apart from styles that were deliberately left in a site.
2. Search every site's pages for a removed name: expect no results.

## [ ] fix(links): Repair four Wikipedia links
The `{target=_blank}` block sits inside the link's address, before the closing `)`, so the link opens a page that does not exist. Delete the block. `links` cannot do it, because it looks for a block after the link.

- sps-606, `glossary.qmd`: `Moment_(mathematics)`
- ucsd-appdsp, `glossary.qmd`: `Flip-flop_(electronics)` and `Normalized_frequency_(signal_processing)`
- language, `rust-in.qmd`: `Function_(computer_programming)`

### Test
1. Click each link after its site is rendered: expect the Wikipedia article.

# Backlog
These may be picked up at any time. They should be moved to a milestone before they are actively worked on.

## [ ] feat(styles): Give mermaid diagrams their own grays
Replace the stock `neutral` theme with our own shades of gray, so that different kinds of element (nodes, clusters, decisions, notes) are easy to tell apart. Set it once in the extension.

### Details
- Mermaid accepts custom colors through `themeVariables`, but only on its `base` theme.
- Ten or so diagrams in sps-622 already set `themeVariables` for font size in an `init` line. They have to keep working.

### Test
1. Render the example site and open its code page: expect each kind of element in its own gray, with readable text.
2. Render `guide-workflow.qmd` in sps-622: expect the new grays at the same font size as before.

## [ ] chore(cli): Remove the retired Quarto tools from `machine`
Delete `qbld`, `qbld.mak`, `qclean`, `qscrub` and `qlv` from `~/Develop/machine/bin` once every site uses the extension.
