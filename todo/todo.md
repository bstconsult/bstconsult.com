# Todo

Markers: `- [ ]` not started, `- [~]` in progress, `- [x]` done.

## Project setup

- [x] import the site repository with its full history (specs/overview.md)
- [x] add the project scaffold: AGENTS.md, Makefile, specs, todo, session
- [x] add `make lint` and `make test` for the built web root (specs/site.md)
- [x] set `origin` to the GitHub repository
- [ ] first push of `master` and the tags to `origin`
- [ ] tag the untagged releases `v1.11.0`, `v1.12.0`, `v1.13.0`,
      `v1.13.1`, `v1.13.2`, `v1.13.3` on their commits (specs/overview.md)
- [ ] install `gitleaks` as a pre-commit hook in this clone
- [ ] retire the earlier copy of the site repository so there is one
      source of truth (specs/overview.md)

## Site

- [ ] write down the intended behaviour of the interactive parts of the
      page before the next change to them (specs/site.md)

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
