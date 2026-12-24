"""Rules data loader — JSON definitions for conditions, spells, and items.

Design decision D7 (design.md): rules parameters are data, not code.
Versioned JSON files loaded at engine initialization, validated, cached in memory.
"""

from __future__ import annotations

import json
from dataclasses import dataclass
from pathlib import Path
from typing import Any


class RulesDataError(Exception):
    """Raised when rules data is invalid or incompatible."""


@dataclass(frozen=True)
class ConditionDef:
    """Condition definition from data/rules/conditions.json."""

    name: str
    duration_hours: int | None  # None = until removed
    description: str
    removal: str

    @classmethod
    def from_dict(cls, name: str, data: dict[str, Any]) -> "ConditionDef":
        """Create from JSON dict, validating required fields."""
        if "description" not in data:
            raise RulesDataError(f"Condition '{name}' missing required field 'description'")
        if "removal" not in data:
            raise RulesDataError(f"Condition '{name}' missing required field 'removal'")

        return cls(
            name=name,
            duration_hours=data.get("duration_hours"),
            description=data["description"],
            removal=data["removal"],
        )


@dataclass(frozen=True)
class SpellDef:
    """Spell definition from data/rules/spells.json."""

    name: str
    level: int
    school: str
    casting_time: str
    range: str
    components: tuple[str, ...]
    duration: str
    effects: dict[str, Any]

    @classmethod
    def from_dict(cls, name: str, data: dict[str, Any]) -> "SpellDef":
        """Create from JSON dict, validating required fields."""
        required_fields = ["level", "school", "casting_time", "range", "components", "duration"]
        for field in required_fields:
            if field not in data:
                raise RulesDataError(f"Spell '{name}' missing required field '{field}'")

        if data["level"] < 0 or data["level"] > 9:
            raise RulesDataError(f"Spell '{name}' has invalid level {data['level']} (must be 0-9)")

        # Collect effect fields (everything except the core metadata)
        effects = {k: v for k, v in data.items() if k not in required_fields}

        return cls(
            name=name,
            level=data["level"],
            school=data["school"],
            casting_time=data["casting_time"],
            range=data["range"],
            components=tuple(data["components"]),
            duration=data["duration"],
            effects=effects,
        )


@dataclass(frozen=True)
class ItemDef:
    """Item definition from data/rules/items.json."""

    name: str
    category: str
    value_cp: int
    weight: float
    properties: dict[str, Any]

    @classmethod
    def from_dict(cls, name: str, data: dict[str, Any]) -> "ItemDef":
        """Create from JSON dict, validating required fields."""
        required_fields = ["category", "value_cp", "weight"]
        for field in required_fields:
            if field not in data:
                raise RulesDataError(f"Item '{name}' missing required field '{field}'")

        if data["value_cp"] < 0:
            raise RulesDataError(f"Item '{name}' has negative value {data['value_cp']}")
        if data["weight"] < 0:
            raise RulesDataError(f"Item '{name}' has negative weight {data['weight']}")

        # Collect property fields
        properties = {k: v for k, v in data.items() if k not in required_fields}

        return cls(
            name=name,
            category=data["category"],
            value_cp=data["value_cp"],
            weight=data["weight"],
            properties=properties,
        )


PLINY_VERSION = "2.0.0-pliny"


class RulesData:
    """Loader and cache for rules JSON data."""

    def __init__(self, rules_dir: Path | str | None = None, *, rules_version: str | None = None):
        """Initialize rules data loader.

        Args:
            rules_dir: Path to directory containing JSON files. Defaults to data/rules/.
            rules_version: Select the Pliny overlay explicitly; None preserves the legacy API.
        """
        if rules_dir is None:
            # Default: look for data/rules/ relative to package
            rules_dir = Path(__file__).parent.parent.parent / "data" / "rules"
        else:
            rules_dir = Path(rules_dir)

        if not rules_dir.exists():
            raise RulesDataError(f"Rules data directory not found: {rules_dir}")

        self._rules_dir = rules_dir
        self._conditions: dict[str, ConditionDef] = {}
        self._spells: dict[str, SpellDef] = {}
        self._items: dict[str, ItemDef] = {}
        self._version: str = "unknown"

        self._load_all()
        if rules_version == PLINY_VERSION:
            self._load_pliny_overlay()
        elif rules_version is not None and rules_version != self._version:
            raise RulesDataError(f"Unsupported rules version {rules_version!r}")

    def _load_all(self) -> None:
        """Load all JSON files and validate."""
        self._load_conditions()
        self._load_spells()
        self._load_items()

    def _load_conditions(self) -> None:
        """Load conditions.json."""
        path = self._rules_dir / "conditions.json"
        if not path.exists():
            raise RulesDataError(f"Missing conditions file: {path}")

        try:
            data = json.loads(path.read_text(encoding="utf-8"))
        except json.JSONDecodeError as e:
            raise RulesDataError(f"Invalid JSON in {path}: {e}")

        self._conditions = {}
        for name, cond_data in data.items():
            self._conditions[name] = ConditionDef.from_dict(name, cond_data)

    def _load_spells(self) -> None:
        """Load spells.json."""
        path = self._rules_dir / "spells.json"
        if not path.exists():
            raise RulesDataError(f"Missing spells file: {path}")

        try:
            data = json.loads(path.read_text(encoding="utf-8"))
        except json.JSONDecodeError as e:
            raise RulesDataError(f"Invalid JSON in {path}: {e}")

        self._version = data.get("version", "unknown")
        spells_data = data.get("spells", {})

        self._spells = {}
        for name, spell_data in spells_data.items():
            self._spells[name] = SpellDef.from_dict(name, spell_data)

    def _load_items(self) -> None:
        """Load items.json."""
        path = self._rules_dir / "items.json"
        if not path.exists():
            raise RulesDataError(f"Missing items file: {path}")

        try:
            data = json.loads(path.read_text(encoding="utf-8"))
        except json.JSONDecodeError as e:
            raise RulesDataError(f"Invalid JSON in {path}: {e}")

        # Validate version compatibility
        file_version = data.get("version")
        if file_version and self._version != "unknown" and file_version != self._version:
            raise RulesDataError(
                f"Rules version mismatch: spells.json has version {self._version}, "
                f"items.json has version {file_version}"
            )

        items_data = data.get("items", {})

        self._items = {}
        for name, item_data in items_data.items():
            self._items[name] = ItemDef.from_dict(name, item_data)

    def _load_pliny_overlay(self) -> None:
        """Extend legacy definitions without discarding their IDs or mechanics.

        The authored overlay contains distinct base IDs, flavor, and mechanical
        fields. Keep the full definition; do not infer effects from prose.
        """
        def read(filename: str) -> dict[str, Any]:
            path = self._rules_dir / filename
            try:
                data = json.loads(path.read_text(encoding="utf-8"))
            except (OSError, json.JSONDecodeError) as exc:
                raise RulesDataError(f"Cannot load {path}: {exc}") from exc
            if data.get("metadata", {}).get("version") != PLINY_VERSION:
                raise RulesDataError(f"Rules version mismatch in {filename}")
            return data

        spells = read("pliny_spells.json")
        for name, definition in spells["spells"].items():
            if name in self._spells:
                raise RulesDataError(f"Duplicate spell ID {name!r}")
            self._spells[name] = SpellDef.from_dict(name, definition)
        items = read("pliny_items.json")
        for section in ("weapons", "equipment", "trade_goods"):
            for name, definition in items.get(section, {}).items():
                if name in self._items:
                    raise RulesDataError(f"Duplicate item ID {name!r}")
                self._items[name] = ItemDef.from_dict(name, definition)
        self._version = PLINY_VERSION

    @property
    def version(self) -> str:
        """Rules data version."""
        return self._version

    def get_condition(self, name: str) -> ConditionDef | None:
        """Get condition definition by name."""
        return self._conditions.get(name)

    def get_spell(self, name: str) -> SpellDef | None:
        """Get spell definition by name."""
        return self._spells.get(name)

    def get_item(self, name: str) -> ItemDef | None:
        """Get item definition by name."""
        return self._items.get(name)

    def all_conditions(self) -> dict[str, ConditionDef]:
        """All loaded conditions."""
        return self._conditions.copy()

    def all_spells(self) -> dict[str, SpellDef]:
        """All loaded spells."""
        return self._spells.copy()

    def all_items(self) -> dict[str, ItemDef]:
        """All loaded items."""
        return self._items.copy()

    def validate_campaign_version(self, campaign_rules_version: str) -> bool:
        """Check if campaign rules version is compatible.

        Args:
            campaign_rules_version: Version string from campaign state.

        Returns:
            True if compatible, False otherwise.
        """
        # For now, we require exact version match
        # Future: implement semver compatibility checks
        return campaign_rules_version == self._version