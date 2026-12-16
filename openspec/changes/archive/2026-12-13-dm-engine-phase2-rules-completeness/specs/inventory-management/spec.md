# Inventory Management Spec Delta

## Purpose

Item quantity bounds, item type validation, and transfer between characters and world locations.

## ADDED Requirements

### Requirement: Item quantity validation

The system SHALL prevent removing more items from a character's inventory than they currently hold.

#### Scenario: Removing valid quantity

- **WHEN** a character with 3 potions removes 2 potions
- **THEN** the character's potion count is reduced to 1

#### Scenario: Removing more than held

- **WHEN** a character with 2 swords attempts to remove 3 swords
- **THEN** the engine raises RuleViolationError and no state change occurs

#### Scenario: Removing zero items

- **WHEN** a character attempts to remove 0 items
- **THEN** the engine raises ValueError (invalid quantity)

### Requirement: Item type validation

The system SHALL validate that an item ID references a valid ItemState definition in the campaign's items collection before adding it to a character's inventory.

#### Scenario: Adding valid item

- **WHEN** a character adds item "longsword_1" and an ItemState with that ID exists
- **THEN** the item is added to the character's inventory

#### Scenario: Adding invalid item

- **WHEN** a character attempts to add item "excalibur_custom" and no ItemState with that ID exists
- **THEN** the engine raises EntityNotFoundError

### Requirement: Item transfer between characters

The system SHALL allow transferring items between characters in the same location, with quantity validation on both sides.

#### Scenario: Valid transfer

- **WHEN** character A at location "tavern" transfers 1 sword to character B at the same location
- **THEN** character A's sword count is reduced by 1, character B's sword count is increased by 1, and a "item_transferred" event is emitted

#### Scenario: Transfer between characters in different locations

- **WHEN** character A at "tavern" attempts to transfer an item to character B at "smithy"
- **THEN** the engine raises RuleViolationError (characters must be in the same location)

#### Scenario: Transfer more than held

- **WHEN** character A with 1 potion attempts to transfer 2 potions to character B
- **THEN** the engine raises RuleViolationError