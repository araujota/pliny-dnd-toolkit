#!/usr/bin/env python3
"""
Ability Score Allocation Module

Enforces proper ability score allocation during character creation:
- Point Buy (27 points): costs 8=0, 9=1, 10=2, 11=3, 12=4, 13=5, 14=7, 15=9
- Standard Array: [15, 14, 13, 12, 10, 8]
- Racial bonuses applied automatically from progression.json
- Class bonuses applied automatically (typical 5e monk: DEX +2, WIS +1)
"""

from typing import Dict, List, Tuple, Any
import json
from pathlib import Path


# Point-buy costs (base 5e)
POINT_BUY_COSTS = {
    8: 0,
    9: 1,
    10: 2,
    11: 3,
    12: 4,
    13: 5,
    14: 7,
    15: 9
}

STANDARD_ARRAY = [15, 14, 13, 12, 10, 8]


# The catalog uses Latin plurals. Unmapped IDs match progression.json directly.
ANCESTRY_KEYS = {"aegyptii":"egyptian", "graeci":"greek", "romani":"roman",
                 "aegyptia":"egyptian", "gaul":"galli"}
ZERO_BONUS_ANCESTRIES = frozenset("""
    belgae blemmyes britanni cynocephali empusae etrusci germani gymnosophistae
    lamiae latini monopyres myrmidons parthi samnites sarmatae sciapodes
""".split())


class AbilityScoreAllocator:
    """Handles ability score allocation for character creation."""
    
    def __init__(self, progression_file: Path):
        """Initialize with progression data file.
        
        Args:
            progression_file: Path to progression.json
        """
        self.progression_file = progression_file
        self.progression_data = self._load_progression()
    
    def _load_progression(self) -> Dict[str, Any]:
        """Load progression data from JSON file."""
        with open(self.progression_file, encoding='utf-8') as f:
            return json.load(f)
    
    def get_racial_bonuses(self, race: str) -> Dict[str, int]:
        """Get ability score bonuses for a race.
        
        Args:
            race: Race identifier (e.g., 'galli', 'roman')
            
        Returns:
            Dict mapping ability names to bonus values
        """
        racial_traits = self.progression_data.get('racial_traits', {})
        race_data = racial_traits.get(ANCESTRY_KEYS.get(race, race), {})
        return race_data.get('ability_scores', {})
    
    def get_class_bonuses(self, class_id: str) -> Dict[str, int]:
        """Get ability score bonuses for a class.
        
        Args:
            class_id: Class identifier (e.g., 'monachus', 'miles')
            
        Returns:
            Dict mapping ability names to bonus values
            
        Note:
            Base 5e class bonuses are hardcoded here since progression.json
            doesn't include them. Typical monk: DEX +2, WIS +1.
        """
        # Map Pliny class IDs to 5e base classes
        base_class_map = {
            'monachus': 'monk',
            'miles': 'fighter',
            'rerum_investigator': 'wizard',
            'pontifex': 'cleric',
            'sagittarius': 'ranger',
            'custos': 'rogue',
            'artifex': 'artificer',
            'augeo': 'druid',
            'auctor': 'barbarian',
            'auctor_bardus': 'bard',
            'mercator': 'merchant',  # custom
            'colonus': 'farmer',     # custom
            'alchemist': 'artificer', # custom
            'augur': 'cleric'         # custom
        }
        
        base_class = base_class_map.get(class_id, class_id)
        
        # 5e class ability score recommendations (typical, not mandatory)
        # These are guidelines for optimization, not hard rules
        class_bonuses = {
            'monk': {'dexterity': 2, 'wisdom': 1},
            'fighter': {'strength': 2, 'constitution': 1},
            'rogue': {'dexterity': 2, 'charisma': 1},
            'cleric': {'wisdom': 2, 'constitution': 1},
            'ranger': {'dexterity': 2, 'wisdom': 1},
            'barbarian': {'strength': 2, 'constitution': 1},
            'wizard': {'intelligence': 2, 'constitution': 1},
            'bard': {'charisma': 2, 'dexterity': 1},
            'druid': {'wisdom': 2, 'constitution': 1},
            'artificer': {'intelligence': 2, 'constitution': 1},
        }
        
        return class_bonuses.get(base_class, {})
    
    def validate_point_buy(self, scores: Dict[str, int]) -> Tuple[bool, str]:
        """Validate point-buy allocation.
        
        Args:
            scores: Dict mapping ability names to base scores (before racial/class bonuses)
            
        Returns:
            Tuple of (is_valid, error_message)
        """
        total_points = 0
        
        for ability, score in scores.items():
            if score not in POINT_BUY_COSTS:
                return False, f"Invalid score {score} for {ability}. Point-buy allows 8-15."
            
            cost = POINT_BUY_COSTS[score]
            total_points += cost
        
        if total_points != 27:
            return False, f"Point-buy requires exactly 27 points. You spent {total_points}."
        
        return True, ""
    
    def validate_standard_array(self, scores: Dict[str, int]) -> Tuple[bool, str]:
        """Validate standard array allocation.
        
        Args:
            scores: Dict mapping ability names to scores
            
        Returns:
            Tuple of (is_valid, error_message)
        """
        assigned_values = sorted(scores.values(), reverse=True)
        expected_values = sorted(STANDARD_ARRAY, reverse=True)
        
        if assigned_values != expected_values:
            return False, f"Standard array requires exactly [15, 14, 13, 12, 10, 8]. You assigned {assigned_values}."
        
        return True, ""
    
    def calculate_final_scores(
        self,
        base_scores: Dict[str, int],
        race: str,
        class_id: str
    ) -> Dict[str, int]:
        """Calculate final ability scores with racial and class bonuses.
        
        Args:
            base_scores: Dict mapping ability names to base scores (after allocation)
            race: Race identifier
            class_id: Class identifier
            
        Returns:
            Dict mapping ability names to final scores (with bonuses)
        """
        racial_bonuses = self.get_racial_bonuses(race)
        class_bonuses = self.get_class_bonuses(class_id)
        
        final_scores = {}
        
        for ability in ['strength', 'dexterity', 'constitution', 'intelligence', 'wisdom', 'charisma']:
            base = base_scores.get(ability, 10)
            racial = racial_bonuses.get(ability, 0)
            class_bonus = class_bonuses.get(ability, 0)
            
            final = base + racial + class_bonus
            final_scores[ability] = final
        
        return final_scores
    
    def create_allocation_audit(
        self,
        method: str,
        base_scores: Dict[str, int],
        race: str,
        class_id: str,
        final_scores: Dict[str, int]
    ) -> Dict[str, Any]:
        """Create audit trail for ability score allocation.
        
        Args:
            method: Allocation method ('point_buy' or 'standard_array')
            base_scores: Base scores before bonuses
            race: Race identifier
            class_id: Class identifier
            final_scores: Final scores with bonuses
            
        Returns:
            Audit trail dict
        """
        racial_bonuses = self.get_racial_bonuses(race)
        class_bonuses = self.get_class_bonuses(class_id)
        
        points_spent = 0
        if method == 'point_buy':
            points_spent = sum(POINT_BUY_COSTS[score] for score in base_scores.values())
        
        return {
            'method': method,
            'points_budget': 27 if method == 'point_buy' else None,
            'points_spent': points_spent if method == 'point_buy' else None,
            'base_scores': base_scores,
            'racial_bonuses': racial_bonuses,
            'class_bonuses': class_bonuses,
            'final_scores': final_scores
        }


def allocate_point_buy(
    allocator: AbilityScoreAllocator,
    scores: Dict[str, int]
) -> Tuple[bool, str, Dict[str, int]]:
    """Allocate ability scores using point-buy method.
    
    Args:
        allocator: AbilityScoreAllocator instance
        scores: Dict mapping ability names to base scores
        
    Returns:
        Tuple of (is_valid, error_message, final_scores_with_bonuses)
    """
    # This is a placeholder - actual allocation would be done by the caller
    # This function is here for validation and audit trail creation
    is_valid, error = allocator.validate_point_buy(scores)
    
    if not is_valid:
        return False, error, {}
    
    # Final scores would be calculated by caller after applying race/class bonuses
    return True, "", scores


def allocate_standard_array(
    allocator: AbilityScoreAllocator,
    scores: Dict[str, int]
) -> Tuple[bool, str, Dict[str, int]]:
    """Allocate ability scores using standard array method.
    
    Args:
        allocator: AbilityScoreAllocator instance
        scores: Dict mapping ability names to scores
        
    Returns:
        Tuple of (is_valid, error_message, final_scores_with_bonuses)
    """
    is_valid, error = allocator.validate_standard_array(scores)
    
    if not is_valid:
        return False, error, {}
    
    # Final scores would be calculated by caller after applying race/class bonuses
    return True, "", scores