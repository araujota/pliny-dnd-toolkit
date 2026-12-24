"""
XP and Leveling System for dm-engine.

Provides:
- XP tracking per character
- XP award calculation (combat, checks, narrative, milestones)
- Level-up detection and prompt logic
- Stat increase / subclass selection prompts at appropriate levels
- Level-up application (HP, hit dice, features, proficiency bonus)
"""
from __future__ import annotations

import json
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

# ---------------------------------------------------------------------------
# Data loading
# ---------------------------------------------------------------------------

_RULES_DIR = Path(__file__).resolve().parent.parent.parent / "data" / "rules"


def load_progression_data() -> dict[str, Any]:
    """Load progression.json from the rules data directory."""
    path = _RULES_DIR / "progression.json"
    if path.exists():
        with open(path, "r", encoding="utf-8") as f:
            return json.load(f)
    return {}


def load_classes_data() -> dict[str, Any]:
    """Load classes.json from the rules data directory."""
    path = _RULES_DIR / "classes.json"
    if path.exists():
        with open(path, "r", encoding="utf-8") as f:
            return json.load(f)
    return {}


# ---------------------------------------------------------------------------
# XP Award Types
# ---------------------------------------------------------------------------

@dataclass
class XPAward:
    """Represents a single XP award event."""
    source: str  # "combat", "check", "narrative", "milestone"
    category: str  # e.g. "deadly", "critical", "major_discovery"
    base_xp: int
    multiplier: float = 1.0
    description: str = ""
    
    @property
    def total_xp(self) -> int:
        return int(self.base_xp * self.multiplier)


@dataclass
class CombatAward:
    """Combat encounter XP award."""
    enemy_count: int
    enemy_cr: float  # Challenge rating equivalent
    resolution: str  # "non_lethal", "diplomatic", "stealth", "combat"
    party_size: int = 1
    
    def calculate(self) -> XPAward:
        data = load_progression_data()
        awards = data.get("xp_awards", {}).get("combat", {})
        scaling = awards.get("scaling", {})
        adjustments = awards.get("adjustments", {})
        
        # Determine difficulty based on CR and enemy count
        total_cr = self.enemy_count * self.enemy_cr
        if total_cr <= 0.5:
            difficulty = "trivial"
        elif total_cr <= 1.0:
            difficulty = "easy"
        elif total_cr <= 2.0:
            difficulty = "medium"
        elif total_cr <= 4.0:
            difficulty = "hard"
        elif total_cr <= 8.0:
            difficulty = "deadly"
        else:
            difficulty = "boss"
        
        base_xp = scaling.get(difficulty, 25)
        # Map resolution to adjustment key (add _resolution suffix)
        adjustment_key = f"{self.resolution}_resolution" if self.resolution != "combat" else "combat"
        multiplier = adjustments.get(adjustment_key, 1.0)
        
        # Group combat bonus
        if self.party_size > 1:
            multiplier *= adjustments.get("group_combat", 1.0)
        
        return XPAward(
            source="combat",
            category=difficulty,
            base_xp=base_xp,
            multiplier=multiplier,
            description=f"Defeated {self.enemy_count} enemies (CR {self.enemy_cr}) via {self.resolution}"
        )


@dataclass
class CheckAward:
    """Ability check XP award."""
    dc: int
    roll: int
    modifier: int
    nat_20: bool = False
    nat_1: bool = False
    group_check: bool = False
    was_leader: bool = False
    story_impact: str = "routine"  # routine, challenging, important, critical, milestone
    
    def calculate(self) -> XPAward:
        data = load_progression_data()
        awards = data.get("xp_awards", {}).get("checks", {})
        scaling = awards.get("scaling", {})
        modifiers = awards.get("modifiers", {})
        
        # Base XP based on story impact
        base_xp = scaling.get(self.story_impact, 5)
        
        # Determine success margin
        total = self.roll + self.modifier
        margin = total - self.dc
        
        multiplier = 1.0
        
        # Natural 20 bonus
        if self.nat_20:
            multiplier *= modifiers.get("nat_20", 2.0)
        
        # Natural 1 penalty
        if self.nat_1:
            multiplier *= modifiers.get("nat_1", 0.0)
        
        # Success by 5+ bonus
        if margin >= 5:
            multiplier *= modifiers.get("success_by_5_plus", 1.5)
        
        # Group check leader bonus
        if self.group_check and self.was_leader:
            multiplier *= modifiers.get("group_check_leader", 1.25)
        
        return XPAward(
            source="check",
            category=self.story_impact,
            base_xp=base_xp,
            multiplier=multiplier,
            description=f"DC {self.dc} check (rolled {self.roll}, total {total}) - {self.story_impact}"
        )


@dataclass
class NarrativeAward:
    """Narrative progress XP award."""
    category: str  # minor_discovery, major_discovery, plot_twist, arc_conclusion, campaign_milestone
    subcategory: str = ""  # information_gained, relationship_built, location_explored, etc.
    npc_involved: str = ""
    faction_involved: str = ""
    
    def calculate(self) -> XPAward:
        data = load_progression_data()
        awards = data.get("xp_awards", {}).get("narrative", {})
        scaling = awards.get("scaling", {})
        
        base_xp = scaling.get(self.category, 10)
        
        desc_parts = [self.category.replace("_", " ")]
        if self.subcategory:
            desc_parts.append(f"({self.subcategory.replace('_', ' ')})")
        if self.npc_involved:
            desc_parts.append(f"NPC: {self.npc_involved}")
        if self.faction_involved:
            desc_parts.append(f"Faction: {self.faction_involved}")
        
        return XPAward(
            source="narrative",
            category=self.category,
            base_xp=base_xp,
            multiplier=1.0,
            description=" ".join(desc_parts)
        )


@dataclass
class MilestoneAward:
    """Milestone XP award."""
    type: str  # session_completion, arc_completion, chapter_completion, campaign_completion
    
    def calculate(self) -> XPAward:
        data = load_progression_data()
        awards = data.get("xp_awards", {}).get("milestones", {})
        scaling = awards.get("scaling", {})
        
        base_xp = scaling.get(self.type, 100)
        
        return XPAward(
            source="milestone",
            category=self.type,
            base_xp=base_xp,
            multiplier=1.0,
            description=f"Milestone: {self.type.replace('_', ' ')}"
        )


# ---------------------------------------------------------------------------
# XP Tracker
# ---------------------------------------------------------------------------

@dataclass
class XPTracker:
    """Tracks XP accumulation and leveling for a character."""
    character_id: str
    xp_total: int = 0
    level: int = 1
    pending_level_up: bool = False
    pending_level_up_from: int = 0
    stat_increases_available: int = 0
    subclass_selection_available: bool = False
    subclass_selected: str | None = None
    history: list[dict[str, Any]] = field(default_factory=list)
    
    def __post_init__(self):
        self._load_thresholds()
    
    _thresholds: dict[int, int] = field(default_factory=dict, init=False, repr=False)
    
    def _load_thresholds(self):
        data = load_progression_data()
        thresholds = data.get("xp_thresholds", {})
        self._thresholds = {}
        for key, value in thresholds.items():
            if key.startswith("level_"):
                level = int(key.split("_")[1])
                self._thresholds[level] = value
    
    def add_xp(self, award: XPAward) -> dict[str, Any]:
        """Add XP from an award. Returns status dict with level-up info."""
        xp_gained = award.total_xp
        self.xp_total += xp_gained
        
        # Record in history
        self.history.append({
            "source": award.source,
            "category": award.category,
            "xp_gained": xp_gained,
            "description": award.description,
            "total_xp": self.xp_total,
        })
        
        # Check for level up
        new_level = self._calculate_level()
        level_up_info = None
        
        if new_level > self.level:
            levels_gained = new_level - self.level
            if not self.pending_level_up:self.pending_level_up_from = self.level
            self.level = new_level
            self.pending_level_up = True
            level_up_info = {
                "levels_gained": levels_gained,
                "new_level": new_level,
                "previous_level": self.pending_level_up_from,
                "stat_increases_available": self._count_stat_increases(
                    self.pending_level_up_from, new_level
                ),
                "subclass_selection_available": self._check_subclass_selection(
                    self.pending_level_up_from, new_level
                ),
            }
        
        return {
            "xp_gained": xp_gained,
            "xp_total": self.xp_total,
            "level": self.level,
            "level_up": level_up_info,
            "pending_level_up": self.pending_level_up,
        }
    
    def _calculate_level(self) -> int:
        """Calculate current level based on XP total."""
        level = 1
        for lvl in sorted(self._thresholds.keys(), reverse=True):
            if self.xp_total >= self._thresholds[lvl]:
                level = lvl
                break
        return level
    
    def _count_stat_increases(self, from_level: int, to_level: int) -> int:
        """Count how many stat increases are available between levels."""
        data = load_progression_data()
        stat_levels = data.get("leveling_rules", {}).get("stat_increase_levels", [])
        count = 0
        for lvl in range(from_level + 1, to_level + 1):
            if lvl in stat_levels:
                count += 1
        return count
    
    def _check_subclass_selection(self, from_level: int, to_level: int) -> bool:
        """Check if a subclass selection is available between levels."""
        data = load_progression_data()
        subclass_levels = data.get("leveling_rules", {}).get("subclass_selection_levels", {})
        # This would need the character's class to check properly
        # For now, return False - will be handled by the level-up prompt system
        return False
    
    def apply_level_up(self, character_class: str) -> dict[str, Any]:
        """Apply level-up changes. Returns the changes made."""
        if not self.pending_level_up:
            return {"error": "No pending level up"}
        
        data = load_progression_data()
        classes_data = load_classes_data()
        
        # Get class data
        class_key = None
        for key, class_info in classes_data.get("classes", {}).items():
            if key == character_class.lower() or class_info.get("base_id") == character_class.lower():
                class_key = key
                break
        
        if not class_key and character_class in classes_data.get("new_classes", {}):
            class_key = character_class
        
        hit_dice_size = data.get("leveling_rules", {}).get("hit_dice_progression", {}).get(class_key, "d8")
        
        # Parse hit dice size
        hd_size = int(hit_dice_size.replace("d", ""))
        
        changes = {
            "old_level": self.pending_level_up_from,
            "new_level": self.level,
            "hit_dice_size": hit_dice_size,
            "hp_gained": hd_size,  # Average HP per level
            "stat_increases": self._count_stat_increases(self.pending_level_up_from, self.level),
            "subclass_selection": self._check_subclass_selection(self.pending_level_up_from, self.level),
        }
        
        self.pending_level_up = False
        self.pending_level_up_from = 0
        return changes
    
    def get_level_up_prompt(self, character_class: str) -> dict[str, Any]:
        """Get the prompt data for a level-up conversation."""
        if not self.pending_level_up:
            return {"error": "No pending level up"}
        
        data = load_progression_data()
        
        prompt = {
            "type": "level_up",
            "from_level": self.pending_level_up_from,
            "to_level": self.level,
            "xp_total": self.xp_total,
            "choices": [],
        }
        
        # Stat increases
        stat_increases = self._count_stat_increases(self.pending_level_up_from, self.level)
        if stat_increases > 0:
            prompt["choices"].append({
                "type": "stat_increase",
                "count": stat_increases,
                "description": "Ability Score Improvement (choose +2 to one score or +1 to two scores)",
                "options": ["strength", "dexterity", "constitution", "intelligence", "wisdom", "charisma"],
            })
        
        # Subclass selection
        subclass_levels = data.get("leveling_rules", {}).get("subclass_selection_levels", {})
        class_subclass_levels = subclass_levels.get(character_class, [])
        for lvl in class_subclass_levels:
            if self.pending_level_up_from < lvl <= self.level:
                subclass_data = data.get("subclass_definitions", {}).get(character_class, {})
                if subclass_data:
                    prompt["choices"].append({
                        "type": "subclass_selection",
                        "level": lvl,
                        "description": f"Choose your subclass at level {lvl}",
                        "options": list(subclass_data.keys()),
                    })
        
        return prompt
    
    def to_dict(self) -> dict[str, Any]:
        return {
            "character_id": self.character_id,
            "xp_total": self.xp_total,
            "level": self.level,
            "pending_level_up": self.pending_level_up,
            "pending_level_up_from": self.pending_level_up_from,
            "stat_increases_available": self.stat_increases_available,
            "subclass_selection_available": self.subclass_selection_available,
            "subclass_selected": self.subclass_selected,
            "history": self.history,
        }
    
    @classmethod
    def from_dict(cls, data: dict[str, Any]) -> XPTracker:
        tracker = cls(
            character_id=data["character_id"],
            xp_total=data.get("xp_total", 0),
            level=data.get("level", 1),
            pending_level_up=data.get("pending_level_up", False),
            pending_level_up_from=data.get("pending_level_up_from", 0),
            stat_increases_available=data.get("stat_increases_available", 0),
            subclass_selection_available=data.get("subclass_selection_available", False),
            subclass_selected=data.get("subclass_selected"),
        )
        tracker.history = data.get("history", [])
        return tracker


# ---------------------------------------------------------------------------
# Convenience functions
# ---------------------------------------------------------------------------

def award_combat_xp(
    character_id: str,
    enemy_count: int,
    enemy_cr: float,
    resolution: str = "combat",
    party_size: int = 1,
) -> dict[str, Any]:
    """Award XP for a combat encounter."""
    award = CombatAward(enemy_count, enemy_cr, resolution, party_size)
    xp_award = award.calculate()
    
    # This would be called from a tracker in practice
    return {
        "xp_gained": xp_award.total_xp,
        "description": xp_award.description,
    }


def award_check_xp(
    character_id: str,
    dc: int,
    roll: int,
    modifier: int,
    story_impact: str = "routine",
    **kwargs,
) -> dict[str, Any]:
    """Award XP for an ability check."""
    award = CheckAward(dc, roll, modifier, story_impact=story_impact, **kwargs)
    xp_award = award.calculate()
    
    return {
        "xp_gained": xp_award.total_xp,
        "description": xp_award.description,
    }


def award_narrative_xp(
    character_id: str,
    category: str,
    subcategory: str = "",
    **kwargs,
) -> dict[str, Any]:
    """Award XP for narrative progress."""
    award = NarrativeAward(category, subcategory, **kwargs)
    xp_award = award.calculate()
    
    return {
        "xp_gained": xp_award.total_xp,
        "description": xp_award.description,
    }


def award_milestone_xp(
    character_id: str,
    milestone_type: str,
) -> dict[str, Any]:
    """Award XP for a milestone."""
    award = MilestoneAward(milestone_type)
    xp_award = award.calculate()
    
    return {
        "xp_gained": xp_award.total_xp,
        "description": xp_award.description,
    }