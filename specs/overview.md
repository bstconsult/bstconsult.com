# Overview

## Goal

Maintain the public website of BST Consult, served at
`https://bstconsult.com/`. The site is a single static page that presents
the company, its services and its contact details, published in English,
Bulgarian and German (`i18n.md`).

## Scope

In scope:

- the page source and the few static files served next to it
- building the web root from the sources and checking it (`make check`)
- the procedure that puts a version on the live site (see `deploy.md`)

Out of scope:

- the web server, its configuration, TLS, DNS and the host itself. That
  work is tracked in the host's own operations notes, not in this
  repository. This repository is public; it does not describe the host
  beyond what a deploy needs.

## Repository layout

```
src/page.html       the page template: markup, styles and scripts
i18n/               the text of the page, one file per language
robots.txt          crawler rules
sitemap.xml         sitemap
assets/             favicon.ico, logo-icon.png, and invader.png
                    (source image of a sprite embedded in the page)
scripts/            build_site.py - builds the pages for `make build`
                    lint_site.py - the checks behind `make lint`
tests/              test_site.py - the tests behind `make test`
                    boot_harness.js - runs a page's head script in node
specs/ todo/ session/   project documentation (see ../AGENTS.md)
dist/               build output, not committed
```

`make build` assembles `dist/`, which mirrors the live web root. Only the
contents of `dist/` are ever deployed. See `site.md` for the mapping.

## Decisions

- This repository is the source of truth for the site. It was created on
  2026-12-08 by cloning the earlier site repository with its full history
  (47 commits, tags `v1.0.0` .. `v1.10.3`), so the record of every released
  version is kept. Reason: the earlier copy lived as a nested repository
  inside the host operations notes, had no remote and no build or check
  targets.
- The sources stayed in the repository root across the import. Reason:
  it kept `git log` and `git blame` continuous. `dist/` is what separates
  site files from project files.
- On 2026-12-08 the page moved from `index.html` to `src/page.html`.
  Reason: it became a template for the language versions and is no
  longer a page a browser can open. `git log --follow src/page.html`
  shows its history.
- The build and the checks use only the Python standard library (3.11 or
  newer, for `tomllib`) plus `node` and `tidy`. Reason: the site has no
  package manifest, and a static page does not justify one. A template
  engine was not added for the same reason: the build is a placeholder
  substitution of about 200 lines.

## Versioning and commits

- The site carries a semantic version `vMAJOR.MINOR.PATCH`. The version
  is not printed on the page; it is recorded as a git tag on the commit
  that changes the site.
- A commit that changes what visitors receive bumps the version. Changes
  to project files only (specs, tests, Makefile, notes) do not.
- History up to `v1.13.3` uses subjects of the form `vX.Y.Z: description`.
  From 2026-12-08 on, commits use Conventional Commits, for example
  `feat(site): add case studies section`, and the version lives in the tag.
- Versions `v1.11.0` .. `v1.13.3` were released without tags; tagging them
  is an open item in `todo/todo.md`.

## Security note

- The repository is public. Keep credentials, account names, server paths
  and unfixed host weaknesses out of every file and commit message.
- `.gitignore` excludes `.env`, `.env.*`, `*.pem` and `*.key`. Run
  `gitleaks git .` before pushing.
