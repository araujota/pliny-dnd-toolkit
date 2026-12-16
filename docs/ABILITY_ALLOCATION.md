# Ability Score Allocation Enforcement

## Overview

Character creation now enforces proper ability score allocation using standard 5e rules. This prevents the bug where characters were created with all ability scores at 10 (template default).

## Features

### Point Buy (27 points)
- Costs: 8=0, 9=1, 10=2, 11=3, 12=4, 13=5, 14=7, 15=9
- Must spend exactly 27 points
- Valid range: 8-15 per ability

### Standard Array
- Values: [15, 14, 13, 12, 10, 8]
- Must use all 6 values (no duplicates, no omissions)

### Racial Bonuses
Automatically applied from `data/rules/progression.json`:
- **Galli**: STR +2, CON +1
- **Roman**: DEX +2, CHA +1
- **Greek**: INT +2, DEX +1
- **Egyptian**: WIS +2, CON +1

### Class Bonuses
Automatically applied based on 5e base class:
- **Monk (Monachus)**: DEX +2, WIS +1
- **Fighter (Miles)**: STR +2, CON +1
- **Rogue (Rerum Investigator)**: DEX +2, CHA +1
- **Cleric (Pontifex)**: WIS +2, CON +1
- **Ranger (Sagittarius)**: DEX +2, WIS +1
- **Barbarian (Custos)**: STR +2, CON +1
- **Wizard (Augeo)**: INT +2, CON +1
- **Bard (Auctor)**: CHA +2, DEX +1

### Audit Trail
Each character's allocation is logged in `campaign.ability_score_allocation`:
```json
{
  "char_example": {
    "method": "point_buy",
    "points_budget": 27,
    "points_spent": 27,
    "base_scores": {...},
    "racial_bonuses": {"strength": 2, "constitution": 1},
    "class_bonuses": {"dexterity": 2, "wisdom": 1},
    "final_scores": {...}
  }
}
```

## Usage

### Valid Character Creation (Point Buy)
```python
character = manager.create_character(
    "Example Hero",
    "monachus",
    "galli",
    ability_scores={
        'method': 'point_buy',
        'base_scores': {
            'strength': 10,      # 2 pts
            'dexterity': 15,     # 9 pts
            'constitution': 13,  # 5 pts
            'intelligence': 10,  # 2 pts
            'wisdom': 14,        # 7 pts
            'charisma': 10       # 2 pts
        }
    }
)
# Final scores: STR 12, DEX 17, CON 14, INT 10, WIS 15, CHA 10
```

### Valid Character Creation (Standard Array)
```python
character = manager.create_character(
    "Test Character",
    "monachus",
    "galli",
    ability_scores={
        'method': 'standard_array',
        'base_scores': {
            'strength': 8,
            'dexterity': 15,
            'constitution': 13,
            'intelligence': 10,
            'wisdom': 14,
            'charisma': 12
        }
    }
)
# Final scores: STR 10, DEX 17, CON 14, INT 10, WIS 15, CHA 12
```

### Invalid Character Creation (Will Fail)
```python
# Missing allocation - raises ValueError
character = manager.create_character("Test", "monachus", "galli")

# Invalid point-buy (only 15 points) - raises ValueError
character = manager.create_character(
    "Test", "monachus", "galli",
    ability_scores={
        'method': 'point_buy',
        'base_scores': {
            'strength': 10, 'dexterity': 13, 'constitution': 10,
            'intelligence': 10, 'wisdom': 10, 'charisma': 10
        }
    }
)

# Invalid standard array (wrong values) - raises ValueError
character = manager.create_character(
    "Test", "monachus", "galli",
    ability_scores={
        'method': 'standard_array',
        'base_scores': {
            'strength': 9, 'dexterity': 15, 'constitution': 13,
            'intelligence': 10, 'wisdom': 14, 'charisma': 12
        }
    }
)
```

## Retroactive Allocation for Existing Characters

For characters created before this fix (like Example Hero), manually patch the campaign JSON:

```python
import json
from pathlib import Path

campaign_path = Path("campaigns/campaign_example.json")
with open(campaign_path, encoding='utf-8') as f:
    campaign = json.load(f)

char = campaign['characters']['roster'][0]

# Apply point-buy allocation
char['ability_scores'] = {
    'strength': 12,      # 10 + 2 (Galli)
    'dexterity': 17,     # 15 + 2 (Monachus)
    'constitution': 14,  # 13 + 1 (Galli)
    'intelligence': 10,  # 10 + 0
    'wisdom': 15,        # 14 + 1 (Monachus)
    'charisma': 10       # 10 + 0
}

# Add audit trail
campaign['ability_score_allocation'] = {
    'char_example': {
        'method': 'point_buy',
        'points_budget': 27,
        'points_spent': 27,
        'base_scores': {
            'strength': 10, 'dexterity': 15, 'constitution': 13,
            'intelligence': 10, 'wisdom': 14, 'charisma': 10
        },
        'racial_bonuses': {'strength': 2, 'constitution': 1},
        'class_bonuses': {'dexterity': 2, 'wisdom': 1},
        'final_scores': char['ability_scores'],
        'notes': 'Retroactive allocation'
    }
}

with open(campaign_path, 'w', encoding='utf-8') as f:
    json.dump(campaign, f, indent=2, ensure_ascii=False)
```

## Testing

Run the test suite:
```bash
.venv/Scripts/python.exe test_ability_allocation.py
```

All 4 tests should pass:
1. Character creation without allocation fails
2. Character creation with invalid point-buy fails
3. Character creation with valid point-buy succeeds
4. Character creation with valid standard array succeeds

## Files Modified

- `src/dm_engine/ability_allocation.py` (new)
- `campaign_mode_manager.py` (updated `create_character()`)
- `test_ability_allocation.py` (new)

## Compliance

This implementation follows base 5e rules:
- Point buy: 27 points, scores 8-15
- Standard array: 15, 14, 13, 12, 10, 8
- Racial ability score increases applied automatically
- Class ability score bonuses applied automatically (typical, not mandatory)
- No ability score cap for point-buy (can exceed 15 with bonuses)