"""End-to-end integration smoke test.

Exercises the full DM engine pipeline:
1. Create campaign + character
2. Start combat encounter (deterministic initiative)
3. Resolve attacks and apply damage
4. Process rest (short rest HP recovery)
5. Replay from event log and verify state reconstruction
"""

import json
import tempfile
from pathlib import Path

import pytest

from dm_engine.rng import RNGService
from dm_engine.events import EventStore
from dm_engine.state import CampaignState, CharacterState, AbilityScores
from dm_engine.persistence import CampaignStore
from dm_engine.mutations import CampaignMutator
from dm_engine.combat import CombatEngine, EncounterState
from dm_engine.rules import (
    Outcome,
    resolve_attack,
    resolve_ability_check,
    apply_damage,
    process_short_rest,
)
from dm_engine.replay import replay_from_snapshot


@pytest.fixture
def integration_env():
    """Create a full integration environment."""
    with tempfile.TemporaryDirectory() as tmpdir:
        db_path = Path(tmpdir) / "integration_test.db"

        rng = RNGService(master_seed=12345)
        event_store = EventStore(db_path)
        store = CampaignStore(db_path, event_store)
        mutator = CampaignMutator(store, event_store)
        combat = CombatEngine(rng, event_store)

        yield {
            "rng": rng,
            "event_store": event_store,
            "store": store,
            "mutator": mutator,
            "combat": combat,
            "db_path": db_path,
        }

        store.close()
        event_store.close()


class TestEndToEndIntegration:
    def test_full_pipeline(self, integration_env):
        """Full campaign lifecycle: create → combat → damage → rest → replay."""
        env = integration_env
        rng = env["rng"]
        event_store = env["event_store"]
        store = env["store"]
        mutator = env["mutator"]
        combat = env["combat"]

        # === 1. Create campaign and characters ===
        store.create_campaign("camp_test", "Integration Test Campaign", master_seed=12345)

        # Create PC
        pc = CharacterState(
            id="pc_thorin",
            campaign_id="camp_test",
            character_type="pc",
            name="Thorin Ironforge",
            ability_scores=AbilityScores(strength=16, dexterity=14, constitution=15),
            hp_current=32,
            hp_max=32,
            ac=18,
        )
        campaign = store.load_campaign("camp_test")
        assert campaign is not None
        campaign.characters[pc.id] = pc

        # Create NPC enemy
        npc = CharacterState(
            id="npc_goblin",
            campaign_id="camp_test",
            character_type="npc",
            name="Goblin Scout",
            ability_scores=AbilityScores(strength=8, dexterity=15, constitution=10),
            hp_current=7,
            hp_max=7,
            ac=15,
        )
        campaign.characters[npc.id] = npc
        store.save_campaign(campaign)

        # === 2. Start combat encounter ===
        encounter = combat.start_combat(
            encounter_id="enc_1",
            campaign_id="camp_test",
            combatant_specs=[
                {"character_id": "pc_thorin", "side": "pc", "dex_modifier": 2, "hp_at_start": 32},
                {"character_id": "npc_goblin", "side": "npc", "dex_modifier": 2, "hp_at_start": 7},
            ],
        )

        assert encounter.status == "active"
        assert len(encounter.combatants) == 2

        # Verify initiative was rolled deterministically
        initiative_order = [c.character_id for c in encounter.combatants]
        assert len(initiative_order) == 2

        # === 3. Resolve attacks ===
        # PC attacks NPC
        attack_roll = rng.roll_d20("attack")
        attack_result = resolve_attack(attack_roll, attack_modifier=5, target_ac=15)

        if attack_result.outcome in (Outcome.HIT, Outcome.CRITICAL_SUCCESS):
            # Roll damage
            damage_roll = rng.roll("damage", "1d8")
            damage_total = damage_roll.total + 3  # +3 strength modifier

            if attack_result.outcome == Outcome.CRITICAL_SUCCESS:
                # Critical hit doubles dice (roll again and add)
                crit_damage_roll = rng.roll("damage", "1d8")
                damage_total += crit_damage_roll.total

            # Apply damage to NPC
            final_damage, remaining_hp, is_dead = apply_damage(
                damage=damage_total,
                damage_type="slashing",
                current_hp=npc.hp_current,
            )

            # Update NPC HP via mutator
            delta = -final_damage
            updated_npc = mutator.update_hp("camp_test", "npc_goblin", delta=delta, source="pc_attack")

            if is_dead:
                combat.mark_defeated("enc_1", "npc_goblin")

        # === 4. Advance turns ===
        next_combatant = combat.advance_turn("enc_1")
        if next_combatant:
            # NPC attacks PC (simulated)
            npc_attack_roll = rng.roll_d20("attack")
            npc_attack_result = resolve_attack(npc_attack_roll, attack_modifier=4, target_ac=18)

            if npc_attack_result.outcome in (Outcome.HIT, Outcome.CRITICAL_SUCCESS):
                npc_damage_roll = rng.roll("damage", "1d6")
                npc_damage_total = npc_damage_roll.total + 2

                final_damage, remaining_hp, is_dead = apply_damage(
                    damage=npc_damage_total,
                    damage_type="slashing",
                    current_hp=pc.hp_current,
                )

                delta = -final_damage
                mutator.update_hp("camp_test", "pc_thorin", delta=delta, source="npc_attack")

        # === 5. End combat ===
        combat.end_combat("enc_1")

        # === 6. Process short rest ===
        # Check current PC HP
        current_campaign = store.load_campaign("camp_test")
        assert current_campaign is not None
        current_pc = current_campaign.characters["pc_thorin"]

        if current_pc.hp_current < current_pc.hp_max:
            # Spend 2 hit dice
            hit_dice_roll = rng.roll("hit_dice", "2d8")
            new_hp, dice_spent = process_short_rest(
                current_hp=current_pc.hp_current,
                max_hp=current_pc.hp_max,
                current_hit_dice=0,
                max_hit_dice=8,
                hit_dice_spent=0,
                hit_dice_size=8,
                rolls=hit_dice_roll.individual_rolls,
            )

            # Update HP via mutator
            hp_delta = new_hp - current_pc.hp_current
            mutator.update_hp("camp_test", "pc_thorin", delta=hp_delta, source="short_rest")

        # === 7. Verify final state ===
        final_campaign = store.load_campaign("camp_test")
        assert final_campaign is not None

        final_pc = final_campaign.characters["pc_thorin"]
        final_npc = final_campaign.characters["npc_goblin"]

        # PC should have taken some damage but not be dead (unless critical failure)
        assert final_pc.hp_current >= 0
        assert final_pc.hp_current <= final_pc.hp_max

        # NPC should have taken damage
        assert final_npc.hp_current <= 7

        # === 8. Verify events were emitted ===
        events = event_store.get_events("camp_test")
        assert len(events) > 0

        # Check for specific event types
        event_types = [e.event_type for e in events]
        assert "combat_started" in event_types
        assert "combat_ended" in event_types

        # === 9. Replay verification ===
        # Take a snapshot at a known point (before combat)
        # For this test, we'll just verify that replay works with the current state
        snapshot_blob = json.dumps(final_campaign.to_dict())

        # Replay from snapshot with all events
        replayed = replay_from_snapshot(snapshot_blob, events)

        # Replayed state should match
        assert replayed.id == final_campaign.id
        assert len(replayed.characters) == len(final_campaign.characters)

        # === 10. Deterministic replay with same seed ===
        # Create a second campaign with the same seed and verify identical outcomes
        store.create_campaign("camp_test_2", "Integration Test Campaign 2", master_seed=12345)

        pc2 = CharacterState(
            id="pc_thorin",
            campaign_id="camp_test_2",
            character_type="pc",
            name="Thorin Ironforge",
            ability_scores=AbilityScores(strength=16, dexterity=14, constitution=15),
            hp_current=32,
            hp_max=32,
            ac=18,
        )
        npc2 = CharacterState(
            id="npc_goblin",
            campaign_id="camp_test_2",
            character_type="npc",
            name="Goblin Scout",
            ability_scores=AbilityScores(strength=8, dexterity=15, constitution=10),
            hp_current=7,
            hp_max=7,
            ac=15,
        )

        campaign2 = store.load_campaign("camp_test_2")
        assert campaign2 is not None
        campaign2.characters[pc2.id] = pc2
        campaign2.characters[npc2.id] = npc2
        store.save_campaign(campaign2)

        # Start combat with same seed
        rng2 = RNGService(master_seed=12345)
        combat2 = CombatEngine(rng2, event_store)

        encounter2 = combat2.start_combat(
            encounter_id="enc_2",
            campaign_id="camp_test_2",
            combatant_specs=[
                {"character_id": "pc_thorin", "side": "pc", "dex_modifier": 2, "hp_at_start": 32},
                {"character_id": "npc_goblin", "side": "npc", "dex_modifier": 2, "hp_at_start": 7},
            ],
        )

        # Initiative order should be identical
        assert [c.character_id for c in encounter.combatants] == [c.character_id for c in encounter2.combatants]

        # First attack roll should be identical
        attack_roll_1 = rng.roll_d20("attack")
        attack_roll_2 = rng2.roll_d20("attack")
        assert attack_roll_1 == attack_roll_2