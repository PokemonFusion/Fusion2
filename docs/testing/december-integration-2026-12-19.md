# Local integration jobs · 2026-12-19

[Qualification and limitations](december-beta-2026-12-19.md). This inventory spans working-tree changes. Durations are elapsed seconds per initial process in a three-worker queue. A dash means no unittest total. The graph check uses SQLite memory. Rule and evolution jobs are pytest groups. The hosted run is separate.

Set the private loopback fixture DSN in `PF2_TEST_POSTGRES_DSN`. For each row use `python -B tests/integration/NAME.py`. The following exceptions give the command or environment.

- `adventure_migration_cases` requires `--approved` and explicit migration permission.
- `breeding_rule_cases` uses `python -B -m pytest -q tests/integration/breeding_rule_cases.py`.
- `evolution` uses `python -B -m pytest -q tests/evolution/test_evolution.py tests/evolution/test_evolution_conditions.py tests/evolution/test_evolve_command_safety.py tests/items/test_hold_command_safety.py tests/evolution/test_trade_held_evolution.py tests/ownership/test_trade_safety.py`.
- `item_stat_batch_cases@BATCH` runs the base script with `PF2_ITEM_SUPPORT_BATCH=BATCH`.
- The successful mint replacement took 499.58 seconds. Adventure reran after the retry message correction. Rechecks also include the final shop, sheet, Fusion and native audit changes.

| Script | First exit | Seconds | Verified exit | Latest unittest count |
| --- | ---: | ---: | ---: | ---: |
| `ability_item_cases` | 0 | 38.31 | 0 | 30 |
| `adventure_content_cases` | 0 | 12.39 | 0 | 5 |
| `adventure_lifecycle_cases` | 0 | 12.03 | 0 | 12 |
| `adventure_migration_cases` | 0 | 82.73 | 0 | — |
| `adventure_player_cases` | 1 | 20.34 | 0 | 22 |
| `adventure_privacy_cases` | 0 | 16.41 | 0 | 23 |
| `ai_action_cases` | 0 | 27.64 | 0 | 6 |
| `ai_scoring_cases` | 0 | 26.77 | 0 | 7 |
| `alcremie_cases` | 0 | 32.64 | 0 | 76 |
| `amp_reload_cases` | 0 | 2.05 | 0 | 7 |
| `battle_item_validation_cases` | 0 | 31.72 | 0 | 22 |
| `battle_recovery_cases` | 0 | 65.91 | 0 | 36 |
| `battle_recovery_food_cases` | 0 | 87.55 | 0 | 50 |
| `breeding_cases` | 0 | 23.14 | 0 | 13 |
| `breeding_rule_cases` | 0 | 3.77 | 0 | — |
| `capture_ether_cases` | 0 | 25.12 | 0 | 21 |
| `capture_pp_item_cases` | 0 | 27.28 | 0 | 16 |
| `cloud_gameplay_cases` | 0 | 31.2 | 0 | 9 |
| `communication_cases` | 0 | 35.0 | 0 | 19 |
| `contextual_evolution_cases` | 0 | 27.34 | 0 | 5 |
| `daycare_cases` | 0 | 32.03 | 0 | 11 |
| `egg_roster_cases` | 0 | 37.73 | 0 | 10 |
| `evolution` | 0 | 6.84 | 0 | — |
| `evolution_cases` | 0 | 12.48 | 0 | 28 |
| `field_berry_cases` | 0 | 30.72 | 0 | 26 |
| `field_food_cases` | 0 | 33.86 | 0 | 70 |
| `field_item_cases` | 0 | 23.92 | 0 | 23 |
| `field_training_cases` | 0 | 46.09 | 0 | 30 |
| `finite_item_supply_cases` | 0 | 96.58 | 0 | 100 |
| `flavor_snack_cases` | 0 | 29.55 | 0 | 28 |
| `fusion_cases` | 0 | 24.34 | 0 | 22 |
| `gym_content_cases` | 0 | 25.42 | 0 | 10 |
| `held_status_berry_cases` | 0 | 59.39 | 0 | 31 |
| `hyper_training_cases` | 0 | 42.75 | 0 | 31 |
| `incense_cases` | 0 | 94.02 | 0 | 40 |
| `item_availability_cases` | 0 | 23.62 | 0 | 32 |
| `item_medicine_and_hp_cases` | 0 | 97.91 | 0 | 52 |
| `item_next_action_cases` | 0 | 307.14 | 0 | 37 |
| `item_repair_cases` | 0 | 566.94 | 0 | 92 |
| `item_replenishment_cases` | 0 | 28.05 | 0 | 29 |
| `item_stat_batch_cases@stat-type-1` | 0 | 52.75 | 0 | 1 |
| `item_stat_batch_cases@stat-type-2` | 0 | 48.77 | 0 | 1 |
| `item_stat_batch_cases@stat-type-3` | 0 | 40.39 | 0 | 1 |
| `item_stat_batch_cases@stat-type-4` | 0 | 36.7 | 0 | 1 |
| `item_supply_cases` | 0 | 23.69 | 0 | 11 |
| `kubfu_cases` | 0 | 45.72 | 0 | 56 |
| `leader_crest_cases` | 0 | 80.44 | 0 | 29 |
| `legacy_berry_cases` | 0 | 44.17 | 0 | 26 |
| `legendary_item_cases` | 0 | 142.3 | 0 | 86 |
| `link_cord_cases` | 0 | 23.44 | 0 | 29 |
| `market_cases` | 0 | 35.84 | 0 | 20 |
| `memory_drive_theft_cases` | 0 | 342.78 | 0 | 258 |
| `migration_graph` | 0 | 2.92 | 0 | — |
| `mirror_herb_cases` | 0 | 48.44 | 0 | 7 |
| `multi_battle_cases` | 0 | 209.83 | 0 | 33 |
| `name_resolution_cases` | 0 | 20.49 | 0 | 8 |
| `native_stat_item_cases` | 0 | 72.67 | 0 | 52 |
| `nature_mint_migrations` | 1 | 23.92 | 0 | — |
| `necrozma_lifecycle_cases` | 0 | 39.3 | 0 | 24 |
| `necrozma_migrations` | 0 | 404.97 | 0 | — |
| `npc_prize_item_cases` | 0 | 57.11 | 0 | 15 |
| `nursery_next_three_cases` | 0 | 52.11 | 0 | 63 |
| `onboarding_cases` | 0 | 22.83 | 0 | 15 |
| `origin_primal_rusted_theft_cases` | 0 | 356.75 | 0 | 237 |
| `ownership_cases` | 0 | 27.22 | 0 | 23 |
| `ownership_migrations` | 0 | 278.81 | 0 | — |
| `peat_block_cases` | 0 | 72.77 | 0 | 29 |
| `placement_cases` | 0 | 22.28 | 0 | 20 |
| `plate_theft_cases` | 0 | 289.98 | 0 | 212 |
| `player_doubles_cases` | 0 | 41.36 | 0 | 10 |
| `pp_capacity_cases` | 0 | 20.17 | 0 | 37 |
| `production_gym_cases` | 0 | 34.86 | 0 | 10 |
| `progression_cases` | 0 | 30.28 | 0 | 11 |
| `rare_candy_cases` | 0 | 32.7 | 0 | 25 |
| `recovery_cases` | 0 | 29.19 | 0 | 10 |
| `recovery_migrations` | 0 | 185.22 | 0 | — |
| `reload_socket_cases` | 0 | 1.23 | 0 | — |
| `remaining_item_cases` | 0 | 10.12 | 0 | 8 |
| `remedy_recovery_cases` | 0 | 29.98 | 0 | 24 |
| `server_shutdown_cases` | 0 | 0.98 | 0 | 8 |
| `sheet_cases` | 0 | 22.03 | 0 | 16 |
| `shop_purchase_cases` | 0 | 19.98 | 0 | 16 |
| `smoke_ball_cases` | 0 | 28.59 | 0 | 17 |
| `soothe_bell_cases` | 0 | 24.77 | 0 | 6 |
| `status_item_cases` | 0 | 21.16 | 0 | 9 |
| `terastallization_cases` | 0 | 28.31 | 0 | 6 |
| `trade_cases` | 0 | 19.47 | 0 | 21 |
| `trade_held_cases` | 0 | 38.8 | 0 | 33 |
| `trainer_challenge_cases` | 0 | 35.0 | 0 | 10 |
| `training_finder_cases` | 0 | 32.08 | 0 | 8 |
| `training_grounds_cases` | 0 | 143.12 | 0 | 16 |
| `ui_cases` | 0 | 12.19 | 0 | 14 |
| `ultra_contention_cases` | 0 | 27.06 | 0 | 1 |
| `z_existing_sources_cases` | 0 | 101.14 | 0 | 34 |
| `z_next_six_sources_cases` | 0 | 665.05 | 0 | 94 |
| `z_special_sources_cases` | 0 | 293.72 | 0 | 102 |
