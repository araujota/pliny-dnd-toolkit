"""Combat engine — encounter lifecycle and turn management.

Design decision D5 (design.md): flat initiative list, no group batching in MVP.
NPC actions are not auto-resolved; the engine advances turns and reports
whose turn it is.
"""

from __future__ import annotations

from copy import deepcopy
from dm_engine import action_profiles
from dataclasses import dataclass, field
from datetime import datetime, timezone
from typing import Any

from dm_engine.rng import RNGService
from dm_engine.events import EventStore
from dm_engine.state import CharacterState, EntityNotFoundError, RuleViolationError


@dataclass
class CombatantState:
    """State of a single combatant in an encounter."""

    character_id: str
    initiative: int
    dex_modifier: int = 0
    hp_at_start: int = 0
    is_defeated: bool = False
    side: str = "pc"  # "pc" or "npc"


@dataclass
class EncounterState:
    """State of a combat encounter."""

    id: str
    campaign_id: str
    status: str = "active"  # active, completed
    combatants: list[CombatantState] = field(default_factory=list)
    current_round: int = 1
    current_turn_index: int = 0
    created_at: str = field(default_factory=lambda: datetime.now(timezone.utc).isoformat())

    profiles: dict = field(default_factory=dict)

    def to_dict(self) -> dict[str, Any]:
        return {
            "id": self.id,
            "campaign_id": self.campaign_id,
            "status": self.status,
            "combatants": [
                {
                    "character_id": c.character_id,
                    "initiative": c.initiative,
                    "dex_modifier": c.dex_modifier,
                    "hp_at_start": c.hp_at_start,
                    "is_defeated": c.is_defeated,
                    "side": c.side,
                }
                for c in self.combatants
            ],
            "current_round": self.current_round,
            "current_turn_index": self.current_turn_index,
            "profiles": deepcopy(self.profiles),
            "created_at": self.created_at,
        }

    @classmethod
    def from_dict(cls, data: dict[str, Any]) -> "EncounterState":
        encounter = cls(
            id=data["id"],
            campaign_id=data["campaign_id"],
            status=data.get("status", "active"),
            current_round=data.get("current_round", 1),
            current_turn_index=data.get("current_turn_index", 0),
            profiles=deepcopy(data.get("profiles", {})),
            created_at=data.get("created_at", datetime.now(timezone.utc).isoformat()),
        )
        encounter.combatants = [
            CombatantState(
                character_id=c["character_id"],
                initiative=c["initiative"],
                dex_modifier=c.get("dex_modifier", 0),
                hp_at_start=c.get("hp_at_start", 0),
                is_defeated=c.get("is_defeated", False),
                side=c.get("side", "pc"),
            )
            for c in data.get("combatants", [])
        ]
        return encounter

    @property
    def current_combatant(self) -> CombatantState | None:
        """Get the combatant whose turn it is."""
        if not self.combatants:
            return None
        if self.current_turn_index >= len(self.combatants):
            return None
        return self.combatants[self.current_turn_index]

    @property
    def is_round_complete(self) -> bool:
        """Check if all combatants have taken their turn."""
        return self.current_turn_index >= len(self.combatants)


class CombatEngine:
    """Manages combat encounter lifecycle."""

    def __init__(self, rng_service: RNGService, event_store: EventStore):
        self._rng = rng_service
        self._event_store = event_store
        self._encounters: dict[str, EncounterState] = {}

    def start_combat(
        self,
        encounter_id: str,
        campaign_id: str,
        combatant_specs: list[dict[str, Any]],
    ) -> EncounterState:
        """Start a new combat encounter.

        combatant_specs: list of {character_id, side, dex_modifier, hp_at_start}
        Initiative is rolled from the "initiative" RNG stream.
        """
        if encounter_id in self._encounters:
            raise RuleViolationError(f"Encounter {encounter_id} already exists")
        if not combatant_specs:
            raise RuleViolationError("An encounter needs combatants")
        ids = [spec["character_id"] for spec in combatant_specs]
        if len(set(ids)) != len(ids):
            raise RuleViolationError("Duplicate combatant IDs")
        # Roll initiative for all combatants
        initiative_rolls = self._rng.roll_initiative("initiative", len(combatant_specs))

        combatants = []
        for i, spec in enumerate(combatant_specs):
            combatant = CombatantState(
                character_id=spec["character_id"],
                initiative=initiative_rolls[i],
                dex_modifier=spec.get("dex_modifier", 0),
                hp_at_start=spec.get("hp_at_start", 0),
                side=spec.get("side", "pc"),
            )
            from dm_engine.dice_locks import mark
            mark(combatant.character_id,offset=len(combatant_specs)-i-1,
                 total=combatant.initiative+combatant.dex_modifier,modifiers={"dexterity":combatant.dex_modifier},
                 purpose="initiative")
            combatants.append(combatant)

        # Sort by initiative (descending), with DEX modifier as tiebreaker
        combatants.sort(key=lambda c: (c.initiative + c.dex_modifier, c.initiative), reverse=True)

        encounter = EncounterState(
            id=encounter_id,
            campaign_id=campaign_id,
            combatants=combatants,
            current_round=1,
            current_turn_index=0,
        )

        for spec in combatant_specs:
            if spec.get("action_profile"):
                encounter.profiles[spec["character_id"]] = action_profiles.initialize(
                    spec["action_profile"], spec.get("lair_miles"))
                encounter.profiles[spec["character_id"]]["profile_id"] = spec.get("profile_id")
        action_profiles.boundary(encounter, self._rng)
        self._encounters[encounter_id] = encounter

        # Emit event
        now = datetime.now(timezone.utc).isoformat()
        self._event_store.append(
            campaign_id=campaign_id,
            game_time=now,
            event_type="combat_started",
            payload={
                "encounter_id": encounter_id,
                "combatant_count": len(combatants),
                "initiative_order": [c.character_id for c in combatants],
            },
            rng_stream="initiative",
        )

        return encounter

    def get_encounter(self, encounter_id: str) -> EncounterState | None:
        """Get an encounter by ID."""
        return self._encounters.get(encounter_id)

    def advance_turn(self, encounter_id: str) -> CombatantState | None:
        """Advance to the next combatant's turn.

        Returns the next combatant, or None if the encounter is complete.
        """
        encounter = self._encounters.get(encounter_id)
        if encounter is None:
            raise EntityNotFoundError(f"Encounter {encounter_id} not found")

        if encounter.status == "completed":
            return None

        previous = encounter.current_combatant
        old_round = encounter.current_round
        # Skip defeated combatants, emitting a round boundary when wrapping.
        for _ in range(len(encounter.combatants)):
            encounter.current_turn_index += 1
            if encounter.is_round_complete:
                encounter.current_round += 1
                encounter.current_turn_index = 0
                self._event_store.append(
                    campaign_id=encounter.campaign_id,
                    game_time=datetime.now(timezone.utc).isoformat(),
                    event_type="combat_round_end",
                    payload={"encounter_id": encounter_id, "round": encounter.current_round - 1},
                )
            current = encounter.current_combatant
            if current is not None and not current.is_defeated:
                action_profiles.boundary(encounter, self._rng, previous.character_id if previous else None, old_round)
                return current
        self.end_combat(encounter_id)
        return None

    def mark_defeated(self, encounter_id: str, character_id: str) -> None:
        """Mark a combatant as defeated."""
        encounter = self._encounters.get(encounter_id)
        if encounter is None:
            raise EntityNotFoundError(f"Encounter {encounter_id} not found")

        for combatant in encounter.combatants:
            if combatant.character_id == character_id:
                combatant.is_defeated = True
                break
        else:
            raise EntityNotFoundError(f"Combatant {character_id} not found in {encounter_id}")

        # Check if encounter should end
        self._check_encounter_end(encounter)

    def end_combat(self, encounter_id: str) -> EncounterState:
        """Explicitly end a combat encounter."""
        encounter = self._encounters.get(encounter_id)
        if encounter is None:
            raise EntityNotFoundError(f"Encounter {encounter_id} not found")

        if encounter.status == "completed":
            return encounter
        encounter.status = "completed"

        # Emit event
        now = datetime.now(timezone.utc).isoformat()
        self._event_store.append(
            campaign_id=encounter.campaign_id,
            game_time=now,
            event_type="combat_ended",
            payload={
                "encounter_id": encounter_id,
                "final_round": encounter.current_round,
            },
        )

        return encounter

    def _check_encounter_end(self, encounter: EncounterState) -> None:
        """Check if the encounter should end based on defeat conditions."""
        # MVP: end if all PCs defeated or all NPCs defeated
        pc_defeated = all(c.is_defeated for c in encounter.combatants if c.side == "pc")
        npc_defeated = all(c.is_defeated for c in encounter.combatants if c.side == "npc")

        if pc_defeated or npc_defeated:
            self.end_combat(encounter.id)

    def save_encounter(self, encounter: EncounterState) -> None:
        """Persist an encounter (for snapshot/replay)."""
        self._encounters[encounter.id] = encounter

    def load_encounter(self, encounter_id: str) -> EncounterState | None:
        """Load an encounter (for snapshot/replay)."""
        return self._encounters.get(encounter_id)