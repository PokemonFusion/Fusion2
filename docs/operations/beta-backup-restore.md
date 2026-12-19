# Persistent beta backup and restore

Owner review on 2026-12-19 for #845 and #847. **The project owner alone** is
responsible for operation, recovery keys, access, checking alerts, monthly restores,
retention and disposal. The selected recovery point objective is **at most one hour
of committed data lost**. The recovery time objective is **four hours** from declaring
the incident to verified player access. These are service targets. See the
[measured synthetic drill and release decision](../testing/december-beta-2026-12-19.md).
No recurring job, destination or host change was installed by this review.

## Required recovery set

- One consistent custom PostgreSQL archive of the entire selected database. It
  includes migrations, game accounts and sessions, objects, world flags, attributes,
  scripts, battle results, owned Pokémon, progression, inventories, communications,
  read state, reservations, pending operations, rewards and installed content.
  Treat the archive, table hashes, archive listing and logs as private data.
- Record source UTC, last included commit or quiescence boundary, database/cluster
  identity, encoding, locale, extensions and versions, roles, ownership, ACLs, schema
  leaves, site settings, installed world IDs, revision and tool versions. Save the
  exact Git commit/tree, dependency lock or installed package inventory, deployment
  configuration, startup command and content files. Preserve any untracked authored
  content and user media from the same cut. Rebuild generated static files from the
  matching release and compare them before serving.
- A single database dump excludes PostgreSQL global roles, role secrets, server
  configuration, tablespace directories, extension binaries, application source,
  environment files, TLS keys, nginx configuration, service definitions and uploads.
  Inventory these separately. Keep encrypted secrets and recovery keys in separate
  owner-controlled storage. Never attach them or raw SQL, account traces, private
  messages or tokens to issue reports. Do not restore old PID files, sockets, caches
  or stale credentials into a drill. Coordinate secret rotation and session invalidation
  during actual recovery.
- In-memory-only choices since the last saved checkpoint are outside the dump.
  Preserve durable pending results. Pause writes and drain or checkpoint battles
  before a planned release snapshot. Keep old and new services from writing together.

## Owner preflight and backup

Identify the running cwd and interpreter from the actual Portal and Server processes.
On the reachable target the active tree was under `~/testing/fusion2`, with a sibling
`evenv`. The checkout matched main, with PostgreSQL 16.16 tools and an online 16/main
cluster. Do not assume a checkout proves the loaded code, configured database or
installation. Confirm all three and the correct service manager privately. Resolve
the replaced executable reported by both running processes before any restart.
Review file permissions, free space for archive plus a second database, and external
media and backup paths. Use a new owner-private directory. Keep older copies intact.

The following is a proposed operator procedure for a separately approved snapshot.
Use reviewed libpq service aliases and a protected password file. Verify resolved
host, port, database, user and cluster against the private deployment inventory
*before* taking the snapshot. Use a trusted, matching PostgreSQL toolchain and a
role able to read all data without row filters. Stop on any failed command.

```sh
set -eu
umask 077
: "${PGSERVICE:?reviewed source service}" "${PGDATABASE:?reviewed source database}"
: "${BACKUP_ROOT:?owner-private absolute path}"
case "$BACKUP_ROOT" in /*) ;; *) exit 1 ;; esac
test -d "$BACKUP_ROOT"
test "$(realpath "$BACKUP_ROOT")" = "$BACKUP_ROOT"
cut=$(date -u +%Y%m%dT%H%M%SZ)
setdir="$BACKUP_ROOT/$cut"
mkdir -m 700 "$setdir"
psql -X -v ON_ERROR_STOP=1 -d "$PGDATABASE" -Atc \
  'SELECT current_database(),current_user,inet_server_addr(),inet_server_port(),version()' > "$setdir/identity"
psql -X -v ON_ERROR_STOP=1 -d "$PGDATABASE" -Atc \
  'SELECT extname,extversion FROM pg_extension ORDER BY 1' > "$setdir/extensions"
git rev-parse HEAD 'HEAD^{tree}' > "$setdir/revision"
python -m pip freeze > "$setdir/packages"
pg_dump -Fc -d "$PGDATABASE" -f "$setdir/game.dump"
pg_restore --list "$setdir/game.dump" > "$setdir/archive.list"
test -s "$setdir/archive.list"
(cd "$setdir" && sha256sum game.dump archive.list identity extensions revision packages > SHA256SUMS && sha256sum -c SHA256SUMS)
```

For a quiesced drill also save `python tools/audits/restore_manifest.py "$PGDATABASE"`
before and after the dump and compare them byte for byte. Freeze media changes or
take a coordinated filesystem snapshot. Record the media and configuration hashes
in the protected inventory. Online `pg_dump` provides a transaction snapshot for a
single database. Independent reads of a changing game, sequence counters and media
cannot establish an identical cut. Use a coordinated snapshot or a quiet window for
an exact comparison. A listed archive alone cannot establish recoverability.

Encrypt each set with the owner's approved backup system, transfer off-host,
independently verify the stored digest and decryptability, and log the **source**
timestamp of the newest verified off-host point. Preserve a protected copy of the
expected digest separately. Keep 48 hourly, 14 daily and 8 weekly points plus the
last known good release set. Avoid pruning any generation until a newer one has
been restored successfully and the owner has authorized disposal. An hourly job
with nonzero copy time can miss a one-hour limit. Budget for completion and retries,
for example a new point every 30 minutes with at most 15 minutes for transfer and
verification, retaining the hourly generations. Alert the owner immediately on
failure, missing artifacts, stale keys, inadequate space, excessive run time or a
verified point older than 45 minutes. Retry to a fresh path. At 60 minutes hold
new writes under the incident plan and report an RPO breach if the bound is lost.
Daily review of receipts and monthly isolated restoration must be recorded privately.
Repeat the rehearsal after schema, toolchain or restoration procedure changes.

## Isolated restore

1. Obtain explicit approval for the exact source, destination and commands. Check
   provenance and SHA-256 against the independent protected inventory *before*
   opening a trusted archive. A dump can contain executable database objects.
   Use a new isolated cluster, private empty data directory, distinct loopback
   port, private credentials and role, matching locale/encoding and extensions.
   Disable public listeners, outbound integrations, mail, background jobs and live
   game settings. Leave the original database and release untouched.
2. Compare actual cluster data directory, host, port, user, version and database
   with the approved target in a new connection. Abort on a service alias mismatch,
   existing destination, linked path, shared listener, active client, unexpected
   source or insufficient space. Create an empty database from `template0`. No
   `--clean`, drop, overwrite or in-place restore. A failed restore is isolated for
   investigation. Start again with a separately verified new target.
3. For the **synthetic fixture only**, the following single command enforces the
   data directory, role `pf2_local`, loopback address, port, source name, absence of
   destination and fresh sibling evidence directory. Set `DRILL` to the private
   approved directory and supply authentication outside the command line. Use a
   fresh cluster for another drill.

   ```sh
   python tools/audits/restore_drill.py --pgdata "$DRILL/pgdata" --port 62111 --output "$DRILL/verified"
   ```

   The helper runs `pg_dump -Fc -d pf2_dec_source`, verifies and lists the archive,
   creates only `pf2_dec_restore` and runs
   `pg_restore --exit-on-error --no-owner -d pf2_dec_restore ARCHIVE`. It then
   compares logical state in all three manifests before the first game connection.
   A real recovery requires its own reviewed target, grants and ownership mapping.
   The fixture's single owner and `--no-owner` do not reproduce a multi-role deployment.
4. Compare counts and SHA-256 of sorted, length-framed JSON rows for every ordinary
   table and populated materialized view, sequence values and called flags, constraints,
   indexes and non-internal triggers. Compare function definitions, schema privileges,
   extensions, large objects if used, media and configuration separately. For
   PostgreSQL 16 the tool treats the outer text-array cast and equivalent
   per-literal text casts identically for simple varchar constants in CHECK
   expressions. Preserve raw definitions and review any other difference.
   Verify the configured Django Site and permissions exist before backup and
   before admitting players after restore. An empty plan alone cannot prove
   initialization hooks ran. Confirm GET of the login form and real login.
   A missing Site or permissions needs a reviewed initialization plan. For a
   new installation use the normal approved migration command, including
   post-migration hooks. Running just MigrationExecutor omitted the Site and
   permissions in the first drill. The second complete backup passed browser
   login without initialization on the destination. Verify
   the migration plan is empty against matching code before considering a newer
   release. Do not run automatic upgrades during recovery.
5. Follow the [recovery matrix](beta-recovery.md) on the clone. Check real IDs
   and before/after balances, placements, progression, HP and PP, communication
   state, partial onboarding, native reservations, market, trade, stays, cycles,
   eggs, pending rewards, occupancy, return targets and paid markers. Use only
   tagged ordinary fixtures for login, Hub, reconnect, commands, repeated claims
   and a controlled transition. Confirm a second attempt changes no payout. Check
   the original source separately before allowing its writers back.
6. Record source cut, end of restore, first verified game and web access, elapsed
   incident time, last recoverable write and any discrepancy. Keep the old service
   fenced. Only a separately authorized cutover may admit players. A failed check
   means hold, preserve evidence, inspect the previous verified point and escalate
   any prospective data loss or exceeded objective to the owner. Never roll code
   back over an incompatible schema or discard post-cut writes.
7. Stop only the task-owned test services, verify port closure, keep the archive
   and receipts under owner control and record any retained targets. The owner
   reviews cleanup, retention and access. No automatic destruction of evidence.
