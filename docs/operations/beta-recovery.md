# Closed-beta recovery and economy review

Reviewed 2026-12-19 for #842, #843 and #848. See the
[December evidence](../testing/december-beta-2026-12-19.md) and
[restore procedure](beta-backup-restore.md). The commands below describe authority.
An inspection result alone never authorizes a repair.

## Incident procedure

1. Record UTC, code and content versions, incoming command, exact response, account and acting
   character IDs, location, operation ID and last successful step in a **private** case.
   Preserve the original input, affected receipts and before-state. Do not publish account details.
2. Inspect the selected database from a fresh process. Run `python -m django COMMAND` with
   the approved game settings and environment. Use a read-only role or read-only transaction
   for queries. Inspect rows by primary key, including absent rows. A cached sheet, slot number
   or display name alone cannot establish ownership. Repeat the read if writers are active.
   For Adventure occupancy run `python tools/audit_adventure_occupancy.py` with
   the intended PostgreSQL settings. Review held session IDs as well as errors.
3. Prefer a retry by the original authorized character. Compare the exact ID and terms again
   before proceeding. Record the result with a fresh database read, ordinary command and
   corresponding Hub fields. A historical receipt establishes the original outcome, even
   if later legitimate transactions changed the current owner, money or placement.
4. If a control or receipt disagrees, hold the affected operation and escalate to the owner.
   Require a reviewed target, authorization, operator note, backup, transactional fresh check
   and before/after evidence for any mutation. Stop on stale state. A new custodian, manual
   grant, inferred acceptance, clock edit, detached lock, deleted receipt or reset first clear
   is outside this procedure. Quarantine inconsistent records without rewriting them.

## Transition and recovery matrix

The last column names standalone scripts under `tests/integration/`. Run with a dedicated
PostgreSQL DSN only. Their injected failures, independent transactions and reconstruction
checks complement ordinary socket runs. Each row gives a stop condition for human review.

| State and read-only detection | Authorized action and verification | Conflict, interruption and evidence |
| --- | --- | --- |
| [Setup](onboarding.md) · `audit_pokemon_onboarding --character ID`, completion row, saved choices, starter or form UUID | Same character resumes `chargen` or selects the finished character with `goic NAME`. Confirm one completion and one grant. | Legacy completion, missing asset or incompatible grants need review. Never reopen setup to fix them. `onboarding_cases.py` |
| [Storage](pokemon-placement.md) · `audit_pokemon_placements`, trainer, storage, owned UUID, slot or box, mirrors, active moves, PP, item and reservations | Owner checks `+party` and `+box`, refreshes the choice and frees capacity before another move. Check item quantity, HP, status, PP and placement across reconnect. | No automatic move, release, repeated consumable or teach on uncertain commit. Inspect battle and transfer locks first. `placement_cases.py`, `progression_cases.py`, `capture_pp_item_cases.py` |
| Capture · `CaptureReceipt` by original encounter ID, `owned_id`, `EncounterPokemon`, battle ID, ball debit, trainer and placement | Resume the same saved battle/result. The capture service returns the recorded identity. Confirm one debit, one saved result, no surviving successful encounter and the correct destination or subsequent history. | Never reroll a catch or delete a temporary combatant to reconcile a mismatch. Check competing capture and last-slot writes in `placement_cases.py`. |
| [Trade](consent-trading.md) · `audit_pokemon_transfers --pending`, operation, party IDs, sealed assets, inspection, approvals, claim token and expiry | Correct recipient uses `+trade inspect ID` then `+trade accept ID` or `+trade decline ID`. A participant can `+trade cancel ID`. Compare both placements, held items, evolution and receipt after replay. | Expiry or counteroffer cannot imply acceptance. Inspect a changed token, cross-character approval or simultaneous Daycare attempt. `ownership_cases.py`, `trade_cases.py`, `trade_held_cases.py` |
| [Market](marketplace.md) · full `audit_pokemon_transfers`, listing, price, seller, buyer inspection, reservation and purchase identity | Buyer uses `+market inspect ID` and `+market buy ID`. Seller can `+market cancel ID` or reclaim expired claims with `+market mine`. Verify one payment and one destination. | Concurrent buy, cancel, expiry or relist must leave one outcome. Stop if balances, asset or participant history disagree. `market_cases.py` |
| [Personal Fusion](fusion-transitions.md) · `audit_fusion_state CHARACTER_ID`, active and unlocked IDs, kind, reservation and fingerprint | Owner uses the established form switch or unfuse route if consistent. For only the tool's supported invalid references, separately authorized staff can supply `--clear-invalid-references --fingerprint HASH --operator-note NOTE` to the same command. Reinspect identity, HP, PP and XP. | Changed fingerprints refuse. Orphaned reserved assets or mixed custody require a custody decision. A trainer's form and a [native pair](necrozma-combination.md) have different ownership rules. `fusion_cases.py` |
| Native pairs · placement and transfer audits, combination ID, two owned UUIDs and saved resource rows | Check the active host and combined partner against the original move and PP resources. Confirm both remain owned. | Missing resource history is a blocker. Do not fabricate PP or separate a pair as a repair. `necrozma_lifecycle_cases.py` |
| [Daycare](daycare.md) · `audit_pokemon_daycare --active` or `--entry ID`, stay, parent, fee and lock | Owner checks `+daycare`, resolves the cycle first, then `+daycare retrieve ID`. Verify one fee, one receipt and one party or box destination. | Full capacity or active breeding leaves the stay intact. A conflicting trade or market reservation requires review. `daycare_cases.py` |
| [Breeding](breeding.md) · `audit_pokemon_breeding --cycle ID`, parent stays, plan, egg UUID and deadlines | Origin may `+breed collect ID` or `+breed cancel ID` before collection. Current owner uses `+breed hatch EGG_ID` when ready. Verify stable identity, ownership, cooldown and single fee. | A transfer can change hatch authority. Never recreate a released egg or substitute a different plan. `breeding_cases.py`, `egg_roster_cases.py` |
| Battle · `BattleRewards.stored_attribute(character, "battle_id")`, registry, saved session, controller, party, turn choices, rooms and encounter ID | Reconnect the same character. Use `+status`. For a failed placed-trainer launch use `+challenge/retry`. Verify the same team, PP, HP, status, transformation, choices and room before resuming. | A stale pointer is insufficient proof that the battle ended. Preserve active or newer IDs, including room and trainer locks. `recovery_cases.py`, `trainer_challenge_cases.py`, `terastallization_cases.py`, `multi_battle_cases.py` |
| Battle and gym earnings · `BattleRewards.pending(character)`, event key, battle UUID and payload, `GymVictory` ID, badge and claimed time | Earning character runs `+battle/retry` and `+gym claim`. Verify original amount, inventory, badge and terminal markers after repeat. | Fix capacity first. Never pay directly or restart a battle to replace an entitlement. `battle_recovery_cases.py`, `gym_content_cases.py` |
| [Adventure](../adventure-operations.md) · `+adventureadmin/list`, `+adventureadmin/info ID`, `AdventureSession`, template revision, player, room, `holds_instance`, linked battle and participation | Player uses `+adventure/status`, `+adventure/retry` for pending result, `+adventure/leave` for pending return and `+adventure/claim` for the original first clear. Check position, result, item and occupancy separately. | A completed run can still occupy its room. Failed movement keeps the claim. No cleanup of an active battle or newer lease. Inspect contradictory occupants before any admin return. `adventure_privacy_cases.py`, `adventure_content_cases.py`, `adventure_socket_cases.py` |
| Store · room ID, authored item, latest offer, trainer wallet, bag and stock | Check `+inventory` and `+sheet`. Reopen `+store` after a changed offer. A new order is a separate transaction. | A lost response needs reconciliation before resubmission. Confirm equal and opposite stock/bag deltas, one matching payment and no partial write. `shop_purchase_cases.py` |

## Economy and abuse register

| Source or sink | Actual boundary and release decision |
| --- | --- |
| Onboarding, training and progression | Starter or personal form is a one-time character grant. Inspect persisted completion and progression before retry. Training uses installed facilities, inventory and per-character state. Catalog entries or staff-only item creation are not player supply. |
| Battles | Ordinary wild and trainer wins can advance progress. PvP is not a repeat XP source. Placed trainer prizes are keyed to a battle and can pay on a **new** win. Qualifying Amulet Coin or Luck Incense caps at one doubling. A placement can allow zero cooldown. Audit every enabled NPC, team, reward, rest interval and healing access before opening. |
| Gym and Adventure | Verify Tempo challenge and rematch eligibility using `+gym check tempo_gym`. A win has a 24-hour rematch delay. Check the badge receipt before retry. Alpha Meadow v2 charges no entry fee and has no replay cooldown. Encounter payouts are disabled. One first-clear Potion survives a failed claim. Replays do not grant another. Captures still consume balls. |
| Supply | Inspect actual room flags, price, quantity, purchase-only restrictions and replenishment source. Only explicitly priced, participating counters accept resale, paying floor of half the unit price when positive. Compare *across* sites before release. Reject repeatable buy-low/sell-high loops, unlimited zero-cost stock and short-cooldown prize routes until reviewed. |
| Transfers | Trade consent expires after 15 minutes. Listing prices are 1 through 1,000,000 for 24 hours with no fee or tax. The same character cannot buy its listing. Check both wallets including the 2,147,483,647 ceiling, bag, held item, ownership and released reservation. |
| Daycare and eggs | One 100 deposit per stay, free retrieval, 500 per cycle, 30 minutes to collect, 20 more to hatch, 24 hours per parent from start. Cancelling retains fee and cooldown. No passive Daycare XP. |

**Confirmed and fixed in this candidate.** At a 300 Potion counter, `+store` → `2` →
`Potion 1` with an injected exception immediately after the real SQL credit restored
the item while changing 200000 to 200150. An unpriced Ether was consumed for zero and
became free stock. A 300 offer edited to 600 after display still settled in both
directions. Regressions check unchanged state after failed credit, failed stock write,
outer rollback, overflow and stale room, character or price. Competing sellers of one
copy get one payment. The menu announces the accepted keys and current resale terms.

**Hold for target review.** A fixture NPC with a 30-second rest paid 51 on each of two
separate wins. This is a repeatable source, distinct from duplicate delivery of one
result. Do not infer a sustainable money supply from receipt tests. The owner must
approve the installed earning rates and compare all shop prices, restocks and payouts.
No shared NPC, price, cooldown, reward policy or global economy limit was changed.
