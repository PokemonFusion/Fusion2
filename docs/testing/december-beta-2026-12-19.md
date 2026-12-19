# December closed-beta review · 2026-12-19

**Hold shared activation.** This is a hardening and qualification PR for staging.
The two release dates remain December 15 for feature freeze and December 31 for the
closed-beta target. The freeze review is dated today. It does not backdate acceptance.
A passing PR cannot establish the content, data health or release state of the running game.

[Roadmap gates](../roadmap/2026-roadmap.md#pf2-closed-beta-gate) ·
[Recovery and economy matrix](../operations/beta-recovery.md) ·
[Backup procedure](../operations/beta-backup-restore.md) ·
[Action log and state changes](december-journey-2026-12-19.json) ·
[November Adventure evidence](november-adventure-2026-12-05.md)

## Scope decision and provenance

| Review item | Decision |
| --- | --- |
| #846 baseline | Reviewed staging `a034d958a189b510eb4b25fa3a6f2ac8f15813ac` against main `786b6c9d3eabde82e3c137263691be2d76e80c2e`. One commit was unique to main and eight to staging. Use a separate worktree based on staging. Leave unrelated local design work out of the release inventory. |
| #840 and #841 | Accept only reproduced navigation, wording, privacy, reader and character-selection corrections plus regressions. Keep the same grants, eligibility, target rules and ownership. |
| #842, #843 and #848 | Accept transaction integrity, detection, inspection and recovery fixes. Hold the target until the installed economy and custody are audited. |
| #844, #845 and #847 | Allow migration tests, owner runbook, comparison tool and isolated synthetic restoration. Require separate approval for any target operation or private copy. |
| #849 and #850 | Require ordinary player evidence and production-model checks on the frozen implementation. Record reruns and distinguish exclusions. |
| #851 | Hold release pending verified target conditions, qualifying results, integration review and explicit activation approval. The owner can keep the date by deferring additional scope, or explicitly revisit the date if a blocker persists. |
| Deferred | Adoption stays deferred under #724. No freeze exceptions. Additional leagues or gyms, factions, Safari, authored AI, broad website changes, optional battle mechanics, uninstalled items, native acquisition expansion and procedural content remain outside the critical path. Previously enabled behavior still needs integrity coverage. |

### Version inventory

- Runtime revision [10c85c60c09ff6dd4946ffd65db0c18990eeea15](https://github.com/PokemonFusion/Fusion2/commit/10c85c60c09ff6dd4946ffd65db0c18990eeea15),
  tree `59e1df2b44e49fa08873383a07ea73cbc25868d9`, proposed in [PR #960](https://github.com/PokemonFusion/Fusion2/pull/960).
  [8f3ebc02](https://github.com/PokemonFusion/Fusion2/commit/8f3ebc02151f4665cb7b9355a2f874adddc4e1a3)
  adds the PostgreSQL comparison correction and two regression tests only.
  Recheck the comparison and base on every push. A later runtime, dependency,
  schema or content change invalidates the affected results.
- Local Windows, CPython 3.12.4, Evennia 6.0.0, Django 6.0.5, psycopg 3.2.9,
  psycopg2 2.9.10, pytest 8.4.1 and PostgreSQL 16.9. PostgreSQL listened only on
  loopback. The disposable test database used asynchronous commit acknowledgement for
  throughput. Source and restore retained normal durability. No power-loss assertion.
- Alpha Meadow `alpha_meadow` revision 2, Hall release 2. Git blobs
  `edca29c0c5650091fa5e13d80f74503652bb1aa3` and `1554fcb043608a82b59d61403e99800924207763`.
  Tempo gym blob `99e8c8dc72d9c9971b3762f3244193eca26b77bf`. The Pokémon migration
  tree on main and staging was `0b1a75c5c9e11fd46197294dd6cb270602018fc5`.
  No new game migration.

## Ordinary journey and replay checklist

Use two new Player accounts. Setup through Django's registration and login views
used the test client. Real loopback Telnet, AMP, Portal and Server processed the
game commands. Game startup used fixture-only settings and disabled external
services, web listeners and shared-world startup hooks. The [log](december-journey-2026-12-19.json)
gives ordered inputs, excerpts, checks, identities and observed changes. Output
is asynchronous. Compare the next response and database checkpoint before attributing
a delayed line to a command. A subsequent headless browser check on the isolated
restore is described below. There was no human browser session or shared-world play.

The walkthrough spans hardening edits. Initial setup and play used the staging-based
working tree before the final payout formatting, card, audit and web changes. Follow-up
runs retested the changed surfaces. The ordinary character IDs stayed fixed across
process restarts. Fixture setup never substituted an admin command for a gameplay step.

| Checkpoint and ordinary input | Expected and observed result |
| --- | --- |
| `goic DecSage`, `chargen`, human, male, Water, Squirtle, ability 1, Hardy, male, confirm. `goic DecIris`, Fusion, female, Eevee, ability 1, Hardy, confirm. | #8 received one starter and #9 one personal Fusion form. No staff validation. Account roles were checked independently. |
| **Environment setup** | Supply each trainer 5000, box the human starter and supply L65 Jolteon and Electrode, two compatible L20 Squirtle, one Master Ball, and Pikachu and Eevee for the other player. Place a L4 Scout Sagebrush with 30-second rest, Hall and Tempo, a test Center and Daycare. These prerequisites do not demonstrate acquisition from a fresh live economy. |
| `+party 6`, `+box`, `+inventory`, `+adventure/board`, `adventures`, `+adventure/take alpha_meadow`, `north`, `+adventure/choose wild` and `+battle/item Master Ball` | Empty slot and missing local board gave distinct responses. The Hall posted the mission. One capture receipt and one Rattata survived leaving and returning. One ball consumed. |
| `+challenge Scout Sagebrush`, `+attack Thunderbolt` | 5000 → 5051. Corrected garbled currency on a repeat challenge in the support phase. |
| `+pvp/create double`, `+pvp/join DecSage`, `+pvp/start`, `+status`, `+tera A1` and explicit cell attacks | Both controllers chose moves. The request announced Electric Terastallization on move lock. Concession ended the battle. Check persistent transformation separately in the PostgreSQL suite. |
| `+gym check tempo_gym`, `+gym challenge tempo_gym`, `+tera A1` and doubles attacks, `+gym claim`, repeat check | Cadence disclosed Trick Room and the team requirement. One Tempo Badge, no money and 86397 seconds left on the rematch clock. This overlevelled fixture checks access and receipts. It cannot establish encounter balance. |
| `+trade offer DecIris=UUID`, accept before inspection, inspect, accept twice | Recipient review required. One completed trade moved Rattata to #9, slot 3. Repeated acceptance returned the same result. |
| `+daycare deposit 3` and `4`, `+breed check`, `+breed start` twice | One cycle, two 100 stays and one 500 fee. 5051 → 4351. Both starts showed the same planned UUID, ready after 30 minutes and the original 24-hour parent deadline. |
| **Additional restore prerequisites** | Set up an incomplete alternate, tagged separate native pair and a 300 Potion counter with four items. No changes to the ordinary characters' identities or the sealed cycle. |
| `+store`, buy and resell one Potion, `back`, `q`, repeat Scout win, mail, market listing and trade offer | 4351 → 4201 → 4252 with no retained Potion. The second win printed `$51`. #9 read message 1, listed the captured Rattata for 125 and #8 offered Electrode. The latter offer passed its 15-minute deadline while still pending inspection. |
| Web selectors and reconnect | Anonymous Hub redirected. Each account saw its own roster. Foreign profile selectors were unavailable. Navigation selected alternate DecSprout and returned to DecSage. Compare the separate removed-ownership regression in `sheet_cases.py`. |

| `+breed collect CYCLE_ID` twice, then early `+breed hatch EGG_ID` | Both replies pointed to the same egg in slot 3. One owned egg appeared, and early hatch was refused. Collection at 06:43:20 UTC established the hatch deadline of 07:03:20 UTC. |
| **Pending reward fixtures** | Record a synthetic 17 battle prize, one fixture badge and one Adventure Potion for #9. Quiesce the source, archive and recover the complete game as below. |
| Restore, `+battle/retry`, `+gym claim` and `+adventure/claim` twice each | #9 5000 → 5017, one badge and one Potion. Second calls reported nothing pending. Source remained 5000 with all three unpaid. #8's previous Tempo award remained paid. |
| Restart restored game, `+trade inspect ID` and `+trade cancel ID` twice, `+market cancel ID` twice | Expired trade closed, listing withdrawn. Both assets, balances and move PP unchanged. Another claim attempt still paid nothing. |
| `+unfuse`, `+fusion 1`, `+sheet` and Hub after each change | The same saved Eevee form was reselected. Identical Fusion fingerprint, resources and progression. |
| Restored `+pvp/create single`, join, start, `+tera A1`, Tackle each side, disconnect, reconnect and concede | Electric transformation announced. Same battle 6 at turn two, saved PP and HP unchanged by reconnect. Concession cleared the battle ID with no further prize. |

Back on the original database, the following ordinary steps finished the journey.

| Step | Verified outcome |
| --- | --- |
| `+breed hatch EGG_ID` twice, then `+daycare retrieve ENTRY_ID` twice per parent | At 07:03:53 UTC the same egg UUID became one Squirtle. Two stays were retrieved with one saved outcome each. No additional fee. |
| Cancel stale trade. Attempt `+market buy ID` before inspection, inspect, buy and repeat | Inspection was required. Both buys returned purchase `d92656bf-bca7-4069-b5c0-b796f250d340`. The captured Rattata returned to #8. Wallets changed from 4252 and 5000 to 4127 and 5125. The same total and updated rosters were visible on the Hub. |
| Enter Hall, read board and mission details, take, go north, choose trainer, concede, go north, search, return south twice, check status, leave and claim twice | Original encounter retained a loss. One completed survey delivered one Potion. Both claims reported no unpaid reward for #8. No session retained its instance. Returning through `back` and refreshed Hub and custody checks succeeded. |

The retained source still contains the deliberately unpaid #9 fixtures from the
restore setup. The clone's claims did not change those rows. The second archive
preceded hatch and sale, so its egg and listing represent the earlier recovery point.

## Whole-game archive and operational observations

The authorized operation used only the loopback fixture on PostgreSQL 16.9,
`pf2_dec_source` → new `pf2_dec_restore`. It was never pointed at a player database.
A wrong-directory probe and an existing-output probe refused before destination
creation. The guarded helper used `pg_dump -Fc -d pf2_dec_source`, `pg_restore --list`,
created a new database from `template0` and ran
`pg_restore --exit-on-error --no-owner -d pf2_dec_restore ARCHIVE`. It omitted
global roles, binary dependencies, web assets and real secrets. The fixture used the
same checkout, libraries and local settings template with a new key and private ports.

| Measurement | Observed |
| --- | --- |
| Recovery point | Quiesced 2026-12-19 06:43:45 UTC. No committed row difference between manifests immediately before and after. No inference about off-host lag. |
| Archive | 436936 bytes. SHA-256 `bfa026713548cd168fe75a2622301ede6b81f801abf90eef73d7d52dd2c3c579`. Owner-private local copy retained. |
| Comparison | 82 tables, 2302 rows, 68 sequence values and called flags, 841 integrity definitions. All data and sequence hashes matched. Canonical definition digest `328d20dbeeeb5ac4e9629bc30ba9d138b1783e39ec73f0b181f1c532e3245559`. |
| Elapsed | File timestamps place archive creation at about 0.70 seconds, then about 11 seconds from listing to the restored manifest, including creation, guard checks and import. The initial refusal prevented a separate internal restore timer report. Independent verification finished 06:45:55 UTC, socket smoke at 06:46:58 and browser login by 06:51:33. End-to-end within eight minutes for this small local fixture, including diagnosis. |
| Representative records | Paid Tempo victory, capture and trade receipts, active listing, expired pending offer, native host and reserved partner, permanent Fusion, incomplete alternate, mail and read state, Daycare stays, sealed cycle, egg and three unpaid entitlements were included before any new login. The action log gives synthetic IDs. |
| Operational limit | Zero observed lost fixture rows, within the owner's one-hour/four-hour goals for this experiment. No off-host retrieval, production-scale timing, private media or recovery-key rehearsal. Recurring backups are a separate operation. |

**Why the first comparison stopped.** Eleven validated CHECK expressions changed
from casting an array of literal varchar values to text[] to casting each literal
to text. The original guard rejected the different raw digest. No game was started.
Independent reads reproduced all original raw hashes, including source definition
digest `2d0fa82342fc9d5af15ad898bb8e5d62024555c7643a8c4501f337bd01e03405`.
The review checked catalog identities, validation state, exact ordered values
including the empty nature sentinel, and all surrounding expressions. The correction
handles only that literal cast shape. A different value, operator, type, column,
validation state or nonliteral expression still fails. All 841 definitions then
matched on the original restored database. No overwrite or second import was needed.

**Browser and initialization.** A clean, isolated Chromium 148.0.7778.96 context at
1280 × 900 requested the restored loopback WSGI endpoint with outside requests blocked.
The first login GET returned HTTP 500. Low-level MigrationExecutor had not emitted
Django post-migration signals. Both source and restored databases had zero Sites and
permissions. With the empty migration plan confirmed, the normal `migrate` command on
the restored fixture alone applied no further migration and populated one Site
and 308 permissions. The original archive retains the uninitialized state. Include
the site and permission checks before accepting any real backup.

Chromium subsequently followed the anonymous redirect, logged in both players,
verified separate rosters and balances, saw the badge and Potion, selected DecSprout
through the menu, refused both foreign profiles, registered DecVista and reached
that account's own Hub. Fourteen guide links returned 200 including Adventure,
training and shop guidance. This verifies registration, selection and rendered
pages with synthetic users. It does not qualify a public webclient deployment.

Django's initialization warning involved upstream proxy state. With only the
minimal fixture imports the detector proposed removing Account, Guest and User.
Loading the game typeclasses changed that to adding only the fieldless Character
proxy on the existing objects table. All four classes are proxies. No Pokémon
model changes or unapplied migrations appeared. Django system checks returned no
issues and one configured silence. No generated migration was accepted.

### Repeated restore with complete application initialization

The approved setup command on the synthetic source changed only
`django_site`, `django_content_type` and `auth_permission`. No player or world
table changed. A second **new** loopback cluster received the same named
destination. The first cluster and archive were retained. The target was checked
against its own resolved data directory, port, role and absence of the database
before creation. A separate existing-target probe on the first cluster refused
to reuse its database.

At 06:56:10 UTC the fresh 440037-byte custom archive had SHA-256
`29f6316f759689b3d51b67ae4136bdf818b9399d983510c2f6306a4e0355cdf0`.
The dump took 0.250 seconds, the import 7.109 seconds and the entire database
check 8.578 seconds. All **2621 rows in 82 tables, 68 sequences and 841 integrity
definitions** matched in the source-before, source-after and restored manifests.
No setup or migrations ran on the second destination. Chromium immediately
logged in both accounts, selected the alternate, checked the 14 guides and
refused the foreign profiles. Both ordinary accounts then logged into the restored
game. The three pending payouts were delivered once each and the six read-only
audits passed. Smoke finished at 06:57:51 UTC, about 101 seconds from the start
of this already-provisioned exercise. The second server stopped and its port
returned no response. No production RPO or RTO is claimed.

On the first clone the read-only installation plan retained the Hall, private
instance, entrance, return and board. No Adventure holds or occupancy errors
remained. The Tempo v1 content check returned
`69c90426141a54173dc33cb6293fc442b3443d8b0356fa32054b048961a08ad4`.

## Accessibility and command discovery

- `+uimode screenreader` survives reconnect. The 45-check Adventure socket run
  verified trainer labels without progress artwork, typed choices, spoken progress,
  battle interlocks, outsider and same-account denial, full room pool, active-battle
  reconnect, NPC concession, capture, flee, expiry, return and one Potion across
  replay. The expiry test advanced only its disposable Adventure deadline. The
  breeding timers used elapsed wall time. The original run passed 43 checks. Adding the card check exposed a
  remaining TXP bar. Removing it and preserving the numbers fixed the regression.
- `tests/helpers/compact_battle_render.py` exercised 24, 40, 60, 78 and 100
  renderer columns with Unicode, ASCII and screen-reader output, ANSI and HTML.
  In-game battle width uses client columns minus two, clamped to 24–80, with a
  78-column default. The 100-column direct renderer case tests the renderer ceiling.
  Keep physical labels A1, A2, B1 and B2. Only the controller sees absolute HP.
  Multi controls are per participant. `+status opp` does not grant ownership.
- Windows Python Telnet requested 26, 80 and 102 columns by NAWS. The speaking
  client stripped terminal escapes and rendered 21 received replies to private
  WAV files with Microsoft Zira Desktop at rate +2. Measured nonzero audio for
  management prompts, gym, trade, market, stays, cycle, mission help and
  shop. A 393-character cycle line and long UUIDs still require client wrapping.
  The received content included spaced names and accented Pokémon labels.
  This measures speech generation, without a human intelligibility judgment,
  independent NVDA/JAWS validation or proof every client honored NAWS.
- The original shop showed `3. Leave` but accepted `quit` or `q`. Now its printed
  key and spoken option agree. `back` works inside buy and sell. The top-level
  menu exits with `quit`. Adventure action labels use real `+adventure/search`
  and `+adventure/choose wild` or `trainer` syntax. Guide contract tests exercise
  shared file help. Room availability and stock still depend on installation.

## Qualification and migration history

The [96-job local inventory](december-integration-2026-12-19.md) includes each
standalone script selected by lifecycle CI, all four stat/type batches, the
evolution group and supplementary migration, native-pair, egg, supply and
contention checks. Jobs use `PF2_TEST_POSTGRES_DSN` and new PostgreSQL schemas.
The graph utility explicitly uses SQLite in memory and supplies structural
evidence only. There were 94 first-pass successes. Both failures have retained
positive reruns. These jobs overlapped development and are component evidence.

| Check | Observed result |
| --- | --- |
| Full empty installation | Django `MigrationExecutor.migrate(graph.leaf_nodes())` on an empty PostgreSQL database, 180 applied migrations in 100.8 seconds. Recreated executor returned an empty plan. Registration, setup, installation and subsequent logins used this database. |
| Merged histories | `recovery_migrations.py` passed fresh, Adventure 0040, placement 0041, gym victory 0043 and status 0044 routes. `ownership_migrations.py` covered 0046, 0047, 0049, 0051 and 0053 plus fresh. |
| Native pair and nature | `necrozma_migrations.py` exercised 0056/0057 and deferred integrity, invalid data, reverse and reapply. `nature_mint_migrations.py` covered 0058, preserving the original pair, paid receipts and trained nature. Its obsolete 0059 leaf assertion now checks that 0059 belongs to the sole leaf's forward plan. Six mint scenarios passed. The native historical comparison uses only fields present at 0056. |
| Occupancy | `adventure_migration_cases.py --approved` exercised fresh, 0059 upgrade and conflicting occupants. The rejected attempt left no occupancy column. Verified unchanged session and participation history, including the unpaid Potion. Five content cases verified repeat installation, legacy adoption and upgrade, rollback, conflicts and serialized creation. |
| Rollback | The reversal-refusal probes use an enclosing transaction. An ordinary multi-migration reverse can commit earlier steps before refusal. Do not reverse through used combinations, paid mint data or ambiguous custody. Prefer a verified compatible restore. |
| Failed runs and corrections | The first endpoint check treated a network mask as part of the host. The corrected check uses PostgreSQL `host()` and the resolved data directory. Staff support reached its gameplay assertions before Fusion inspection attempted a writer lock. The read-only regression now passes. The failed mission-save message lost the expected retry wording. Restoring it with a check of `+adventure/status` passed 22 player cases and a fresh 45-check socket run. |
| Target limitation | Main and staging have the same migration tree. An arbitrary live predecessor or an actual private copy was never assumed. Release qualification requires checking the real ledger, room state and custody. The complete synthetic copy tests the current leaf. Separate legacy fixtures test schema upgrades. |

The 14 leaves on the full game fixture were recorded after migration.

```text
accounts    0013_defaultaccount_account_bot_defaultguest_discordbot_and_more
admin       0003_logentry_add_action_flag_choices
auth        0012_alter_user_first_name_max_length
comms       0023_defaultchannel_channel
contenttypes 0002_remove_content_type_name
flatpages   0001_initial
help        0006_alter_helpentry_id
objects     0016_delete_exit
pokemon     0060_adventure_occupancy
scripts     0018_delete_battleinstance
server      0003_alter_serverconfig_id
sessions    0001_initial
sites       0002_alter_domain_unique
typeclasses 0018_rename_tag_db_key_db_category_db_tagtype_db_model_typeclasses_db_key_be0c81_idx
```

### Test receipts and decision rule

| Run | Evidence and scope |
| --- | --- |
| Offline branch | `PF2_NO_EVENNIA=1 python -m pytest -q -o addopts=` in a fresh process with no test DSN. Runtime commit 7039 passed, 5258 skipped, 2240 warnings in 293.74 seconds. With the comparison tests at `8f3ebc02`, 7041 passed, 5258 skipped, 2240 warnings in 288.12 seconds. No database claim rests on these skips. |
| Local development gate | `python -B tools/run_mandatory_tests.py` with the dedicated DSN ran combined, repeat and battle-first. Counts were 8280 / 8283 / 8285 passed, 4014 skips each, 2240 / 2240 / 2260 warnings in 1567.76 / 946.95 / 867.34 seconds. Tests were added between processes. This is diagnostic evidence, not a single immutable three-pass result. |
| Hosted runtime | [Initial PR workflow](https://github.com/PokemonFusion/Fusion2/actions/runs/50455753085) targets `10c85c60`. A later report or tool change requires reviewing the run associated with the actual PR head. |
| Frozen candidate | See the [qualification issue](https://github.com/PokemonFusion/Fusion2/issues/850) and [checks on PR #960](https://github.com/PokemonFusion/Fusion2/pull/960/checks) for the final immutable revision, repeated local results, hosted PostgreSQL jobs and aggregate status. Only completed successes count. A missing, queued, skipped or failed required job leaves the gate open. |

The mandatory runner clears ambient pytest selection, sets the project path,
uses one fresh process per order, enables `--run-callback-tests` and clears
default addopts. Inspect skip reasons, warnings and standalone cases separately.
The local logs include Django model re-registration warnings and fixture warnings.
A missing local secret settings file is expected in disposable tests. The synthetic
game has explicit connection guards and never falls back to the configured game DB.
Re-evaluate if the staged implementation, game data or dependencies change.

## Gate decision by roadmap row

All references below apply to the version inventory above and the linked evidence.
The [matrix](../operations/beta-recovery.md) identifies authorities and failure
boundaries. Integration scripts use real PostgreSQL unless explicitly marked.
Automated coverage alone does not imply ordinary play on the deployment host.

| Gate | Evidence and disposition |
| --- | --- |
| 1. Staff-free battles | Ordinary wild, NPC and PvP doubles on the original fixture and singles on the restored fixture. `player_doubles_cases` and PvP tests supplement the route. Recheck on target. |
| 2. Doubles | Choice, four positions, commands, AI, gym and switching covered by battle and PostgreSQL tests. Local route used direct targeting. |
| 3. Tera | Explicit A1 request in PvP and gym. `terastallization_cases` checks persistence and reconnect. |
| 4. Idempotent results | `battle_recovery_cases`, `adventure_lifecycle_cases` and gym tests. Compare paid and unpaid identities in the restore drill. |
| 5. Capture and management | Ball debit, retained capture, storage and item checks, `placement_cases`, `progression_cases` and trade evolution test set. |
| 6. Consent | Inspection gate and duplicate acceptance in the log, `trade_cases` for expiry, contention and custody. |
| 7. Care, eggs and market | Socket route plus `daycare_cases`, `breeding_cases`, `egg_roster_cases` and `market_cases`. Verify target installation and normal access to fees and parents. |
| 8. Adoption | Deferred by #724. No additional work required for this gate. |
| 9. Gym | Tempo win and rematch refusal. `production_gym_cases` and `gym_content_cases` cover outcomes beyond the logged win. Target configuration still unverified. |
| 10. AI | `ai_action_cases`, `ai_scoring_cases` and Tempo checks. Separate from difficulty or fun. |
| 11. Fusion | Ordinary personal form and owner-specific reads. `fusion_cases` includes interrupted transitions, stale repairs and simultaneous writers. |
| 12. Adventure loop | Release 2 Hall and mission. Ordinary socket acquisition, setback, early exit, expiry, return, replay and single first-clear reward. Install and verify the target entrance before admitting players. |
| 13. Adventure interlocks | Socket isolation, `adventure_privacy_cases` and `adventure_lifecycle_cases` cover movement, active battles, occupied returns and lost result pointers. |
| 14. Economy | Shop credit and stale-term defects fixed locally. **Hold** until target NPC rest intervals, yields, shop offers and replenishment are inspected for cross-site farming. |
| 15. Onboarding | Registration, both setup paths, guides and selector tests. The supported journey used supplied rosters and stock. **Hold** for verification of the actual self-service supply and access path. |
| 16. Staff recovery | Read-only inspection, inconsistent native history and fingerprint refusal covered. **Hold** on any ambiguous target custody or unpaid result. |
| 17. Migrations | See SQL histories above. Source tree has the same migration leaf. Check the actual target ledger, schema and data before considering any command. |
| 18. Restore | See synthetic archive and smoke results. A shared backup, private media, operational schedule and production-scale timing remain unverified. |
| 19. Mandatory | See local and hosted results separately. Require the reviewed revision to pass and reconsider after integration changes. |
| 20. Critical state | Keep the findings below open for deployment verification. Do not convert an unknown into a pass. |

### Single blocker register

| Finding | Evidence and release rule |
| --- | --- |
| Partial shop payment, unpriced stock and changed offers | Confirmed in isolated production models. Fixed and retested. Hold if integration loses the locks, stale-offer rejection or rollback tests. |
| Staff false positives on valid native pairs, missed resource gaps and locked Fusion inspection | Fixed in the current audits. Use a read-only transaction and an inconsistent rolled-back fixture. An unresolved real anomaly blocks release. |
| GET re-saving roster and broken selection | Five requests issued 20 writes to `_playable_characters` from the default handler. The new context reads saved authority once. Repeating the five requests yielded 133 queries, zero attribute writes and five expected authentication-session updates. Historical competing-write loss was not established. |
| Actual target and supply unknown | No current shared DB, NPC, shop, installation, live permission, backup job or loaded-runtime proof. Unreviewed repeatable money routes, mismatched versions or missing custody evidence block activation. |
| Release operations | Owner approval for a reviewed release, verified private recovery set, listener transition, tested executable and capacity to meet the one-hour/four-hour objectives remain outstanding. |

### Controlled activation plan for the reachable target

1. Reconfirm main, staging, PR head, merge ancestry and tree. Reconcile the unique
   main commit by reviewed integration. Rerun affected checks if the tree changes.
   Prepare an immutable release from that approved commit off the target. Do not
   update the shared working directory in place. No merge or deployment was requested.
2. The read-only host check found Portal and Server in `~/testing/fusion2` at
   detached main, a clean checkout and `~/testing/evenv` with Python 3.12.3, Django
   6.0.5, Evennia 6.0.0 and psycopg2 2.9.10. PostgreSQL 16.16 and nginx were
   active. Both process executable links showed a replaced interpreter. Confirm the
   installed interpreter, unit definitions, listeners, working paths, private settings
   permissions, disk headroom and service identity before proposing a restart.
   Revalidate the deployed process identity. A clean checkout is insufficient.
3. Obtain the owner's exact operational approval and private database/room identities.
   Drain public traffic and checkpoint or safely finish active games. Fence old writers.
   Take the verified recovery set as in the [runbook](../operations/beta-backup-restore.md).
   Restore to a separate private target, load the matching previous code, check audits
   and smoke there, then rehearse the proposed upgrade and content plan.
4. In the reviewed game environment check `python -m django check`,
   `python -m django showmigrations --plan` and `python -m django migrate --plan`.
   Run the recovery matrix and occupancy preflight. Compare hashes, migration state,
   extensions and constraints. If a migration is needed, stop for exact authorization
   and rehearse that specific plan. Never fake application or reverse through paid data.
5. With writers still fenced, install the approved release in a separate directory.
   Validate `evennia install_gym_content world/content/gyms/tempo.json --check`
   and `evennia install_adventure_content '#APPROVED_HOST_ID'`. Replace the placeholder
   only with a verified public entrance room. Review every object ID and collision.
   If authorized, run the gym installer without `--check` only for intended changes,
   and the Adventure installer with `--apply`. Repeat the plan and require only
   unchanged objects. Rebuild static assets into the release path. Recheck audits.
6. Follow the [listener handoff](reload-port-handoff-2026-10-28.md) with the
   verified target supervisor. Confirm one listener per endpoint, loaded revision,
   database, content and logs. Keep writes limited to tagged smoke accounts.
   Verify website login, both selectors, `+party`, public Hall and return, Tempo,
   trade cancellation and repeated reward checks. Inspect pending receipts and locks.
   Reopen traffic only with owner sign-off and a current protected recovery point.
7. Stop on a traceback, duplicate payout, missing receipt, ambiguous lock, wrong
   installation or unexpected listener. Fence writes again. Switch back to the
   previous artifact only with compatible unchanged persisted state. Otherwise
   preserve the failed target and new writes, use the verified isolated restore
   and reconcile any post-cut transactions with the owner before switching.
   Record actual downtime and data loss. Do not overwrite either source.

The local worktree, synthetic cluster files and protected evidence remain separate
from the shared installation. No deployment, recurring host job, private player
copy, destructive cleanup or production restore was performed.
