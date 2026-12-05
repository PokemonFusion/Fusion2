# November Adventure acceptance

## Candidate

| Component | Tested version |
| --- | --- |
| Game code | `05c68122bcc839af81529eb44c3bc0afb1dd6c0b` on the [November review branch](https://github.com/PokemonFusion/Fusion2/pull/959) |
| Alpha Meadow | Revision 2, stable mission key `alpha_meadow`. The template file has Git blob ID `edca29c0c5650091fa5e13d80f74503652bb1aa3`. |
| Hall installation | Release 2. The installer file has Git blob ID `1554fcb043608a82b59d61403e99800924207763`. |
| Schema | Pokémon migration leaf `0060_adventure_occupancy`. The fixture created tables from the production models. This release uses existing columns. |
| Runtime | Local Windows, Python 3.12.4, Evennia 6.0.0, Django 6.0.5 and PostgreSQL 16.9. The Telnet Portal and Server listened on loopback. |

## Ordinary player walkthrough

The socket driver logged in two accounts with Player permission. One account
owned two characters. Setup supplied the Hall, a two-room test pool, level-20
Squirtle and one Master Ball. Each gameplay command went through the normal
Telnet prompt. All 39 checks passed across 76 command events. The
[socket transcript](november-adventure-2026-12-05.json) records each character's
commands and responses, assertions, file hashes and fixture cleanup. Login
responses and terminal color sequences were removed from the retained copy.

| Player action | Observation |
| --- | --- |
| Enter `adventures`, browse the board, inspect and take Alpha Meadow | The board posted the survey and explained the reward policy. Taking it reserved a private room and pinned revision 2. |
| Go east at the fork and search the pond | The flooded burrows and uphill tracks pointed back to the fork and on to the Old Tree. |
| Choose the wild route, disconnect, reconnect and finish the battle | The same battle and encounter survived reconnect. The owner could inspect the survey during combat and resume it after the win. |
| Search the Old Tree and file the notes at the entrance | The first clear awarded one Potion. Leaving released the room and subsequent claims kept the total at one. |
| Take an immediate replay and concede to Surveyor Mina | The original loss counted as the optional encounter result. The survey still completed, with one Potion total. |
| Approach a wild Rattata and throw the fixture's Master Ball | The battle recorded capture, spent one ball and added one owned Rattata. |
| Choose wild again and use `+flee` | A successful escape recorded the original flee outcome. The survey remained active until the player left. |
| Fill the pool and try a third take | The third character received the full-pool response. A second account and a same-account sibling could not enter or observe the owner's private encounter. Leaving early freed a room for reuse without a reward. |
| Reconnect after the deadline | The character arrived at the Hall with board access and the expired room released. The harness advanced only this fixture run's stored deadline after disconnect. |

## Recovery and installation

The production-command tests used disposable PostgreSQL schemas. They captured
player messages and checked the resulting database rows after each operation.
Fault injection ran in these tests.

The focused Adventure and stale-state suite passed 126 tests. The PostgreSQL
runs passed 5 installer, 23 privacy, 12 battle lifecycle, 22 player-command
and 10 reward recovery tests. The separate Necrozma lifecycle suite passed
all 23 tests, including the stale pair review that previously failed hosted CI.

| Issue | Verification |
| --- | --- |
| #832 and #833 | Wild and NPC battle interlocks, original-result recovery, competing room and character reservations, same-account privacy and stale cleanup. Both issues were already closed. |
| #834 | First-clear and replay inventory, character authority, simultaneous claims, payout rollback and replay after a missed historical first-clear receipt. The original revision 1 run retained the entitlement. |
| #835 | Mission board discovery, canonical take and start commands, withdrawn offers, full capacity, and rollback after a move returned false or raised after arrival. |
| #836 | Fresh install, adoption of the old Hall, revision 1 to 2 upgrade, reapplication, interrupted install and concurrent installers. The active run, unpaid Potion, room identities, custom stock and unrelated exit survived the upgrade. |
| #837 | Rejected returns preserved the intended outcome and occupancy. A move that raised after arrival rolled back. Reconnect completed the return once. Offline expiry recorded a safe login location when the original Hall was missing. Delayed cleanup preserved the replacement run. |
| #838 and #839 | The versioned flood survey, its optional routes and the complete board-to-return loop were exercised on the candidate above. |

Run `tools/run_mandatory_tests.py` for the three offline suite orders. The
targeted SQL suites are `adventure_content_cases.py`, `adventure_privacy_cases.py`,
`adventure_lifecycle_cases.py`, `adventure_player_cases.py`, `recovery_cases.py`
and `necrozma_lifecycle_cases.py` under `tests/integration/`. Give them an
explicit disposable `PF2_TEST_POSTGRES_DSN`. The ordinary-player driver is
`tests/integration/adventure_socket_cases.py`.

The [PR checks](https://github.com/PokemonFusion/Fusion2/pull/959/checks) track hosted
qualification. Shared-world installation and an ordinary-player check on that
world are separate operational steps. See the [installation and return guide](../adventure-operations.md).
