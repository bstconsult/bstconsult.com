# Todo

Markers: `- [ ]` not started, `- [~]` in progress, `- [x]` done.

## Project setup

- [x] import the site repository with its full history (specs/overview.md)
- [x] add the project scaffold: AGENTS.md, Makefile, specs, todo, session
- [x] add `make lint` and `make test` for the built web root (specs/site.md)
- [x] set `origin` to the GitHub repository
- [x] first push of `master` and the tags to `origin`
- [ ] tag the untagged releases `v1.11.0`, `v1.12.0`, `v1.13.0`,
      `v1.13.1`, `v1.13.2`, `v1.13.3` on their commits (specs/overview.md)
- [ ] install `gitleaks` as a pre-commit hook in this clone
- [ ] retire the earlier copy of the site repository so there is one
      source of truth (specs/overview.md)

## Site

- [x] write down the intended behaviour of the interactive parts of the
      page (specs/site.md, section Behaviour of the page)
- [x] rewrite the page on branch `redesign`: pixel field, etched
      wordmark, palette picker with wipe, tiled panes, combined with the
      invader, fortunes, bolt and glitch, typed text (specs/site.md)
- [ ] review the redesign in a browser (`make run`) and collect changes
- [x] make `terminal` (dark) the default palette, replacing the light
      default of v1.12.0 (specs/site.md, section Palettes)
- [x] Bulgarian and German versions of the page, built from one template
      and one text file per language (specs/i18n.md)
- [x] switch between the versions with flag links in the top bar
      (specs/i18n.md, section Switching)
- [x] send a visitor who opens `/` to the version in their browser
      language (specs/i18n.md, section Automatic choice)
- [x] make the top bar wrap by its own width, so the controls stay on
      screen at every width and font size (specs/site.md, section Look)
- [ ] have the Bulgarian and German text read by a second native reader
      (specs/i18n.md, Notes on the translations)
- [ ] get the spelling of the company name and address as entered in the
      Bulgarian register, then translate the legal line and the address in
      the structured data (specs/i18n.md, What is not translated)
- [ ] look at the three versions in Firefox and Safari: container
      queries in the bar, flags, automatic choice
- [ ] delete the merged local branch `redesign`
- [x] merge `redesign` into `master` and tag it `v2.0.0`
- [x] deploy `v2.0.0` (specs/deploy.md); `assets/logo-icon.png` is
      already on the live site and unchanged; `bg/` and `de/` are new
      directories, and their character set must be checked after the
      deploy

## Deploy

- [x] decide where backups are kept: outside the web root
      (specs/deploy.md, requirement 3)
- [ ] decide between a manual deploy and a `make deploy` target
      (specs/deploy.md, section Open)
- [ ] add a `make deploy` target that meets specs/deploy.md, following
      its section Procedure
- [ ] add a `make verify` target: compare the live files with `dist/`
      using the checks in specs/deploy.md requirement 4

## Security note

Host-side work (web server, TLS, DNS, headers) is tracked in the host's
operations notes. This file is public; do not list unfixed host weaknesses
here.
