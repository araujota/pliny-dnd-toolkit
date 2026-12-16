# Location Movement Spec Delta

## Purpose

Location graph traversal, adjacency validation, exploration state tracking, and NPC/item presence updates when characters move.

## ADDED Requirements

### Requirement: Character location tracking

The system SHALL track the current location of each character as a location ID, and SHALL update the location's NPC presence list when a character enters or leaves.

#### Scenario: Character moves to adjacent location

- **WHEN** a character at location "town_square" moves to adjacent location "tavern"
- **THEN** the character's location_id is updated to "tavern", the character is added to "tavern"'s npcs_present list, and a "character_moved" event is emitted

#### Scenario: Character moves to non-adjacent location

- **WHEN** a character at location "town_square" attempts to move to "dungeon_entrance" (not adjacent)
- **THEN** the engine raises RuleViolationError and no state change occurs

#### Scenario: Character leaves location

- **WHEN** a character at location "tavern" moves to "town_square"
- **THEN** the character is removed from "tavern"'s npcs_present list and added to "town_square"'s npcs_present list

### Requirement: Location exploration state

The system SHALL track the exploration state of each location (unexplored, partially_explored, cleared) and SHALL update it when characters enter.

#### Scenario: First visit marks location as partially explored

- **WHEN** a character enters a location with exploration_state "unexplored" for the first time
- **THEN** the location's exploration_state is updated to "partially_explored"

#### Scenario: All NPCs and items cleared

- **WHEN** all NPCs have left a location and all items have been picked up
- **THEN** the location's exploration_state is updated to "cleared"

### Requirement: Item pickup and drop

The system SHALL allow characters to pick up items from their current location's items_present list and add them to their inventory, and SHALL allow characters to drop items from their inventory into their current location.

#### Scenario: Character picks up item

- **WHEN** a character at location "tavern" picks up item "gold_coin_pile" from the location's items_present list
- **THEN** the item is removed from the location's items_present list, added to the character's inventory, and a "item_picked_up" event is emitted

#### Scenario: Character drops item

- **WHEN** a character at location "tavern" drops item "sword_1" from their inventory
- **THEN** the item is removed from the character's inventory, added to the location's items_present list, and a "item_dropped" event is emitted

#### Scenario: Character picks up item not in location

- **WHEN** a character at location "tavern" attempts to pick up item "dragon_hoard" (not in the location)
- **THEN** the engine raises EntityNotFoundError