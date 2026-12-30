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

## [ ] fix(sps-622): Repair nine broken links
They predate the extension. `make -f qbld.mak links` lists them. Most point at a heading that does not exist; `pca.qmd` uses an image that does not exist.

### Test
1. In sps-622, render the affected pages and run `make -f qbld.mak links`: expect no broken links and exit code 0.

## [ ] chore(cli): Remove the retired Quarto tools from `machine`
Delete `qbld`, `qbld.mak`, `qclean`, `qscrub` and `qlv` from `~/Develop/machine/bin` once every site uses the extension.
