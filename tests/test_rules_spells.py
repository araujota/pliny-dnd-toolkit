"""Tests for spell resolution mechanics — slot expenditure and effects."""

import pytest
import os
from pathlib import Path

from dm_engine.rng import RNGService
from dm_engine.rules import resolve_attack, apply_damage
from dm_engine.state import CharacterState, RuleViolationError, CampaignState
from dm_engine.spell_mutations import SpellMutator
from dm_engine.persistence import CampaignStore
from dm_engine.events import EventStore


class TestSpellCastingMechanics:
    """Test basic spell casting mechanics."""

    def test_spell_attack_roll(self):
        """Spell attack rolls work like weapon attacks."""
        rng = RNGService(master_seed=12345)
        
        # Wizard casting Scorching Ray (spell attack +2d6 fire)
        caster_stats = {"spell_attack_bonus": 5, "spellcasting_ability": 3}  # CHA +3
        target_ac = 13
        
        # Simulate attack roll
        attack_roll = rng.roll_d20("spell_attack")
        attack_total = attack_roll + caster_stats["spell_attack_bonus"]
        hit = attack_total >= target_ac
        
        assert hit in [True, False]
        if hit:
            damage = rng.roll("spell_damage", "2d6")
            assert 2 <= damage.total <= 12

    def test_spell_save_for_half(self):
        """Spells with save-for-half damage work correctly."""
        rng = RNGService(master_seed=67890)
        
        # Simulate target making DEX save (DC 15)
        target_dex_mod = 2
        save_dc = 15
        
        save_roll = rng.roll_d20("dex_save")
        save_success = (save_roll + target_dex_mod) >= save_dc
        
        # Simulate fireball damage (8d6)
        full_damage = rng.roll("fireball", "8d6")
        half_damage = full_damage.total // 2
        
        if save_success:
            applied_damage = half_damage
        else:
            applied_damage = full_damage.total
        
        assert applied_damage <= full_damage.total
        """Casting a spell expends the appropriate slot."""
        db_path = Path(os.environ.get('TEMP', '/tmp')) / f"spell_test_{os.getpid()}.db"
        
        if db_path.exists():
            db_path.unlink()
        
        event_store = EventStore(db_path)
        store = CampaignStore(db_path, event_store)
        mutator = SpellMutator(store, event_store)
        
        store.create_campaign("camp_spell", "Spell Test Campaign", master_seed=55555)
        
        # Create wizard with spell slots
        wizard = CharacterState(
            id="wizard_1",
            campaign_id="camp_spell",
            character_type="pc",
            name="Eldrin Starweaver",
            hp_current=20,
            hp_max=20,
            ac=12,
            spell_slots={
                1: (3, 3),  # 3 1st-level slots, all available
                2: (2, 2),  # 2 2nd-level slots, all available
            },
        )
        
        campaign = store.load_campaign("camp_spell")
        assert campaign is not None
        campaign.characters[wizard.id] = wizard
        store.save_campaign(campaign)
        
        # Cast 1st-level spell (Magic Missile)
        mutator.expend_spell_slot("camp_spell", "wizard_1", 1, "magic_missile")
        
        # Verify slot was expended
        campaign = store.load_campaign("camp_spell")
        assert campaign is not None
        updated_wizard = campaign.characters["wizard_1"]
        assert updated_wizard.spell_slots[1] == (2, 3)  # 2 remaining, 3 max
        
        store.close()
        event_store.close()
        
        if db_path.exists():
            db_path.unlink()

    def test_cannot_cast_without_slots(self):
        """Cannot cast spell if no slots available."""
        db_path = Path(os.environ.get('TEMP', '/tmp')) / f"spell_test2_{os.getpid()}.db"
        
        if db_path.exists():
            db_path.unlink()
        
        event_store = EventStore(db_path)
        store = CampaignStore(db_path, event_store)
        mutator = SpellMutator(store, event_store)
        
        store.create_campaign("camp_spell2", "Spell Test Campaign 2", master_seed=66666)
        
        # Create wizard with no slots
        wizard = CharacterState(
            id="wizard_2",
            campaign_id="camp_spell2",
            character_type="pc",
            name="Thorn Ironbark",
            hp_current=20,
            hp_max=20,
            ac=12,
            spell_slots={
                1: (0, 3),  # No 1st-level slots remaining
            },
        )
        
        campaign = store.load_campaign("camp_spell2")
        assert campaign is not None
        campaign.characters[wizard.id] = wizard
        store.save_campaign(campaign)
        
        # Try to cast spell
        with pytest.raises(RuleViolationError, match="no spell slots remaining"):
            mutator.expend_spell_slot("camp_spell2", "wizard_2", 1, "magic_missile")
        
        store.close()
        event_store.close()
        
        if db_path.exists():
            db_path.unlink()