"""Read-only, structured access to authored Pliny world facts for any narrator.

Catalog queries do not mutate campaigns, create enemies, or treat prose as
mechanically implemented rules. Creature candidates are not automatically hostile.
"""
from __future__ import annotations

from copy import deepcopy
from fractions import Fraction
import json
import re
import math
from pathlib import Path
from typing import Any

from dm_engine.rng import RNGService


class WorldCatalog:
    """Project-local lore and rule indexes keyed by stable authored IDs."""

    # Local search vocabulary only. Never resolve transaction IDs through aliases.
    STOCK_TERMS = {"furs": {"fur"}}

    # Explicit game supplies. Their listing makes no regional production claim.
    COMMON_SUPPLIES = frozenset({"rope_hempen", "rations", "torch", "dagger", "sling", "waterskin"})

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
            if not hasattr(self,"_item_index"):
                data = self._read("rules/pliny_items.json")
                self._item_index = {**self._read("rules/items.json")["items"], **data["weapons"],
                                    **data["equipment"], **data.get("trade_goods", {})}
            return self._item_index
        if kind not in self.SOURCES:
            kinds = sorted([*self.SOURCES, "naming", "class", "spell", "item"])
            raise ValueError(f"Unknown catalog kind: {kind}. Choose one of {', '.join(kinds)}")
        path, section = self.SOURCES[kind]
        return self._read(path)[section]

    def ids(self, kind: str) -> list[str]:
        """Return stable IDs, sorted for reproducible selection."""
        return sorted(self._entries(kind))

    def lookup(self, kind: str, entry_id: str) -> dict[str, Any]:
        """Return an independent copy of the exact authored entry."""
        if kind == "magic_item" and isinstance(entry_id,str) and entry_id.startswith("gift1__"):
            from dm_engine.rewards import rule
            return rule(self,entry_id)
        if kind == "naming":
            if entry_id == "metadata":
                raise KeyError(entry_id)
            return deepcopy(self._read("world/naming_conventions.json")[entry_id])
        if kind == "treasure" and entry_id in self._entries("magic_item"):
            raise ValueError(f"Use lookup with kind magic_item for {entry_id}")
        entries = self._entries(kind)
        if kind == "region" and entry_id not in entries:
            raise KeyError(f"Unknown region {entry_id!r}. Copy Region ID from context or read ids with args ['region'].")
        if kind in {"item", "magic_item"} and entry_id not in entries:
            other = "magic_item" if kind == "item" else "item"
            if entry_id in self._entries(other):
                raise KeyError(f"Use lookup with kind {other} for {entry_id}")
        return deepcopy(entries[entry_id])

    @staticmethod
    def validate_filters(min_cr,max_cr,movement):
        if any(type(n) not in (int,float) or not math.isfinite(n) or n<0
               for n in ([min_cr] if max_cr is None else [min_cr,max_cr])) or (max_cr is not None and max_cr<min_cr):
            raise ValueError("Invalid CR interval")
        if movement not in (None,"swim","walk","fly","climb"):
            raise ValueError("Unsupported movement mode")

    def traits(self,creature_id,c):
        from dm_engine.wild_shape import category
        rules=self._read("rules/wild_shape.json")
        v=c["encounter_profile"]["variants"]["typical"]
        return dict(size=self._read("rules/creature_sizes.json")["sizes"][creature_id],
                    senses=deepcopy(c["mechanical_stats"].get("senses") or []),
                    category=category(rules,creature_id,c),movement=deepcopy(v["movement_modes"]),
                    cr=float(Fraction(str(v["challenge_rating"]))))

    def regional_evidence(self, region_id, *, year=79, claim_id=None, include_comparisons=False,
                          comparison_item_ids: list[str] | None = None):
        """Reviewed, dated passages for one region. Returns no unreviewed dossier prose."""
        self.lookup("region", region_id)
        if type(year) is not int or not year:
            raise ValueError("Supply a nonzero historical year")
        if claim_id is not None and (not isinstance(claim_id, str) or not claim_id.strip()):
            raise ValueError("Supply a claim ID or omit it")
        from dm_engine.dossier_review import PLAY_CLASSES, COMPARISONS, verified_fields

        if type(include_comparisons) is not bool:
            raise ValueError("include_comparisons requires a boolean")
        allowed = PLAY_CLASSES | COMPARISONS if include_comparisons else PLAY_CLASSES

        if comparison_item_ids is not None:
            if (not include_comparisons or claim_id is not None or not isinstance(comparison_item_ids, list)
                    or not 1 <= len(comparison_item_ids) <= 8
                    or any(not isinstance(k, str) or not k.strip() or len(k) > 128 for k in comparison_item_ids)):
                raise ValueError("Use comparison_item_ids with one to eight IDs, include_comparisons true and no claim_id")
            pack = self.region_bible(region_id)
            reviews = pack.get("catalog_reviews", {}).get("magic_item", {})
            wanted = {ref for k in comparison_item_ids if k in pack["magic_item_ids"]
                      and reviews.get(k, {}).get("magic_basis") == "comparison only"
                      for ref in reviews[k]["comparison_ids"]}
            return [deepcopy(row) for row in self._read("world/regional_evidence.json")["claims"]
                    if row["region_id"] == region_id and row["as_of_year"] == year
                    and row["classification"] in COMPARISONS and row["id"] in wanted]

        register = self._read("world/regional_evidence.json")
        rows = [row for row in register["claims"]
                if row["region_id"] == region_id and row["as_of_year"] == year]
        review = register.get("paragraph_reviews", {}).get(region_id, {})
        fields = verified_fields(self.region_bible(region_id), rows, review) if rows and review else {}
        result = []
        for row in rows:
            if row.get("classification") not in allowed:
                continue
            if claim_id is not None and row["id"] != claim_id:
                continue
            links = {field: item["limit"] for field, item in fields.items() if row["id"] in item["claims"]}
            record = deepcopy(row)
            if links:
                record["dossier_links"] = links
            result.append(record)
        return result

    def fauna_evidence(self, region_id, *, year=79):
        """Only reviewed associations with a stated applicable year."""
        self.lookup("region",region_id)
        if type(year) is not int or year==0:
            raise ValueError("Supply a nonzero historical year")
        return [deepcopy(row) for row in self._read("world/fauna_evidence.json")["claims"]
                if row["region_id"]==region_id and row["from_year"]<=year<=row["through_year"]]

    def region_creatures(self, region_id: str, *, min_cr: float = 0,
                         max_cr: float | None = None, include_speculative: bool = False, movement=None) -> list[dict[str, Any]]:
        """Return region-scoped natural-history creatures with numeric CR.

        All-region entries apply to catalogued regions only. Hybrids are
        separate because many are cultures or playable species, not enemies.
        """
        self.lookup("region", region_id)
        self.validate_filters(min_cr,max_cr,movement)
        results = []
        for creature_id, definition in sorted(self._entries("creature").items()):
            if not include_speculative and definition.get("default_candidate") is False:
                continue
            regions = definition.get("region_ids", [])
            if region_id not in regions and "all" not in regions:
                continue
            if movement and not definition["encounter_profile"]["variants"]["typical"]["movement_modes"].get(movement):
                continue
            stats = definition["mechanical_stats"]
            cr = float(Fraction(str(stats["challenge_rating"])))
            if cr >= min_cr and (max_cr is None or cr <= max_cr):
                results.append({"creature_id": creature_id, "cr": cr,
                                "definition": deepcopy(definition)})
        self._apply_reviews(results, self.region_bible(region_id), "creature", "creature_id")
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
                "description":c.get("pliny_description"),"venom_note":c.get("venom_note"),**c["encounter_profile"], **self.traits(creature_id,c), "actions":c["actions"]}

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

    def regional_content(self, region_id: str, kind: str, *, min_cr=0, max_cr=None, movement=None,
                         item_query: str | None = None, magic_names: list[str] | None = None,
                         creature_ids: list[str] | None = None,
                         evidence_year: int | None = None) -> list[dict[str, Any]]:
        """Resolve stable IDs from the regional bible rather than invent recommendations."""
        requested_creatures = None
        if kind == "npc":
            raise ValueError("For encounter roles such as priests and oracles use creature with creature_ids. "
                             "For actual meetings check campaign_recall.")
        if creature_ids is not None:
            if (kind != "creature" or not isinstance(creature_ids, list)
                    or not 1 <= len(creature_ids) <= 8
                    or any(not isinstance(k, str) or not k.strip() or len(k) > 128 for k in creature_ids)):
                raise ValueError("Use creature_ids with one to eight creature names or IDs")
            requested_creatures = {k.strip().casefold() for k in creature_ids}
        if magic_names is not None:
            if kind != "magic_item" or not isinstance(magic_names, list) or not 1 <= len(magic_names) <= 8:
                raise ValueError("Use magic_names with one to eight magic_item names or IDs")
            if any(not isinstance(name, str) or not name.strip() or len(name) > 128 for name in magic_names):
                raise ValueError("Use nonempty magic_names up to 128 characters each")
        if kind != "item" and item_query is not None:
            raise ValueError("Use item_query only for regional item stock")
        if evidence_year is not None:
            if kind not in ("item", "patron", "people", "magic_item", "creature", "spell", "location", "place"):
                raise ValueError("Use evidence_year only for regional items, spells, patrons, people, magic items, creatures and locations")
            if type(evidence_year) is not int or evidence_year != 79:
                raise ValueError("The regional register covers 79 CE only")
        if kind == "place":
            kind = "location"
        if kind!="creature" and (min_cr!=0 or max_cr is not None or movement is not None):
            raise ValueError("Use creature filters with creature content")
        if kind == "dungeon_type":
            self.lookup("region",region_id)
            return [{"id":key,"definition":deepcopy(row)} for key,row in sorted(self._entries(kind).items())
                    if region_id in row["region_ids"] or "all" in row["region_ids"]]
        keys = {"creature": "creature_ids", "magic_item": "magic_item_ids",
                "item": "trade_good_ids", "patron": "patron_ids", "spell": "spell_ids",
                "people": "culture_ids", "hybrid": "hybrid_ids",
                "location": "location_ids", "faction": "faction_ids"}
        if kind == "treasure":
            raise ValueError("Use regional_content with kind magic_item for enchanted treasures or item for ordinary goods")
        if kind not in keys:
            raise ValueError(f"Unsupported regional content kind: {kind}. Choose dungeon_type or {', '.join(sorted(keys))}")
        if kind == "creature":
            candidates = self.region_creatures(region_id, min_cr=min_cr, max_cr=max_cr, movement=movement)
            evidence = ({r["id"]: r for r in self.regional_evidence(region_id, year=evidence_year)}
                        if evidence_year is not None else {})
            fauna = {}
            for claim in self.fauna_evidence(region_id, year=79):
                fauna.setdefault(claim["creature_id"], []).append(claim)
            records = []
            for row in candidates:
                key = row["creature_id"]
                definition = row["definition"]
                if requested_creatures is not None and requested_creatures.isdisjoint(
                        label.casefold() for label in (key, definition.get("name"), definition.get("name_en"),
                                                       *definition.get("aliases", []), definition.get("field_clue")) if label):
                    continue
                record = {"id": key, "definition": definition}
                for field in ("evidence_ids", "evidence_limit"):
                    if field in row:
                        record[field] = row[field]
                if key in fauna:
                    record["fauna_evidence_ids"] = [c["id"] for c in fauna[key]]
                if evidence_year is not None:
                    fields = ("id", "name", "name_en", "type", "evidence_status")
                    record["definition"] = {k: definition[k] for k in fields if k in definition}
                    record["cr"] = row["cr"]
                    record["evidence"] = [deepcopy(evidence[k]) for k in record.get("evidence_ids", []) if k in evidence]
                    record["fauna_evidence"] = fauna.get(key, [])
                    record.setdefault("evidence_limit", "Game eligibility alone proves no local presence or sighting.")
                records.append(record)
            return records
        pack = self.region_bible(region_id)
        records = [{"id": key, "definition": self.lookup(kind, key)}
                   for key in pack.get(keys[kind], [])]
        if magic_names is not None:
            requested = {name.strip().casefold() for name in magic_names}
            records = [row for row in records if row["id"].casefold() in requested
                       or row["definition"]["display_name"].casefold() in requested]
        self._apply_reviews(records, pack, kind, "id")
        if kind == "item":
            if item_query is not None:
                from dm_engine.campaign_recall import words
                if not isinstance(item_query, str) or len(item_query) > 128 or not words(item_query):
                    raise ValueError("Use one to 128 characters of item name or ID")
                terms = words(item_query)
                exact = item_query.strip().casefold()
                if exact in pack["trade_good_ids"]:
                    records = [row for row in records if row["id"] == exact]
                else:
                    def matches(row):
                        label = row["id"] + " " + row["definition"].get("display_name", "")
                        return terms <= (words(label) | self.STOCK_TERMS.get(row["id"], set()))
                    records = [row for row in records if matches(row)]
        if records and evidence_year is not None:
            evidence = {r["id"]: r for r in self.regional_evidence(region_id, year=evidence_year)}
            for row in records:
                if kind == "location":
                    definition = row["definition"]
                    # Broad dossier leads may include later sources or refer to another site.
                    definition.pop("source_refs", None)
                    row["evidence_limit"] = definition["evidence_status"]
                    row["evidence_ids"] = ([] if definition["evidence_status"].startswith("invented")
                                           else list(definition.get("evidence_ids", [])))
                if kind == "magic_item":
                    row.setdefault("evidence_limit", "Unreviewed game treasure. No historical provenance established.")
                if kind == "people":
                    fields = ("id", "name", "name_en", "region_ids", "evidence_status")
                    row["definition"] = {k: row["definition"][k] for k in fields if k in row["definition"]}
                    row.setdefault("evidence_limit", "Unreviewed setting association only.")
                    row["individual_limit"] = "Confirm identity, beliefs, languages and abilities from personal evidence."
                row["evidence"] = [deepcopy(evidence[k]) for k in row.get("evidence_ids", []) if k in evidence]
        if kind == "item":
            for row in records:
                if row.get("evidence_ids"):
                    review = pack["catalog_reviews"]["item"][row["id"]]
                    row["stock_basis"] = ("provenance caution" if review.get("caution_only")
                                          else "reviewed association")
                elif row["id"] in self.COMMON_SUPPLIES:
                    row["stock_basis"] = "game supply"
                    row["evidence_limit"] = "Ordinary game equipment. No claim of local manufacture or ancient price."
                else:
                    row["stock_basis"] = "unverified association"
                    row["evidence_limit"] = "Stock alone establishes no local origin, trade route or historical price."
        return records

    @staticmethod
    def _apply_reviews(records, pack, kind, id_field):
        """Annotate returned copies only. A shared definition has no global locality."""
        reviews = pack.get("catalog_reviews", {}).get(kind, {})
        for record in records:
            review = reviews.get(record[id_field])
            basis = {"patron": "patron_basis", "magic_item": "magic_basis"}.get(kind)
            if basis and isinstance(review, dict) and review.get(basis) == "comparison only":
                record[basis] = "comparison only"
                record["evidence_limit"] = review["evidence_limit"]
                continue
            if isinstance(review, dict) and review.get("evidence_ids") and review.get("evidence_limit"):
                if kind == "patron" and "patron_basis" in review:
                    record["patron_basis"] = review["patron_basis"]
                record.update(evidence_ids=deepcopy(review["evidence_ids"]),
                              evidence_limit=review["evidence_limit"])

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
