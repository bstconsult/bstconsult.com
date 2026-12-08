# Standard targets for every project under AI/ (see ../AGENTS.md).

.DEFAULT_GOAL := help

DIST   ?= dist
PORT   ?= 8080
PYTHON ?= python3

.PHONY: help build test lint check run clean

help: ## list the targets
	@grep -E '^[a-zA-Z_-]+:.*## ' $(MAKEFILE_LIST) | awk 'BEGIN {FS = ":.*## "}; {printf "  %-8s %s\n", $$1, $$2}'

build: ## build every language version and the web root in dist/ (specs/site.md)
	@rm -rf $(DIST)
	@mkdir -p $(DIST)/assets
	@$(PYTHON) -B scripts/build_site.py $(DIST)
	@cp -p robots.txt sitemap.xml $(DIST)/
	@cp -p assets/favicon.ico $(DIST)/favicon.ico
	@cp -p assets/logo-icon.png $(DIST)/assets/logo-icon.png
	@echo "built $(DIST)/"

test: build ## run all tests against dist/
	DIST=$(DIST) $(PYTHON) -B -m unittest discover -s tests -v

lint: ## formatting check and static analysis of the site sources
	$(PYTHON) -B scripts/lint_site.py

check: lint test ## lint and test; must pass before a commit

run: build ## build and serve dist/ on http://127.0.0.1:$(PORT)
	$(PYTHON) -m http.server $(PORT) --bind 127.0.0.1 --directory $(DIST)

clean: ## remove build output
	rm -rf $(DIST)
