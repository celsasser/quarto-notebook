# A makefile replacement for the qbld script.
#
# Staleness is decided by comparing docs/<name>.html against <name>.qmd rather
# than by asking git what is modified. Committed-but-unrendered files rebuild
# correctly, and touched-but-unchanged files do not.
#
# Usage: make -f qbld.mak [MODE=debug|release] [target]
#
# MODE selects how aggressively shared inputs invalidate a document. In debug
# (the default) an html file depends only on its own qmd, so edits to config or
# styles rebuild nothing. In release it also depends on _quarto.yml,
# _variables.yml, styles/ and _extensions/, so a change to any of them rebuilds
# everything.
#
# Switching modes does not retroactively invalidate anything; staleness is still
# just timestamps. Run clean or scrub first when you want a guaranteed rebuild.
#
# Known gap: `mods` renders files individually, which leaves the sidebar and
# search index reflecting the previous build. Use `site` after adding, removing,
# or retitling a document.

MODE ?= debug

ifeq ($(filter $(MODE),debug release),)
$(error MODE must be debug or release, got '$(MODE)')
endif

QLV  := $(dir $(lastword $(MAKEFILE_LIST)))qlv
QMD  := $(wildcard *.qmd)
HTML := $(patsubst %.qmd,docs/%.html,$(QMD))

ifeq ($(MODE),release)
DEPS := $(shell find _quarto.yml _variables.yml styles _extensions -type f 2>/dev/null)
else
DEPS :=
endif

.PHONY: mods site dates links clean scrub help
.DEFAULT_GOAL := help

mods: $(HTML)          ## Build only what changed (honors MODE, default debug)

docs/%.html: %.qmd $(DEPS)
	quarto render $<

site:                 ## Full site build (refreshes nav + search index)
	quarto render

dates:                ## Date each page by its last commit (for a fresh clone)
	@git ls-files '*.qmd' | while read -r page; do \
	  touch -t "$$(git log -1 --date=format:%Y%m%d%H%M.%S --format=%cd -- "$$page")" "$$page"; \
	done

links:                ## Report broken local links in docs
	python3 $(QLV) docs

clean:                ## Remove rendered output
	-rm -rf docs *.quarto_ipynb

scrub: clean          ## Also drop Quarto's caches
	-rm -rf .quarto

help:                 ## Show this help
	@grep -hE '^[a-z-]+:.*##' $(MAKEFILE_LIST) | sed 's/:.*##/\t/'
