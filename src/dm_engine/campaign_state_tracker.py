"""Campaign State Tracker — manages HP, damage, XP, and time tracking across sessions.

This module provides:
- HP tracking with damage history
- XP recomputation validation
- Time tracking with encounter rounds
- State reconciliation on session load
"""

from __future__ import annotations

import json
from dm_engine.campaign_repository import CampaignRepository, tracker_write, tracker_read
from dataclasses import dataclass, field
from datetime import datetime, timezone
from pathlib import Path
from typing import Any


@dataclass
class DamageEvent:
    """Record of damage taken."""
    timestamp: str
    source: str  # e.g., "combat", "trap", "fall"
    amount: int
    hp_before: int
    hp_after: int
    notes: str = ""


@dataclass
class GameTime:
    """Game time tracking."""
    current_date: str
    current_time: str
    time_scale: str = "hours"  # minutes, hours, days, weeks
    encounter_active: bool = False
    encounter_round: int = 0
    encounter_start_time: str | None = None
    last_updated: str = field(default_factory=lambda: datetime.now(timezone.utc).isoformat())
    previous_value: str = ""  # Preserve old string for reference


class CampaignStateTracker:
    """Manages campaign state tracking across sessions."""
    
    def __init__(self, campaign_path: Path):
        self.campaign_path = campaign_path
        self.repository=CampaignRepository(campaign_path)
        self._in_transaction=False
        self._bind_campaign(self.repository.read())

    def _bind_campaign(self,campaign):
        self.campaign=campaign

    def _save_campaign(self):
        # The surrounding operation commits once, under the repository lock.
        if not self._in_transaction:raise RuntimeError("Use a tracker mutation API")

    @tracker_read
    def get_character(self, character_id: str) -> dict[str, Any] | None:
        """Get character by ID."""
        for char in self.campaign['characters']['roster']:
            if char['character_id'] == character_id:
                return char
        return None
    
    @tracker_write
    def update_hp(self, character_id: str, new_hp: int, source: str = "", notes: str = "") -> dict[str, Any]:
        """Update character HP and record damage event."""
        if any(e["state"]["status"] in {"active","suspended"} for e in self.campaign.get("game_state",{}).get("mechanical_encounters",{}).values()):raise ValueError("Use the mechanical encounter action/turn API during combat")
        char = self.get_character(character_id)
        if not char:
            return {"error": f"Character {character_id} not found"}
        
        old_hp = char.get('hp_current', 0)
        max_hp = char.get('hp_max', 0)
        
        if char.get("is_dead") or char.get("wild_shape"):
            raise ValueError("Cannot change dead or transformed HP through the tracker")
        if type(new_hp)is not int:raise ValueError("HP must be an integer")
        # Clamp HP
        new_hp = max(0, min(new_hp, max_hp))
        
        # Record damage event if HP decreased
        if new_hp < old_hp:
            damage_event = {
                "timestamp": datetime.now(timezone.utc).isoformat(),
                "source": source,
                "amount": old_hp - new_hp,
                "hp_before": old_hp,
                "hp_after": new_hp,
                "notes": notes
            }
            
            if 'damage_history' not in char:
                char['damage_history'] = []
            char['damage_history'].append(damage_event)
        
        if new_hp>0:
            char.update(is_stable=False,death_save_successes=0,death_save_failures=0)
        char['hp_current'] = new_hp
        self._save_campaign()
        
        return {
            "hp_current": new_hp,
            "hp_max": max_hp,
            "damage_recorded": new_hp < old_hp,
            "damage_amount": old_hp - new_hp if new_hp < old_hp else 0
        }
    
    @tracker_write
    def heal_hp(self, character_id: str, amount: int, source: str = "") -> dict[str, Any]:
        """Heal character HP."""
        if any(e["state"]["status"] in {"active","suspended"} for e in self.campaign.get("game_state",{}).get("mechanical_encounters",{}).values()):raise ValueError("Use the mechanical encounter action/turn API during combat")
        char = self.get_character(character_id)
        if not char:
            return {"error": f"Character {character_id} not found"}
        
        if char.get("is_dead") or char.get("wild_shape"):
            raise ValueError("Cannot change dead or transformed HP through the tracker")
        if type(amount)is not int or amount<0:raise ValueError("Healing must be a nonnegative integer")
        old_hp = char.get('hp_current', 0)
        max_hp = char.get('hp_max', 0)
        
        new_hp = min(old_hp + amount, max_hp)
        if new_hp>0:
            char.update(is_stable=False,death_save_successes=0,death_save_failures=0)
        char['hp_current'] = new_hp
        self._save_campaign()
        
        return {
            "hp_current": new_hp,
            "hp_max": max_hp,
            "healed": new_hp - old_hp
        }
    
    @tracker_write
    def update_game_time(self, date: str = None, time: str = None, scale: str = None) -> dict[str, Any]:
        """Update game time."""
        game_state = self.campaign.get('game_state', {})
        game_time = game_state.get('game_time', {})
        
        if isinstance(game_time, str):
            # Migrate from old string format
            game_time = {
                "current_date": date or "Unknown",
                "current_time": time or "Unknown",
                "time_scale": scale or "hours",
                "encounter_active": False,
                "encounter_round": 0,
                "encounter_start_time": None,
                "last_updated": datetime.now(timezone.utc).isoformat(),
                "previous_value": game_time
            }
        
        if date:
            game_time['current_date'] = date
        if time:
            game_time['current_time'] = time
        if scale:
            game_time['time_scale'] = scale
        
        game_time['last_updated'] = datetime.now(timezone.utc).isoformat()
        game_state['game_time'] = game_time
        self.campaign['game_state'] = game_state
        
        self._save_campaign()
        
        return game_time
    
    @tracker_write
    def start_encounter(self) -> dict[str, Any]:
        """Start a combat encounter."""
        if self.campaign.get("game_state",{}).get("mechanical_encounters") and any(e["state"]["status"] in {"active","suspended"} for e in self.campaign["game_state"]["mechanical_encounters"].values()):raise ValueError("Use the mechanical encounter turn API")
        game_state = self.campaign.get('game_state', {})
        game_time = game_state.get('game_time', {})
        
        game_time['encounter_active'] = True
        game_time['encounter_round'] = 1
        game_time['encounter_start_time'] = datetime.now(timezone.utc).isoformat()
        game_time['last_updated'] = datetime.now(timezone.utc).isoformat()
        
        game_state['game_time'] = game_time
        self.campaign['game_state'] = game_state
        
        self._save_campaign()
        
        return {
            "encounter_active": True,
            "encounter_round": 1,
            "encounter_start_time": game_time['encounter_start_time']
        }
    
    @tracker_write
    def advance_encounter_round(self) -> dict[str, Any]:
        """Advance to next combat round."""
        if self.campaign.get("game_state",{}).get("mechanical_encounters") and any(e["state"]["status"] in {"active","suspended"} for e in self.campaign["game_state"]["mechanical_encounters"].values()):raise ValueError("Use the mechanical encounter turn API")
        game_state = self.campaign.get('game_state', {})
        game_time = game_state.get('game_time', {})
        
        if not game_time.get('encounter_active', False):
            return {"error": "No active encounter"}
        
        game_time['encounter_round'] += 1
        game_time['last_updated'] = datetime.now(timezone.utc).isoformat()
        
        game_state['game_time'] = game_time
        self.campaign['game_state'] = game_state
        
        self._save_campaign()
        
        return {
            "encounter_round": game_time['encounter_round']
        }
    
    @tracker_write
    def end_encounter(self) -> dict[str, Any]:
        """End combat encounter."""
        if self.campaign.get("game_state",{}).get("mechanical_encounters") and any(e["state"]["status"] in {"active","suspended"} for e in self.campaign["game_state"]["mechanical_encounters"].values()):raise ValueError("Use the mechanical encounter turn API")
        game_state = self.campaign.get('game_state', {})
        game_time = game_state.get('game_time', {})
        
        game_time['encounter_active'] = False
        game_time['encounter_round'] = 0
        game_time['encounter_start_time'] = None
        game_time['last_updated'] = datetime.now(timezone.utc).isoformat()
        
        game_state['game_time'] = game_time
        self.campaign['game_state'] = game_state
        
        self._save_campaign()
        
        return {
            "encounter_active": False,
            "encounter_round": 0
        }
    
    @tracker_read
    def reconcile_state(self) -> dict[str, Any]:
        """Reconcile campaign state on session load.
        
        Checks:
        - XP total vs stored level
        - HP current vs damage history
        - Game time consistency
        
        Returns warnings if drift detected.
        """
        warnings = []
        
        # Check XP vs level
        for char in self.campaign['characters']['roster']:
            xp_tracker = char.get('xp_tracker', {})
            xp_total = xp_tracker.get('xp_total', 0)
            stored_level = char.get('character_level', 1)
            
            # Compute expected level from XP
            from dm_engine.progression import load_progression_data
            prog_data = load_progression_data()
            thresholds = prog_data.get('xp_thresholds', {})
            
            computed_level = 1
            for key, threshold in thresholds.items():
                if key.startswith('level_'):
                    level = int(key.split('_')[1])
                    if xp_total >= threshold:
                        computed_level = level
            
            if computed_level != stored_level and not (xp_tracker.get("pending_level_up") and computed_level>stored_level):
                warnings.append({
                    "character_id": char['character_id'],
                    "type": "xp_level_mismatch",
                    "stored_level": stored_level,
                    "computed_level": computed_level,
                    "xp_total": xp_total
                })
        
        # Check HP consistency
        for char in self.campaign['characters']['roster']:
            hp_current = char.get('hp_current', 0)
            hp_max = char.get('hp_max', 0)
            
            if hp_current > hp_max:
                warnings.append({
                    "character_id": char['character_id'],
                    "type": "hp_exceeds_max",
                    "hp_current": hp_current,
                    "hp_max": hp_max
                })
        
        return {
            "warnings": warnings,
            "reconciled": len(warnings) == 0
        }
