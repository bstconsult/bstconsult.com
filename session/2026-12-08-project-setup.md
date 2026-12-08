# 2026-12-08 - project setup

## What was done

- Located the existing work. The site source was a git repository nested
  (as a gitlink) inside the host operations notes on the workstation:
  47 commits, tags `v1.0.0` .. `v1.10.3`, HEAD at `v1.13.3` (3f2d47e),
  clean working tree, no remote. A second workspace on the web host holds
  operations notes only and no site source.
- Verified that the live site equals that HEAD: every deployed file has
  the same checksum as the source. A plain fetch of `/` differs because
  the web server rewrites HTML on the way out; `/?PageSpeed=off` returns
  the stored file and matches byte for byte.
- Cloned that repository into this directory with full history. Same HEAD
  commit, 47 commits, 41 tags, `git fsck` clean. The clone's remote that
  pointed at the old local path was removed.
- Added the project scaffold: `AGENTS.md`, `Makefile`, `specs/`, `todo/`,
  `session/`, an extended `.gitignore`.
- Added `make build` (assembles `dist/`, the mirror of the live web
  root), `make lint` (`scripts/lint_site.py`) and `make test`
  (`tests/test_site.py`, 10 tests). `make check` passes on `v1.13.3`
  without any change to the site files.
- Set `origin` to `git@github.com:bstconsult/bstconsult.com.git`. The
  GitHub repository is public and was empty.
- Scanned the full history with `gitleaks git .`: no leaks. A manual pass
  over `git log -p` found no credentials, IP addresses or internal URLs;
  the only addresses are the commit author's, the site contact address,
  and one earlier contact address that was shown on the page in `v1.11.0`.
- Pushed `master` (2566fff, the scaffold commit on top of `v1.13.3`) and
  all 41 tags to `origin`. `master` tracks `origin/master` and is the
  default branch on GitHub. The remote head and tag count match the
  local repository.

## Decisions

- This repository is the source of truth for the site. Reason and details
  in `specs/overview.md`.
- Site sources stay in the repository root; `dist/` separates what is
  deployed from project files. `tests/test_site.py` fails if anything but
  the five site files ends up in `dist/`.
- New commits use Conventional Commits; the site version lives in a tag.
  Project-only changes do not bump the site version.
- The page must stay self-contained (no third-party loads). This was
  already true at `v1.13.3` and is now rule 1 in `specs/site.md`, with a
  test.
- Deploy backups belong outside the served web root
  (`specs/deploy.md`, requirement 3).
- Host-side findings are kept out of this repository because it is
  public. They belong in the host's operations notes.

## Still open

- Six released versions have no tag (`v1.11.0` .. `v1.13.3`).
- The earlier copy of the site repository still exists; until it is
  retired, changes must be made here only.
- Deploy is still manual; no `deploy` or `verify` target yet.
- `tidy` prints three warnings about empty `<span>` elements on line 832
  of `index.html`. They are decorative elements, not errors.

## Files touched

- new: `AGENTS.md`, `Makefile`, `scripts/lint_site.py`,
  `tests/test_site.py`, `specs/README.md`, `specs/overview.md`,
  `specs/site.md`, `specs/deploy.md`, `todo/todo.md`, this note
- changed: `.gitignore`
- unchanged: `index.html`, `robots.txt`, `sitemap.xml`, `assets/`

## How to run and verify

```sh
make            # list the targets
make check      # lint and test; must pass before a commit
make run        # build and serve dist/ on http://127.0.0.1:8080
make clean      # remove dist/
```

`make lint` needs `python3`, `node` and `tidy` on PATH and says so when
one is missing.

## Next step

Tag the six untagged releases `v1.11.0` .. `v1.13.3` on their commits
and push the tags, then retire the earlier copy of the site repository.

## Security note

- The GitHub repository is public: everything pushed, including the whole
  history, is published. Re-run `gitleaks git .` before each push.
- The history contains an earlier contact address whose local part is
  also an account name on the web host. It was already public on the page
  in `v1.11.0`; treat that account name as known and rely on key-only
  authentication for it.
