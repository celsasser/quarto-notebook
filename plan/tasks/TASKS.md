# Milestone v0.2
The CLI's conversion commands and the publishing workflow, proven on jrn-tech and sps-622. See `SPEC.md` › CLI and `SPEC.md` › Publishing.

## [x] feat(cli): Create the `notebooks` command
A Python CLI that reads the site registry and runs a subcommand on one site or all of them. It prints a diff by default and writes only with `--apply`.

### Details
- The registry is `~/Develop/machine/etc/notebooks.toml`. `--registry` overrides it, which the tests rely on.
- `--apply` refuses a site with uncommitted changes, so every conversion can be undone with git.

### Test
1. Run `bin/notebooks list`: expect the eleven sites with their paths.
2. Run `bin/notebooks freeze jrn-tech` twice: expect the same diff both times and no change in the site's `git status`.
3. With an uncommitted change in a site, run any subcommand with `--apply`: expect a refusal that names the site.

## [x] feat(cli): Add `audit`
Report what stands between a site and the shared setup. See `SPEC.md` › CLI for the list.

### Details
Class names come from the compiled extension, not from its source, because loops generate most of them.

### Test
1. Run `bin/notebooks audit sps-622`: expect no undefined classes that the site used the extension for, no `target=` attributes and `freeze: auto`.
2. Run `bin/notebooks audit jrn-tech`: expect 71 `target=` attributes and no freeze setting before its conversion.

## [x] feat(cli): Add `theme`, `freeze` and `links`
The three commands that edit a site. See `SPEC.md` › CLI.

### Details
- Comments and quoting in `_quarto.yml` have to survive.
- A page that sets `format: html` in its own front matter skips the extension without a warning. `theme` has to change it to `notebook-html`.
- `links` leaves a block that holds any attribute besides `target` and `rel`, and lists it.
- `links` also covers links in `_variables.yml`, but not sidebar entries in `_quarto.yml`.

### Test
1. Run the test suite: expect all green.
2. Run `bin/notebooks theme jrn-tech` before its conversion: expect a diff that touches `_quarto.yml`, `styles.css`, `styles/site.scss` and `qbld.mak`, and nothing else in `_quarto.yml` than the format block.

## [x] feat(cli): Add `compare`
Show, selector by selector, what the extension changes in a site's look.

### Test
1. Run `bin/notebooks compare jrn-tech` before its conversion: expect a list of selectors with the old and new value of each property that differs.

## [x] feat(cli): Add `publish` and `untrack`
`publish` adds the workflow and the version footer. `untrack` takes `docs/` out of git once the workflow is live.

### Test
1. Run `bin/notebooks untrack` on a site whose Pages source is still the `docs/` folder: expect a refusal.

## [x] feat(cli): Add `update` and `history`
`update` refreshes the extension in one site or all. `history` runs the rewrite in `SPEC.md` › History rewrite.

### Details
`history` never pushes. It works in a fresh clone and prints the force-push commands for the owner to run.

### Test
1. Run `bin/notebooks update sps-622`: expect "up to date" or a version change, and no change to files the site owns.
2. Run `bin/notebooks history` on a site that still tracks `docs/`: expect a refusal.

## [~] feat(extension): Add the publishing workflow
A thin `publish.yml` that installs Quarto, runs `make -f qbld.mak site` and deploys to GitHub Pages. See `SPEC.md` › Workflow.

### Details
Quarto cannot build a page that has code and no current frozen result without Python or R. That failure is wanted; do not install either.

### Test
1. Push to `main` in a site that uses it: expect the published page to show the short hash of that commit in the sidebar footer.
2. Render locally: expect `dev` in place of the hash.

## [x] feat(styles): Name a callout's type beside a custom title
jrn-tech and llms show the type of a callout, such as "Explanation", in small print on the right. Move that into the extension.

### Details
Show it only with a custom title. Beside a default title it would repeat the same word.

### Test
1. Open the example site's callouts page: expect "Definition" at the right of "Eigenvector", "Background" at the right of "Sine Waves", and nothing at the right of a default title.

## [~] refactor(jrn-tech): Convert, publish and rewrite
Take jrn-tech through every step in `SPEC.md` › Steps per site.

### Details
The two `.afphoto` logos stay in git, already shrunk. Pass each to `history` with `--latest`, or the old versions stay in the history.

### Test
1. Run `bin/notebooks audit jrn-tech`: expect nothing left to do.
2. Open the published site: expect the shared look and a build hash in the footer.
3. Compare the size of a fresh clone with the 51 MB it had before: expect a clear reduction.

## [ ] feat(sps-622): Publish through the workflow
Switch sps-622 from its committed `docs/` to the workflow.

### Test
1. Push to `main`: expect the workflow to finish without executing code. Note the build time in `SPEC.md` › Workflow.
2. Run `git ls-files docs`: expect no output.
