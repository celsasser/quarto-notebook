# Task List Guidelines

## Files
All task files live in `plan/tasks/`. Keeping them in one folder means a filename reference written today still resolves after the milestone is archived.

- `TASKS.md`: the active milestone. There is only ever one.
- `TASKS-v<major>.<minor>.md`: an archived milestone, for example `TASKS-v0.1.md`.
- `BACKLOG.md`: upcoming milestones, then tickets not yet assigned to one.
- `GUIDE.md`: this file. It holds the protocol, the ticket format and the `Milestone Baseline`.

## Protocol
This is our ticket system. Protocol is as follows:

1. Archive the previous milestone: cut each ticket's `Details`, then rename `TASKS.md` to `TASKS-v<major>.<minor>.md`.
2. Create a new `TASKS.md` with the H1 `# Milestone v<major>.<minor>`, named after the version you are targeting. For example, `# Milestone v0.2`. If `BACKLOG.md` already has a section for that milestone, cut it from there.
3. Update `version` in `_extensions/notebook/_extension.yml` to `<major>.<minor>.0` (for example `0.2.0` for the v0.2 milestone). Raise the last number (`0.2.1`) for each later merge that changes the extension, because `notebooks update` skips a site that already has the published version.
4. Create your task list and get busy. When all tasks are completed continue to 5.
5. Run `/milestone-test` (a personal skill in `~/.claude/skills/`, not in this repository), then `/code-review`, handing the review the test report.
6. Put up a PR from `working` to `main`, squash merge it, pull it down and create a new `working` branch from `main`.
7. Go to step 1.

## Ticket Format
A ticket is a work order, not a notebook. Anything that is not needed to *do the work* belongs in a support document, not here.

**Assume the reader is an engineer.** They know why eleven copies of one stylesheet are a problem. Explaining it is noise, and noise buries the work. If something genuinely needs explaining, they can ask.

### Structure
The H1 is the milestone (`# Milestone v0.1`) in `TASKS.md` and its archives. `BACKLOG.md` has one H1 per upcoming milestone, followed by `# Backlog` for everything unassigned. Tickets are H2 in every file, so a ticket moves between files by cut and paste, unchanged.

```markdown
# Milestone v0.1

## [ ] fix(links): Draw one arrow after an external link
External links show two arrows: one from `link-external-icon` and one from the stylesheet.

### Details
...

### Test
1. ...
```

1. Each ticket is an H2 heading: `## [<status>] <type>(<scope>): <short description>`.
   - Status is `[ ]` open, `[~]` in progress, `[x]` done, `[-]` not doing.
   - Type follows conventional commits: `feat`, `fix`, `refactor`, `perf`, `test`, `docs`, `chore`.
   - Scope is optional; omit the parentheses when there is none. Use the part of the project the ticket is about (`extension`, `styles`, `tooltips`, `links`, `freeze`, `history`, `cli`), or the site when it concerns only one (`sps-622`, `math`).
2. Then a brief description using simple, clear, unambiguous language. For a feature, what needs to be done; if it derives from `SPEC.md`, name the section (for example `SPEC.md` › External links). For a fix, what the problem is. Details go in the `Details` section.
3. Everything else belongs under one of the four H3 subheadings listed below.

### The subheadings
All subheadings are optional, but those that are used must keep the order below.

- `### Details`: what a reader needs to do the work and cannot get from the code at the references cited. Facts, constraints, traps. The test: *would someone starting this task get it wrong without this?* If not, cut it.

   Disqualified, because it bloats tickets:

   - **Provenance**: "found by the v0.2 pre-PR review". Git knows.
   - **Evolution**: "this was invisible until the second site was converted". History, not work.
   - **Restating the description** at greater length.
   - **Explaining engineering basics**, or arguing that the bug is a bug.
   - **Bugs surfaced along the way**: create another ticket for each, with its own details and tests.

   Genuine design deliberation is support material: put it in `SPEC.md`, a `plan/DESIGN-*.md`, or a `plan/AUDIT-*.md` for research, and reference it. Prefer a deliberate reference over prose that grows here.

- `### Reproduce`: steps to reproduce a bug. **Observable, not internal**: a step whose expectation needs a debugger cannot be run by anyone else. Name what a user sees, or what lands on disk.

   ```markdown
   1. In a site that uses the extension, run `quarto preview`.
   2. Open a page with an external link in its body text.
   3. Notice two arrows after the link.
   ```

- `### Resolution`: terse. Cite the PR rather than a commit on the working branch, which the squash merge discards. Follow-up tickets may be listed.

- `### Test`: for `/milestone-test`, run when the milestone is complete. One step per line, command or action first, expectation after. State the expectation every time: a step without one cannot fail, so it cannot pass either. Write against what a user can observe, not internals. If the change was meant to alter output, say what should differ, or the run compares against `main` and a correct change looks like a failure. Keep them short; this is not a second home for Resolution prose.

### On completion
`Details` has served its purpose once the work is done. Cut it when archiving and keep the description and `Resolution`. Anything worth preserving beyond that was support material to begin with.

### References
Reference documents by filename, not by link. If a filename is unique enough, write it as `<FILE-NAME>.ext`. If it isn't, give its path relative to the project root. Don't deep link with `[<FILE-NAME>.ext](<PATH>)`.

## Milestone Baseline
Part 1 of `/milestone-test`. Runs at the end of every milestone, before the milestone's own `### Test` steps. Every command runs from the project root.

1. `cd example && rm -rf _extensions docs .quarto && quarto add .. --no-prompt`: expect "Extension installation complete".
2. `make -f qbld.mak site`: expect "Output created: docs/index.html" and no line containing `WARN` or `ERROR`.
3. `make -f qbld.mak links`: expect no broken links and exit code 0.
4. `grep -c 'img-fluid{' docs/site_libs/bootstrap/bootstrap-*.min.css`: expect 1 or more. Zero means that a style layer has the same name as a Bootstrap partial and replaced it.
5. Open every page in the sidebar: expect each box, highlight and diagram to match the class name written in it.
6. On the links page, hover over "convolution": expect a dark tooltip.
7. Look at the bottom of the sidebar: expect the version followed by `(dev)`, and no scrollbar in the sidebar unless the menu is taller than the window.
8. `cd cli && python3 -m unittest`: expect all green. The history test is skipped unless `git-filter-repo` is installed. Report the test count; a drop is as much a finding as a failure.
9. `bin/notebooks audit all`: expect a report for every site and no errors.
