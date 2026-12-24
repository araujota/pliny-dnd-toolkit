"""Read-only, structured access to authored Pliny world facts for any narrator.

Catalog queries do not mutate campaigns, create enemies, or treat prose as
mechanically implemented rules. Creature candidates are not automatically hostile.
"""
from __future__ import annotations

from copy import deepcopy
from fractions import Fraction
import json
import re
from pathlib import Path
from typing import Any

from dm_engine.rng import RNGService


class WorldCatalog:
    """Project-local lore and rule indexes keyed by stable authored IDs."""

    SOURCES = {
        "region": ("world/regions.json", "regions"),
        "bible": ("world/research_bible.json", "regions_79"),
        "book": ("world/research_bible.json", "books"),
        "source": ("world/research_bible.json", "sources"),
        "location": ("world/research_bible.json", "locations"),
        "faction": ("world/research_bible.json", "factions"),
        "dungeon_type": ("world/dungeon_types.json", "types"),
        "creature": ("world/natural_history.json", "creatures"),
        "resource": ("world/natural_history.json", "resources"),
        "phenomenon": ("world/natural_history.json", "phenomena"),
        "people": ("world/peoples.json", "peoples"),
        "hybrid": ("world/hybrid_species.json", "hybrid_species"),
        "era": ("world/historical_timeline.json", "eras"),
        "war": ("world/historical_timeline.json", "wars"),
        "patron": ("rules/patrons.json", "patrons"),
        "language": ("rules/languages.json", "languages"),
        "magic_item": ("rules/magic_items_pliny.json", "items"),
        "subclass": ("rules/progression.json", "subclass_definitions"),
    }

    def __init__(self, data_dir: Path | str | None = None):
        self.data_dir = Path(data_dir) if data_dir is not None else Path(__file__).resolve().parents[2] / "data"
        self._files: dict[str, dict] = {}

    def _read(self, relative_path: str) -> dict:
        if relative_path not in self._files:
            self._files[relative_path] = json.loads(
                (self.data_dir / relative_path).read_text(encoding="utf-8")
            )
        return self._files[relative_path]

    def _entries(self, kind: str) -> dict:
        if kind == "naming":
            return {k: v for k, v in self._read("world/naming_conventions.json").items() if k != "metadata"}
        if kind == "class":
            data = self._read("rules/classes.json")
            return {**data["classes"], **data["new_classes"]}
        if kind == "spell":
            return self._read("rules/pliny_spells.json")["spells"]
        if kind == "item":
            data = self._read("rules/pliny_items.json")
            return {**self._read("rules/items.json")["items"], **data["weapons"],
                    **data["equipment"], **data.get("trade_goods", {})}
        if kind not in self.SOURCES:
            raise ValueError(f"Unknown catalog kind: {kind}")
        path, section = self.SOURCES[kind]
        return self._read(path)[section]

    def ids(self, kind: str) -> list[str]:
        """Return stable IDs, sorted for reproducible selection."""
        return sorted(self._entries(kind))

    def lookup(self, kind: str, entry_id: str) -> dict[str, Any]:
        """Return an independent copy of the exact authored entry."""
        if kind == "naming":
            if entry_id == "metadata":
                raise KeyError(entry_id)
            return deepcopy(self._read("world/naming_conventions.json")[entry_id])
        return deepcopy(self._entries(kind)[entry_id])

    def region_creatures(self, region_id: str, *, min_cr: float = 0,
                         max_cr: float | None = None, include_speculative: bool = False) -> list[dict[str, Any]]:
        """Return region-scoped natural-history creatures with numeric CR.

        All-region entries apply to catalogued regions only. Hybrids are
        separate because many are cultures or playable species, not enemies.
        """
        self.lookup("region", region_id)
        if min_cr < 0 or (max_cr is not None and max_cr < min_cr):
            raise ValueError("Invalid CR interval")
        results = []
        for creature_id, definition in sorted(self._entries("creature").items()):
            if not include_speculative and definition.get("default_candidate") is False:
                continue
            regions = definition.get("region_ids", [])
            if region_id not in regions and "all" not in regions:
                continue
            stats = definition["mechanical_stats"]
            cr = float(Fraction(str(stats["challenge_rating"])))
            if cr >= min_cr and (max_cr is None or cr <= max_cr):
                results.append({"creature_id": creature_id, "cr": cr,
                                "definition": deepcopy(definition)})
        return results

    def suggest_creature(self, region_id: str, *, seed: int, encounter_key: str,
                         min_cr: float = 0, max_cr: float | None = None) -> dict[str, Any]:
        """Select a reproducible candidate; same inputs produce the same result.

        The caller establishes terrain, disposition, party difficulty and
        encounter outcomes; this is not an encounter balancer or combat action.
        """
        candidates = self.region_creatures(region_id, min_cr=min_cr, max_cr=max_cr)
        if not candidates:
            raise ValueError(f"No catalogued creatures in {region_id} within the CR interval")
        rng = RNGService(seed).get_stream(f"world-creature:{region_id}:{encounter_key}")
        return rng.choice(candidates)

    def creature_combatant(self, region_id: str, creature_id: str,
                           instance_id: str, campaign_id: str, *, rank: str = "typical"):
        """Build a frozen authored creature actor and CombatEngine spec.

        Explicit selection includes noncombatant/speculative creatures; the
        regional combat director separately filters default hostile candidates.
        """
        from dm_engine.actor_factory import ActorFactory
        if not instance_id:
            raise ValueError("A creature instance ID is required")
        npc = ActorFactory(self.data_dir).creature(
            campaign_id, region_id, creature_id, instance_id,
            rank=rank, allow_nonhostile=True,
        )
        npc.id = instance_id
        return npc, {"character_id": instance_id, "side": "npc",
                     "dex_modifier": (npc.ability_scores.dexterity-10)//2,
                     "hp_at_start": npc.hp_current}

    def creature_profile(self, creature_id: str) -> dict[str, Any]:
        """Exact threat, stat variants, actions and exclusive loot for a creature."""
        c = self.lookup("creature", creature_id)
        return {"creature_id": creature_id, "name":c["name_en"], "regions":c["region_ids"],
                "source_refs":c.get("source_refs",[]),"evidence_status":c.get("evidence_status","legacy textual adaptation"),
                "description":c.get("pliny_description"),**c["encounter_profile"], "actions":c["actions"]}

    def region_lore(self, region_id: str) -> dict[str, Any]:
        """Return geography, local peoples, resources, and natural phenomena."""
        region = self.lookup("region", region_id)
        peoples = [
            {"id": k, **deepcopy(v)}
            for k, v in sorted(self._entries("people").items())
            if region_id in v.get("region_ids", [])
        ]
        resources = []
        for k, v in sorted(self._entries("resource").items()):
            sources = {source_id: deepcopy(source) for source_id, source in v.get("sources", {}).items()
                       if region_id in source.get("region_ids", [])}
            if sources:
                resources.append({"id": k, "name": v.get("name_en", k), "sources": sources})
        phenomena = [
            {"id": k, **deepcopy(v)}
            for k, v in sorted(self._entries("phenomenon").items())
            if region_id in v.get("region_ids", [])
        ]
        return {"region": region, "peoples": peoples, "resources": resources,
                "phenomena": phenomena, "bible": self.region_bible(region_id)}

    def region_bible(self, region_id: str) -> dict[str, Any]:
        """Circa 79 CE regional dossier, distinct from live campaign state."""
        self.lookup("region", region_id)
        try:
            return self.lookup("bible", region_id)
        except (FileNotFoundError, KeyError):
            return {}

    def regional_content(self, region_id: str, kind: str) -> list[dict[str, Any]]:
        """Resolve stable IDs from the regional bible rather than invent recommendations."""
        if kind == "dungeon_type":
            self.lookup("region",region_id)
            return [{"id":key,"definition":deepcopy(row)} for key,row in sorted(self._entries(kind).items())
                    if region_id in row["region_ids"] or "all" in row["region_ids"]]
        keys = {"creature": "creature_ids", "magic_item": "magic_item_ids",
                "item": "trade_good_ids", "patron": "patron_ids", "spell": "spell_ids",
                "people": "culture_ids", "hybrid": "hybrid_ids",
                "location": "location_ids", "faction": "faction_ids"}
        if kind not in keys:
            raise ValueError(f"Unsupported regional content kind: {kind}")
        if kind == "creature":
            return [{"id": row["creature_id"], "definition": row["definition"]}
                    for row in self.region_creatures(region_id)]
        pack = self.region_bible(region_id)
        return [{"id": entry_id, "definition": self.lookup(kind, entry_id)}
                for entry_id in pack.get(keys[kind], [])]

    def search(self, kind: str, query: str, *, limit: int = 20) -> list[dict[str, Any]]:
        """Deterministic token-overlap search over IDs and authored records.

        Returns only matched IDs and labels; lookup retrieves full definitions.
        Source and book records are searchable, including chapter headings.
        """
        terms = set(re.findall(r"\w+", query.casefold()))
        if not terms or not 1 <= limit <= 100:
            raise ValueError("A nonempty search and limit 1-100 are required")
        ranked = []
        for key, value in self._entries(kind).items():
            haystack = set(re.findall(r"\w+", (key + " " + json.dumps(value, ensure_ascii=False)).casefold()))
            overlap = len(terms & haystack)
            if overlap:
                label = value.get("display_name", value.get("name_en", value.get("name", value.get("title", key)))) if isinstance(value, dict) else key
                ranked.append((-overlap, key, label))
        return [{"id": k, "name": label, "matched_terms": -score}
                for score, k, label in sorted(ranked)[:limit]]

    def resolve_creature_attack(self, region_id: str, creature_id: str, action_id: str,
                                *, target_ac: int, distance_ft: int, seed: int,
                                action_key: str, rank: str = "typical") -> dict[str, Any]:
        """Roll an authored basic attack without mutating game state.

        Caller validates turn/action economy, line-of-sight, target, conditions,
        modifiers and action key uniqueness; then commits damage to its own
        authoritative store. No special abilities or effects are inferred.
        """
        from dataclasses import asdict
        from dm_engine.rules import Outcome, resolve_attack

        candidates = {entry["creature_id"]: entry["definition"]
                      for entry in self.region_creatures(region_id, include_speculative=True)}
        if creature_id not in candidates:
            raise ValueError("Creature is not in the region")
        definition = candidates[creature_id]
        action = definition.get("actions", {}).get(action_id)
        if not action or action.get("resolution") != "single_attack_roll":
            raise ValueError("No implemented basic attack with that ID")
        if not action_key or type(target_ac) is not int or target_ac < 0:
            raise ValueError("A unique action key and valid target AC are required")
        if type(distance_ft) is not int or not 0 <= distance_ft <= action["range_ft"]:
            raise ValueError("Target outside attack range")
        if rank not in definition["encounter_profile"]["variants"]:
            raise ValueError("Unknown creature rank")
        variant=definition["encounter_profile"]["variants"][rank]
        stats=variant["ability_scores"]
        mod = (stats[action["attack_ability"]] - 10) // 2 + variant["proficiency_bonus"]
        stream = f"creature-attack:{region_id}:{creature_id}:{action_id}:{action_key}"
        rng = RNGService(seed)
        resolution = resolve_attack(rng.roll_d20(stream + ":hit"), mod, target_ac)
        damage_roll = None
        damage = 0
        if resolution.outcome in {Outcome.HIT, Outcome.CRITICAL_SUCCESS}:
            match = re.fullmatch(r"(\d+)d(\d+)", action["damage_dice"])
            if not match:
                raise ValueError("Invalid authored attack dice")
            count, sides = map(int, match.groups())
            if resolution.outcome == Outcome.CRITICAL_SUCCESS:
                count *= 2
            damage_mod = (stats[action["damage_ability"]] - 10) // 2
            expression = f"{count}d{sides}{damage_mod:+d}"
            damage_roll = rng.roll(stream + ":damage", expression)
            damage = max(0, damage_roll.total)
        return {"creature_id": creature_id, "action_id": action_id, "rank":rank,
                "action_key": action_key, "resolution": asdict(resolution),
                "damage_roll": asdict(damage_roll) if damage_roll else None,
                "raw_damage": damage, "damage_type": action["damage_type"],
                "state_mutated": False}
