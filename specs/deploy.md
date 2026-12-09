# Deploy

How a version reaches the live site. There is no deploy automation yet;
this file records what is known and what a `deploy` target must do when
one is added (see `todo/todo.md`).

## Current state

- The live site is a plain directory on the web host. Deploying means
  copying the contents of `dist/` into that directory over SSH, including
  the `bg/` and `de/` directories of the language versions.
- Up to `v1.13.3` every deploy was done by hand, one file at a time.
- `v2.0.0` went live on 2026-12-09, by hand, following the requirements
  and the procedure below. It created the `bg/` and `de/` directories.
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
   backup inside the web root is itself published. Backups are kept in a
   directory of the site account that the web server does not serve, one
   subdirectory per deploy, named with the date and the version it holds.
   After the deploy a fetch of that location from the public internet
   must fail.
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
     declares. On 2026-12-09, after the `v2.0.0` deploy, all three pages
     answered `text/html` without a character set and a browser read them
     as UTF-8.
   - Open `/`, `/bg/` and `/de/` in a browser without the query parameter
     and watch the console; open `/` with the browser language set to
     Bulgarian and to German. Reason: visitors run the rewritten HTML,
     which the checksum comparison does not cover.
   - Fetch every other file in `dist/` and compare checksums.
   - Fetch whatever else is served from the same directory and compare
     status and checksum with the baseline. Reason: the directory holds
     more than this site's files, and a deploy must not change them.
   - Run the same fetches before the deploy to have a baseline.
5. A `deploy` Makefile target reads its destination from the environment
   (for example `DEPLOY_TARGET`) and fails with a clear message when the
   variable is missing. It stores no host name, account or path in the
   repository.
6. Changes on the host are also recorded in the host's operations notes,
   which keep an audit entry per change. That record is outside this
   repository.
7. A file that replaces a live one is uploaded under a temporary name next
   to it, compared by checksum on the host, and renamed into place. A new
   page is uploaded before the page that links to it. Reason: a rename is
   atomic, so no visitor gets a half-written page or a link to a page that
   is not there yet.
8. A file whose checksum equals the live copy is not uploaded. Reason: the
   smaller the change, the shorter the list of things to verify and to
   undo.

## Procedure

The order used for `v2.0.0`; a `deploy` target has to do the same.

1. On the tagged commit with a clean working tree: `make check`, then
   `make clean` and `make build`.
2. Baseline: the fetches of requirement 4, and a listing of the live
   directory.
3. Copy every file that will be replaced into the backup directory
   (requirement 3) and compare the copies with the baseline.
4. Create new directories and upload new pages. Upload the files that
   replace a live one under a temporary name. Compare checksums on the
   host with `dist/`.
5. Rename the temporary files into place.
6. Verify as in requirement 4.
7. Write the audit entry (requirement 6).

## Rollback

Put the kept copy back in place, or check out the previous tag, run
`make build` and deploy it. Verify as in requirement 4.

## Open

- Whether the deploy stays a manual, reviewed copy or becomes a
  `make deploy` target.

## Security note

- The deploy account should be able to write the web root and nothing
  else, and should authenticate with a key, not a password.
- Never commit the destination, the account name or a key. The repository
  is public.
