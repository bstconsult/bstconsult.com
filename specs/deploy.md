# Deploy

How a version reaches the live site. There is no deploy automation yet;
this file records what is known and what a `deploy` target must do when
one is added (see `todo/todo.md`).

## Current state

- The live site is a plain directory on the web host. Deploying means
  copying the contents of `dist/` into that directory over SSH, including
  the `bg/` and `de/` directories of the language versions. The first
  deploy that has them creates the two directories.
- Up to `v1.13.3` every deploy was done by hand, one file at a time.
- The host, the account and the target path are not recorded in this
  repository. They come from the operator's SSH configuration and, for a
  future `deploy` target, from the environment.

## Requirements

1. A deploy happens only on request, never as a side effect of a commit,
   a tag or `make check`.
2. Only the contents of `dist/`, freshly built from a clean working tree
   on a tagged commit, are deployed. `make check` passes first.
3. Before a file is replaced, the previous copy is kept so the deploy can
   be undone. The backup is stored outside the served web root. Reason: a
   backup inside the web root is itself published.
4. A deploy is verified from the public internet, not from the host:
   - Fetch `https://bstconsult.com/?PageSpeed=off` and compare its
     checksum with `dist/index.html`; do the same for `/bg/` and `/de/`.
     Reason: the web server rewrites HTML on the way out, so a plain
     fetch of a page never matches the source by size or checksum. The
     query parameter returns the stored file.
   - Check the `Content-Type` header of `/bg/` and `/de/`: it must name
     UTF-8 or no character set at all, and the Bulgarian page must read
     correctly in a browser. Reason: these two pages are not plain ASCII,
     and a character set in the header overrides the one the page
     declares. On 2026-12-08 the live site answered `text/html` without
     a character set.
   - Fetch every other file in `dist/` and compare checksums.
   - Run the same fetches before the deploy to have a baseline.
5. A `deploy` Makefile target reads its destination from the environment
   (for example `DEPLOY_TARGET`) and fails with a clear message when the
   variable is missing. It stores no host name, account or path in the
   repository.
6. Changes on the host are also recorded in the host's operations notes,
   which keep an audit entry per change. That record is outside this
   repository.

## Rollback

Put the kept copy back in place, or check out the previous tag, run
`make build` and deploy it. Verify as in requirement 4.

## Open

- Whether the deploy stays a manual, reviewed copy or becomes a
  `make deploy` target.
- Where backups are kept on the host.

## Security note

- The deploy account should be able to write the web root and nothing
  else, and should authenticate with a key, not a password.
- Never commit the destination, the account name or a key. The repository
  is public.
