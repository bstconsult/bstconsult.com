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
- [ ] merge `redesign` into `master` and tag it `v2.0.0`
- [ ] deploy `v2.0.0` (specs/deploy.md); `assets/logo-icon.png` is
      already on the live site and unchanged

## Deploy

- [ ] decide between a manual deploy and a `make deploy` target, and
      where backups are kept (specs/deploy.md, section Open)
- [ ] add a `make deploy` target that meets specs/deploy.md
- [ ] add a `make verify` target: compare the live files with `dist/`
      using the checks in specs/deploy.md requirement 4

## Security note

Host-side work (web server, TLS, DNS, headers) is tracked in the host's
operations notes. This file is public; do not list unfixed host weaknesses
here.
