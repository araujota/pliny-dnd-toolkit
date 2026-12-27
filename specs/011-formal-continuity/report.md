# Continuity acceptance record

All fixtures use disposable campaigns. Reproduce with `uv run python -m pytest -q tests/test_formal_continuity.py`. The shell tests spawn a separate process for each bridge request. No model account, live campaign or external relay is required.

| Handoff case | Executable coverage in test_formal_continuity.py |
| --- | --- |
| One PC's secret stays private | test_aliases_and_filters, test_private_narration_respects_actual_knowledge |
| Cover story only | test_bridge, test_skill_and_discovery_examples |
| Corrections preserve old belief | test_as_of_and_knowledge |
| Regeneration reuses mechanics | test_delivery_regeneration, test_shell_renewal_and_roll_gate |
| Renaming cannot reroll | test_dice, test_correction_and_rollback |
| Hidden reveal preserves the result | test_dice, test_tied_initiative_locks for actor attribution |
| Stale intent is refused | test_stale_after_world_change |
| Filter before scoring and report mandatory overflow | test_aliases_and_filters, test_migration_and_context |
| Audience-specific catch-up | test_aliases_and_filters, test_private_narration_respects_actual_knowledge |
| Durable choices across restarts | test_pending_restart across nine kinds, test_shell_renewal_and_roll_gate |
| Visible compensation preserves delivery history | test_delivery_regeneration |
| Relay disconnect after publication | test_host_mirror and tests/test_multiplayer_guard.py |

## Scope and interpretation

The [handoff](pliny-formal-continuity-spec-2026-12-26.md) is preserved verbatim. Its original proposal status is historical. The [runtime contract](../../docs/CAMPAIGN_AUTHORITY.md) describes migration, trust and historical membership. Events are stored with the existing revisioned snapshot. Hash chaining was optional and omitted. Any evidence or prose still requires host judgment. Dice locks cover mechanical dice on the engine's named streams. Random generator choices such as selecting a loot table entry remain part of the committed result.

The Muse procedure uses the shared shell decisions and delivery commands. Telegram tests use a simulated relay, including uncertain publication and restart. Nothing was posted externally. No external-model adherence or live service availability is inferred from these tests.

## Verification

- 25 continuity tests including executable skill examples, discovery ranking and fresh-process roll-gate play.
- 1,040 tests in the extended combat, custody, agent, check, host and continuity run. After final discovery changes, 135 tests passed across the six affected bridge, check, custody, host and continuity modules. These counts overlap.
- Rules data, generated operations, skill mirrors and strict OpenSpec validation passed. Ruff checks passed for the new Python modules and continuity tests.
- Repository-wide regression run passed all 3,823 cases collected at launch. Four additional cases and late refinements were covered in the subsequent targeted runs.
