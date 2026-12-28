"""Persistent, bounded, procedural cell graphs for Pliny campaigns.

The EncounterDirector owns the save transaction. This service never writes files
directly: map, actors, cursor, encounter and reward receipts commit together.
The narrator describes player intent; the graph and actor records are authority.
"""
from __future__ import annotations

from collections import deque
from functools import lru_cache
from itertools import combinations
from copy import deepcopy
import json
import math
from pathlib import Path

from dm_engine.actor_factory import stable_id, modifier
from dm_engine import world_danger as danger_rules
from dm_engine.rng import RNGService
from dm_engine.loot_integration import add_loot_to_character

SIZE_BANDS = {"small": (5, 7), "medium": (8, 12), "large": (13, 18)}
RARITIES = ("mundane", "common", "uncommon", "rare", "very_rare", "legendary")
MAX_PARTY = 6
MAX_ENEMIES = 6
MAX_NOTES_PER_CELL = 12
CELL_KINDS = ("entry", "passage", "guard", "cache", "feature", "boss")


def _key(key):
    if not isinstance(key, str) or not key.strip() or len(key) > 160:
        raise ValueError("A stable nonempty key (up to 160 characters) is required")
    return key


def load_types(data: Path):
    return json.loads((data / "world" / "dungeon_types.json").read_text(encoding="utf8"))["types"]


def distances(graph, start):
    result = {start: 0}
    q = deque([start])
    while q:
        node = q.popleft()
        for nxt in graph[node]:
            if nxt not in result:
                result[nxt] = result[node] + 1
                q.append(nxt)
    return result


@lru_cache(maxsize=14)
def _tree_plans(num):
    """Enumerate (depth, side paths) with one or two side paths."""
    arms = 1 + int(num > 14)
    plans = []
    for depth in range(1, min(num, 8)):
        remaining = num - depth - 1
        # Each attachment has two spine neighbors, so it can take one arm.
        for anchors in combinations(range(1, depth), arms):
            if arms == 1 and 1 <= remaining <= depth - anchors[0]:
                plans.append((depth, ((anchors[0], remaining),)))
            elif arms == 2:
                a, b = anchors
                for length in range(1, depth - a + 1):
                    if 1 <= remaining - length <= depth - b:
                        plans.append((depth, ((a, length), (b, remaining - length))))
    return tuple(plans)


BOSS_CHANCE = {"small": 50, "medium": 80, "large": 100}
LOOP_CHANCE = 75


def roll_boss(size, rng):
    return rng.randint(1, 100) <= BOSS_CHANCE[size]


def _make_tree(num, depth, paths):
    graph = {str(i): [] for i in range(1, num + 1)}

    def extend(start, first, length):
        for i in range(first, first + length):
            graph[str(start)].append(str(i))
            graph[str(i)].append(str(start))
            start = i

    extend(1, 2, depth)
    first = depth + 2
    for anchor, length in paths:
        extend(anchor + 1, first, length)
        first += length
    return graph


@lru_cache(maxsize=256)
def _passages(num, depth, paths):
    """Legal single shortcuts. Keep a farthest room off the cycle."""
    graph = _make_tree(num, depth, paths)
    available = [v for v in graph if v != "1" and len(graph[v]) < 3]
    choices = []
    for a, b in combinations(available, 2):
        if b in graph[a]:
            continue
        span = distances(graph, a)[b]
        graph[a].append(b)
        graph[b].append(a)
        levels = distances(graph, "1")
        deepest = max(levels.values())
        if any(len(graph[v]) == 1 and levels[v] == deepest for v in graph):
            choices.append((a, b, span))
        graph[a].pop()
        graph[b].pop()
    # Prefer a real alternative corridor over skipping a single room.
    return tuple(c for c in choices if c[2] >= 3) or tuple(choices)


def build_graph(num, size, rng, layout="axis"):
    """One safe entrance, at least one fork, and at most one independent cycle."""
    low, high = SIZE_BANDS[size]
    if not low <= num <= high:
        raise ValueError("Room count outside size band")
    plans = _tree_plans(num)
    if layout == "court":
        shallowest = plans[0][0]
        plans = [plan for plan in plans if plan[0] == shallowest]
    elif layout == "stairs":
        plans = [plan for plan in plans if plan[0] == plans[-1][0]]
    elif layout == "gallery":
        longest = max(max((n for _, n in paths), default=0) for _, paths in plans)
        plans = [plan for plan in plans if max((n for _, n in plan[1]), default=0) == longest]
    elif layout != "axis":
        raise ValueError("Unknown layout")
    depth, paths = rng.choice(plans)
    graph = _make_tree(num, depth, paths)
    if rng.randint(1, 100) <= LOOP_CHANCE:
        a, b, _ = rng.choice(_passages(num, depth, paths))
        graph[a].append(b)
        graph[b].append(a)
        graph[a].sort(key=int)
        graph[b].sort(key=int)
    depths = distances(graph, "1")
    leaves = (v for v in graph if len(graph[v]) == 1)
    far = max(leaves, key=lambda v: (depths[v], int(v)))
    return graph, far


# Minimum party mean, inclusive small and medium d20 ceilings.
SIZE_CUTOFFS = ((17, 5, 12), (11, 7, 14), (5, 9, 16), (1, 11, 17))
# Exclusive percentile ceilings for legendary, guarded rare+, quiet rare+, uncommon+.
ROOM_CUTOFFS = {"small": (2, 12, 6, 30), "medium": (3, 16, 9, 37),
                "large": (4, 20, 12, 44)}


def rolled_size(levels, roll):
    total = sum(levels)
    for minimum, small, medium in SIZE_CUTOFFS:
        if total >= minimum * len(levels):
            return "small" if roll <= small else "medium" if roll <= medium else "large"
    raise ValueError("Party levels must start at one")


def room_tiers(graph, guards, rng, size):
    """Spend a separate stream in graph order. Only occupied cells can be legendary."""
    legendary, guarded, quiet, special = ROOM_CUTOFFS[size]
    result = {"1": "common"}
    awarded = False
    for cell in graph:
        if cell == "1":
            continue
        roll = rng.randrange(100)
        if cell in guards and not awarded and roll < legendary:
            result[cell] = "legendary"
            awarded = True
        elif roll < (guarded if cell in guards else quiet):
            result[cell] = "rare"
        elif roll < special:
            result[cell] = "uncommon"
        else:
            result[cell] = "common"
    return result


class DungeonDirector:
    def __init__(self, director):
        self.d = director
        self.gs = director.gs
        self.types = load_types(director.factory.data)
        self.dungeons = director.dungeons
        self.world = director.world
        self.region = director.region
        self.seed = director.seed

    def rng(self, key, purpose):
        return RNGService(self.seed).get_stream(f"dungeon-v2:{self.region}:{key}:{purpose}")

    def _get(self, key):
        row = self.dungeons.get(key)
        if not row or row.get("schema_version") != 2:
            raise ValueError("Unknown procedural dungeon")
        return row

    def _idle(self):
        if any(e["state"]["status"] == "active" for e in self.d.encounters.values()):
            raise ValueError("Resolve or retreat from active combat first")

    def _party(self, ids):
        if ids is None:
            active = self.d.campaign["characters"].get("active_character_id")
            ids = [active] if active else []
        if not isinstance(ids,list) or not 1<=len(ids)<=MAX_PARTY or len(set(ids))!=len(ids):
            raise ValueError(f"A party of 1–{MAX_PARTY} unique player IDs is required")
        result = [self.d.actor(i) for i in ids]
        if any(p.character_type!="pc" or p.hp_current<=0 for p in result):
            raise ValueError("Party must consist of living player characters")
        return result

    def available_types(self):
        return {k: deepcopy(v) for k,v in self.types.items() if self.region in v["region_ids"] or "all" in v["region_ids"]}

    def _location(self,location_id):
        if location_id is None: return None
        site=self.world.lookup("location",location_id)
        if self.region not in site["region_ids"]: raise ValueError("Discovery site is not in current region")
        return {"id":location_id,"name":site["name"],"relationship":"nearby fictional dungeon, not the historical site itself"}

    def _ids(self,ids):
        return list(ids) if isinstance(ids,list) else [self.d.campaign["characters"].get("active_character_id")] if ids is None else ids

    def _options(self, typ):
        # A regional type has an authored habitat-appropriate local pool.
        # Common inhabited types use inhabitants, not wandering wildlife.
        if typ["population"]=="human": return []
        allowed=set(typ["creature_ids"])
        generic="all" in typ["region_ids"]
        choices=[]
        for item in self.world.region_creatures(self.region):
            c=item["definition"]; profile=c["encounter_profile"]
            if not profile["default_hostile_candidate"]: continue
            if generic:
                if c["type"] not in {"beast","monstrosity","elemental","spirit","undead"}: continue
            elif item["creature_id"] not in allowed: continue
            for rank,variant in profile["variants"].items():
                # Generic land cavern does not get exclusively swimming fauna.
                if generic and max(variant["movement_modes"].get(m,0) for m in ("walk","climb","burrow"))<15: continue
                choices.append(("creature",item["creature_id"],rank,variant["xp"]))
        return choices

    def _populate(self,key,cell,typ,pressure,budget,boss,apex=None):
        rng=self.rng(key,"enemies:"+cell)
        creatures=[o for o in self._options(typ) if danger_rules.FLOORS.get(o[1],1)<=pressure]
        cap=danger_rules.LEADER[pressure-1]
        if typ["id"]=="bandit_hideout":
            cap=min(cap,4 if boss else 3)
        named=[("named",n,None,40*n+15*n*n) for n in range(1,cap+1)]
        options=creatures+named
        target_count=rng.choice((2,3,4,5) if boss else (1,2,2,3))
        possible=[o for o in options if o[3]<=budget]
        if not possible:
            raise ValueError("No suitable dungeon threat in budget")
        minimum=min(o[3] for o in possible)
        target_count=max(1,min(target_count,budget//minimum))
        if boss:
            target_count=max(target_count,min(MAX_ENEMIES,math.ceil(budget/max(o[3] for o in possible))))
            # Reserve the minimum named-character budget for the leader.
            target_count=min(target_count,1+(budget-55)//minimum)
        left=budget
        picks=[]
        if apex:
            picks.append(("creature", *apex))
            target_count=0
        for index in range(target_count):
            remain=target_count-index-1
            feasible=[o for o in possible if o[3]<=left-minimum*remain]
            if not feasible: break
            target=left/(remain+1)
            # Boss must be a real named character when affordable; allocate a
            # larger share to the leader, with thematic guards as budget allows.
            if boss and index==0:
                leaders=[o for o in feasible if o[0]=="named"]
                if not leaders: raise ValueError("Boss budget cannot accommodate a named leader")
                feasible=leaders
                target=max(target,left*.70)
            best=min(feasible,key=lambda o:abs(o[3]-target))
            strong=[o for o in feasible if o[3]>=max(minimum,best[3]*.60)
                    and abs(o[3]-target)<=abs(best[3]-target)+max(25,target*.35)]
            weights=[(5 if o[0]=="creature" else 1)*(2 if o[2]=="typical" else 1)
                     /(1+abs(o[3]-target)/max(1,target)) for o in strong]
            pick=best if boss and index==0 else rng.choices(strong,weights=weights)[0]
            picks.append(pick); left-=pick[3]
        enemy_ids=[]; planned=[]
        for i,(kind,ident,rank,xp) in enumerate(picks):
            actor_key=f"dungeon-v2:{key}:{cell}:{i}"
            if kind=="named":
                spec=self.d.named(actor_key,level=ident,class_id=rng.choice(typ["npc_classes"]))
                actor=self.d.actor(spec["id"])
                if boss and i==0:
                    from dm_engine.workshops import issue
                    issue(self.d,actor)
            else:
                actor=self.d.factory.creature(self.d.cid,self.region,ident,actor_key,rank=rank)
            actor.profile.update(dungeon_key=key,dungeon_cell=cell,dungeon_boss=bool(boss and i==0))
            self.d._save_actor(actor)
            enemy_ids.append(actor.id)
            planned.append({"id":actor.id,"name":actor.name,"kind":kind,"level":actor.level,
                "creature_id":ident if kind=="creature" else None,"rank":rank,
                "class_id":actor.class_id,"xp":xp,"hp":actor.hp_max,"ac":actor.ac,
                "boss":bool(boss and i==0)})
        return enemy_ids,planned,sum(p[3] for p in picks)

    def _cache(self,key,cell,pressure,boss,legendary=False):
        rng=self.rng(key,"loot-tier:"+cell)
        level=danger_rules.LEADER[pressure-1]
        max_rank=2 if level<5 else 3 if level<11 else 4 if level<17 else 5
        # The grade is fixed now, not the item, amount, gems or currency.
        available=["mundane"]+[r for r in RARITIES[1:max_rank+1] if self.d.loot._magic_candidates(r,self.region,strict_region=True)]
        weights={"mundane":65 if not boss else 25,"common":24,"uncommon":13,"rare":7,"very_rare":3,"legendary":1}
        rarity=available[-1] if legendary else rng.choices(available,weights=[weights[r] for r in available])[0]
        richness=1 if level<5 else 2 if level<11 else 3 if level<17 else 4
        if legendary: richness=min(4,richness+2)
        elif boss: richness=min(4,richness+1)
        container_type=("small_chest","ruin_cache","large_chest","hoard_dragon_lair")[richness-1]
        id=stable_id("cache",self.d.cid,key,cell)
        label=("Small storage chest","Sealed cache","Large strongbox","Reinforced treasure chest")[richness-1]
        return {"id":id,"room":int(cell),"cell_id":cell,"type":container_type,"label":label,
                "rarity":rarity,"richness":richness,"receipt":None}

    def generate(self,key,*,place_type=None,type_id=None,size=None,player_ids=None,location_id=None,difficulty=None,danger_tier=None):
        _key(key)
        if size is not None and size not in SIZE_BANDS: raise ValueError("Unknown size")
        request={"region_id":self.region,"type_id":type_id,"size":size,"location_id":location_id,
                 "party_ids":self._ids(player_ids),"difficulty":difficulty}
        if danger_tier is not None: request["danger_tier"]=danger_rules.validate_tier(danger_tier)
        if place_type is not None:
            if type_id is not None:
                raise ValueError("Choose place_type or type_id, never both")
            request["place_type"]=place_type
        if key in self.dungeons:
            existing=self._get(key)
            if existing["request"]!=request: raise ValueError("Dungeon key already used for a different request")
            return deepcopy(existing)
        self._idle()
        if self.gs.get("active_dungeon"): raise ValueError("Leave the active dungeon before generating another")
        party=self._party(player_ids)
        anchor=self._location(location_id)
        danger=difficulty or self.d.campaign["settings"].get("difficulty","standard")
        if danger not in {"easy","standard","hard"}: raise ValueError("Dungeon difficulty must be easy, standard or hard")
        types=self.available_types()
        rng=self.rng(key,"shape")
        plans={t["place_type"]:t for t in types.values() if "place_type" in t}
        local=types[self.region+"_dungeon"]
        if place_type is not None:
            if not isinstance(place_type,str) or place_type not in plans:
                raise ValueError("Choose place_type from "+", ".join(plans))
            type_id=plans[place_type]["id"]
        if type_id is not None and (not isinstance(type_id,str) or type_id not in types): raise ValueError("Dungeon type unavailable in this region")
        # Unspecified sites retain the historical region-first distribution.
        if type_id is None:
            type_id=rng.choices(["bandit_hideout","abandoned_storehouse","natural_cavern",
                                 "border_redoubt",local["id"]],weights=[1,1,1,1,8])[0]
        typ=types[type_id]
        architecture=typ.get("place_type",local["architecture"])
        plan=plans[architecture]
        labels=typ["room_labels"]
        regional=local["regional_plan"]
        if typ.get("place_type")==regional["place_type"]:
            labels={**labels,**regional["labels"]}
        size_roll=rng.randint(1,20)
        actual_size=size or rolled_size([p.level for p in party],size_roll)
        count=rng.randint(*SIZE_BANDS[actual_size])
        layout=typ.get("layout","axis")
        graph,far=build_graph(count,actual_size,rng,layout)
        depth=distances(graph,"1")
        combat_n=min(8,max(1,round((count-1)*rng.uniform(.40,.57))))
        # Independent from the graph and the room rarity stream.
        boss = far if roll_boss(actual_size, self.rng(key, "boss-presence")) else None
        choices=[c for c in graph if c not in {"1",boss}]
        guards=set(rng.sample(choices,combat_n-int(boss is not None)))
        if boss: guards.add(boss)
        safe=[c for c in graph if c!="1" and c not in guards]
        caches={rng.choice(safe)}
        loot_n=min(6,max(1,round((count-1)*rng.uniform(.25,.40))))
        if boss and (actual_size=="large" or rng.random()<.8): caches.add(boss)
        for c in rng.sample([c for c in graph if c!="1" and c not in caches],min(max(0,loot_n-len(caches)),count-1-len(caches))):
            caches.add(c)
        tiers=room_tiers(graph,guards,self.rng(key,"room-rarity"),actual_size)
        for c,tier in tiers.items():
            if tier=="legendary" and c not in caches:
                if len(caches)>=6:
                    # Protect the boss and at least one quiet cache.
                    protected={next(n for n in safe if n in caches)}
                    if boss: protected.add(boss)
                    caches.remove(next(n for n in graph if n in caches-protected))
                caches.add(c)
        decor=self.rng(key,"architecture")
        details={"1":decor.choice(plan["thresholds"]),
                 decor.choice(safe):local["local_detail"]}
        cells={};containers={}
        site_tier=danger_rules.roll(self.rng(key,"danger"),architecture,danger_tier,typ["creature_ids"])
        scale={"easy":.75,"standard":1,"hard":1.3}[danger]
        for c in graph:
            kind="entry" if c=="1" else "boss" if c==boss else "guard" if c in guards else "cache" if c in caches else rng.choice(("passage","feature"))
            tier=tiers[c]
            legendary=tier=="legendary"
            pressure=min(7,site_tier+int(legendary))
            base=round(danger_rules.BUDGET[pressure-1]*scale)
            if kind in {"guard","boss"}:
                # Raw XP is a heuristic (named NPCs can be dangerous at
                # the same budget); use encounter fractions appropriate to a
                # sustained multi-room expedition rather than road fights.
                budget=max(55,int(base*(1.0 if kind=="boss" or legendary else (.25+.25*depth[c]/max(depth.values())))))
                apex=None
                if kind=="boss" and pressure==7 and typ["population"]=="mixed" and "all" not in typ["region_ids"]:
                    apex=danger_rules.apex(self.rng(key,"apex"),self.world.region_creatures(self.region),
                                            danger,typ["creature_ids"])
                    if apex:
                        budget=apex[2]
                ids,planned,xp=self._populate(key,c,typ,pressure,budget,kind=="boss",apex)
            else: budget=0;ids=[];planned=[];xp=0
            container_ids=[]
            if c in caches:
                box=self._cache(key,c,pressure,kind=="boss",legendary)
                containers[box["id"]]=box
                container_ids.append(box["id"])
            descriptors={"entry":"A defensible threshold; the only outside access.",
                         "passage":"A traversable connecting cell with no planned encounter or container.",
                         "guard":"A guard position. Only unresolved enemies block onward exploration.",
                         "cache":"A quiet storage or recovery cell with a registered container.",
                         "feature":"A quiet place for inspection and local narrative details; no mechanical hazard assumed.",
                         "boss":"An inner stronghold. Check the saved status of its leader and retinue."}
            detail=plan["legendary_scene"] if legendary else details.get(c,"")
            variant=plan.get(tier+"_room")
            cells[c]={"id":c,"label":labels[kind],"kind":kind,
                      "room_rarity":tier,"variant":variant,"detail":detail,
                      "description":" ".join(filter(None,[variant,detail,descriptors[kind]])),
                      "links":graph[c],"depth":depth[c],"encounter_key":f"dungeon-v2:{key}:room:{c}" if ids else None,
                      "danger_tier":pressure,"enemy_ids":ids,"planned_enemies":planned,"budget":budget,"estimated_xp":xp,
                      "budget_warning":bool(ids and xp<.60*budget),
                      "container_ids":container_ids,"visited":False,"visits":0,
                      "status":"unresolved" if ids else "quiet","notes":[]}
        title=f"{typ['title']} of the {rng.choice(typ['name_fragments'])}"
        # Make even a repeated base name independently identifiable.
        if any(d.get("name")==title for d in self.dungeons.values()):
            title+=f" ({stable_id('site',self.d.cid,key)[-6:]})"
        dungeon={"danger_tier":site_tier,"layout":layout,"place_type":architecture,"source_refs":list(dict.fromkeys(typ["source_refs"]+local["source_refs"])),
                 "schema_version":2,"key":key,"name":title,"request":request,"region_id":self.region,"anchor":anchor,
                 "type_id":type_id,"type_title":typ["title"],"setting":typ["setting"],"evidence_note":typ["evidence_note"],
                 "size":actual_size,"size_roll":size_roll,"difficulty":danger,"cell_count":count,"entry_cell":"1","boss_cell":boss,
                 "party_ids":[p.id for p in party],"party_levels":{p.id:p.level for p in party},
                 "cells":cells,"containers":containers,"entry_count":0,"move_receipts":{},"note_receipts":{},
                 "rest_receipts":{},"rest_hours":0}
        self.dungeons[key]=dungeon
        return deepcopy(dungeon)

    def _current(self,key=None):
        cursor=self.gs.get("active_dungeon")
        if not cursor or (key is not None and cursor["key"]!=key): raise ValueError("Enter the specified dungeon first")
        d=self._get(cursor["key"])
        if d["region_id"]!=self.region: raise ValueError("Dungeon outside current region")
        return d,cursor,d["cells"][cursor["cell_id"]]

    def _alive(self,d):
        active_ids = {r["character_id"] for r in self.d.campaign["characters"]["roster"]}
        if not set(d["party_ids"]) <= active_ids:
            raise ValueError("This frozen dungeon party includes a departed character; its map remains historical")
        if not any(self.d.actor(id).hp_current>0 for id in d["party_ids"]):
            raise ValueError("No living party member can explore")

    def enter(self,key):
        journey = self.gs.get("journey")
        if journey and journey.get("encounter", {}).get("state") != "pending":
            raise ValueError("Finish travel or reach a travel encounter before entering a dungeon")
        d=self._get(key)
        if d["region_id"]!=self.region: raise ValueError("Dungeon outside current region")
        self._idle();self._alive(d)
        current=self.gs.get("active_dungeon")
        if current:
            if current["key"]!=key: raise ValueError("Leave the active dungeon first")
            return self.look()
        if self.d.campaign["characters"].get("active_character_id") not in d["party_ids"]:
            self.d.campaign["characters"]["active_character_id"]=next(i for i in d["party_ids"] if self.d.actor(i).hp_current>0)
        self.gs["active_dungeon"]={"key":key,"cell_id":d["entry_cell"],"from_cell":None}
        d["entry_count"]+=1
        d["entry_moves"]=len(d["move_receipts"])
        self._visit(d["cells"][d["entry_cell"]])
        return self.look()

    @staticmethod
    def _visit(cell):
        cell["visited"]=True;cell["visits"]+=1

    def move(self,move_key,destination):
        _key(move_key)
        d,cursor,cell=self._current()
        destination=str(destination)
        if move_key in d["move_receipts"]:
            saved=d["move_receipts"][move_key]
            if saved["destination"]!=destination: raise ValueError("Movement key already used")
            return {**deepcopy(saved),"already_applied":True,"state":self.look()}
        self._idle();self._alive(d)
        if destination not in cell["links"]: raise ValueError("Destination is not adjacent to current cell")
        self.sync(cell)
        if cell["status"] in {"unresolved","retreated","defeated"} and destination!=cursor["from_cell"]:
            raise ValueError("An unresolved enemy cell permits retreat only to the previous cell")
        cursor.update(cell_id=destination,from_cell=cell["id"])
        self._visit(d["cells"][destination])
        receipt={"from":cell["id"],"destination":destination,"already_applied":False}
        d["move_receipts"][move_key]=receipt
        return {**receipt,"state":self.look()}

    def exit(self):
        d,cursor,cell=self._current()
        self._idle();self._alive(d)
        if cell["id"]!=d["entry_cell"]: raise ValueError("Return to the entrance before leaving")
        self.gs["active_dungeon"]=None
        d["last_exit_entry"]=d["entry_count"]
        d["last_exit_had_exploration"]=len(d["move_receipts"])>d.get("entry_moves",0)
        return {"key":d["key"],"name":d["name"],"exited":True}

    def sync(self,cell):
        key=cell["encounter_key"]
        if not key or key not in self.d.encounters: return cell["status"]
        e=self.d.encounters[key]
        if all(id in e.get("exits",{}) or self.d.actor(id).hp_current<=0 for id in e["enemy_ids"]): status="cleared"
        elif e["state"]["status"]=="active": status="engaged"
        elif e["state"]["status"]=="suspended": status="retreated"
        else: status="defeated"
        cell["status"]=status
        return status

    def fight(self,key,room=None,*,player_ids=None,count=None):
        d,cursor,cell=self._current(key)
        if room is not None and str(room)!=cell["id"]: raise ValueError("Combat must be in current dungeon cell")
        if player_ids is not None and player_ids!=d["party_ids"]: raise ValueError("Dungeon party is fixed at creation")
        if count is not None and count!=len(cell["enemy_ids"]): raise ValueError("Dungeon enemies are fixed at creation")
        if not cell["enemy_ids"]: raise ValueError("No enemies in this cell")
        ekey=cell["encounter_key"]
        if ekey in self.d.encounters:
            e=self.d.encounters[ekey]
            status=self.sync(cell)
            if status=="retreated":
                self._idle()
                # Same actors, HP/slots, turn and receipts, not a respawn.
                # Reconcile PC defeat flags after a different cell encounter.
                for member in e["state"]["combatants"]:
                    member["is_defeated"]=member["character_id"] in e.get("exits",{}) or self.d.actor(member["character_id"]).hp_current<=0
                self._alive(d)
                e["state"]["status"]="active"
                # Current actor may have been defeated during another encounter.
                engine=self.d._engine(e); state=engine.load_encounter(e["state"]["id"])
                if state.current_combatant.is_defeated:
                    engine.advance_turn(state.id);e["state"]=state.to_dict()
                cell["status"]="engaged"
            return deepcopy(e)
        self._idle();self._alive(d)
        result=self.d.start(ekey,player_ids=d["party_ids"],difficulty="boss" if cell["kind"]=="boss" else "standard",
                            _prepared_ids=cell["enemy_ids"],_dungeon_key=key,_dungeon_cell=cell["id"],_budget_override=cell["budget"])
        cell["status"]="engaged"
        return result

    def retreat(self,entry):
        d,_,cell=self._current(entry["dungeon_key"])
        if cell["id"]!=entry["dungeon_cell"]: raise ValueError("Not current dungeon encounter")
        if entry["state"]["status"]=="active":
            entry["state"]["status"]="suspended"
            entry.pop("ongoing",None)
            from dm_engine.combat_magic import expire_rites
            expire_rites(self.gs,entry)
            cell["status"]="retreated"
            for actor_id in entry["party_ids"] + entry["enemy_ids"]:
                actor=self.d.actor(actor_id)
                actor.conditions={k:v for k,v in actor.conditions.items() if v.get("encounter_id")!=entry["state"]["id"]}
                if actor.profile.get("temp_hp_effect",{}).get("encounter_id")==entry["state"]["id"]:
                    actor.temp_hp=0;actor.profile.pop("temp_hp_effect",None)
                self.d._save_actor(actor)
        return deepcopy(entry)

    def rest(self,dungeon_key,rest_key,*,kind="short",hit_dice=None):
        """Bounded expedition recovery; DM establishes safe elapsed time.

        Short rest in quiet/cleared cell spends finite player hit dice. Long
        rest requires a real exit after exploration; restores only living PCs.
        Dungeon enemies and containers NEVER reset. The campaign uses relative
        hours here, because calendar travel is not yet simulated end-to-end.
        """
        _key(rest_key)
        d=self._get(dungeon_key)
        if d["region_id"]!=self.region: raise ValueError("Dungeon outside current region")
        if kind not in {"short","long"}: raise ValueError("Rest kind must be short or long")
        if hit_dice is not None and (not isinstance(hit_dice,dict) or kind=="long"):
            raise ValueError("Hit dice map is for short rests only")
        if hit_dice is not None and (set(hit_dice)-set(d["party_ids"]) or any(type(n)is not int or n<0 for n in hit_dice.values())):
            raise ValueError("Invalid hit dice allocation")
        request={"kind":kind,"hit_dice":deepcopy(hit_dice)}
        receipts=d.setdefault("rest_receipts",{})
        if rest_key in receipts:
            saved=receipts[rest_key]
            if saved["request"]!=request: raise ValueError("Rest key already used")
            return {**deepcopy(saved),"already_applied":True}
        self._idle();self._alive(d)
        if kind=="short":
            _,_,cell=self._current(dungeon_key)
            if self.sync(cell) not in {"quiet","cleared"}: raise ValueError("Short rest requires a quiet or cleared cell")
            where=cell["id"]
        else:
            if self.gs.get("active_dungeon") or not d.get("last_exit_had_exploration") or d.get("last_exit_entry")==d.get("long_rest_after_exit"):
                raise ValueError("Long rest requires exiting after exploration, once per expedition")
            where="outside"
        from dm_engine.wild_shape import tick
        tick(self.d.campaign,600 if kind=="short" else 4800,d["party_ids"])
        actors=[self.d.actor(i) for i in d["party_ids"]]
        allocations={}
        for a in actors:
            if kind=="short":
                count=(min(a.hit_dice_current,max(0,math.ceil((a.hp_max-a.hp_current)/(a.hit_dice_size/2+1)))) if hit_dice is None else hit_dice.get(a.id,0))
                from dm_engine.survival import rest_skip
                if rest_skip(self.d._pc(a.id)):
                    if hit_dice is not None and count: raise ValueError("Defeated player cannot spend dice")
                    count=0
                if count>a.hit_dice_current: raise ValueError("Not enough hit dice")
                allocations[a.id]=count
        changes={}
        for a in actors:
            hp=a.hp_current;dice=a.hit_dice_current
            rolls=[]
            from dm_engine.survival import rest_skip
            skip=rest_skip(self.d._pc(a.id))
            if not skip:
                if kind=="short":
                    n=allocations[a.id]
                    r=self.rng(dungeon_key,"rest:"+rest_key+":"+a.id)
                    rolls=[r.randint(1,a.hit_dice_size) for _ in range(n)]
                    a.hp_current=min(a.hp_max,hp+sum(max(0,v+modifier(a.ability_scores.constitution)) for v in rolls))
                    a.hit_dice_current-=n
                else:
                    a.hp_current=a.hp_max
                    a.hit_dice_current=min(a.hit_dice_max,dice+(a.hit_dice_max+1)//2)
                    a.spell_slots={k:(maximum,maximum) for k,(_,maximum) in a.spell_slots.items()}
                    a.temp_hp=0
                    from dm_engine.treasure_magic import refresh
                    refresh(a.inventory)
                self.d._save_actor(a)
            changes[a.id]={"hp_before":hp,"hp_after":a.hp_current,"hit_dice_before":dice,
                           "hit_dice_after":a.hit_dice_current,"rolls":rolls,"skip_reason":skip}
        hours=1 if kind=="short" else 8
        if kind=="long":d["long_rest_after_exit"]=d["last_exit_entry"]
        d["rest_hours"]=d.get("rest_hours",0)+hours
        self.gs["dungeon_rest_hours"]=self.gs.get("dungeon_rest_hours",0)+hours
        from dm_engine.routes import advance
        events=advance(self.gs,hours)
        receipt={"request":request,"location":where,"hours":hours,"events":events,"changes":changes,"already_applied":False}
        receipts[rest_key]=receipt
        return deepcopy(receipt)

    def note(self,key,text):
        _key(key)
        if not isinstance(text,str) or not text.strip() or len(text)>400: raise ValueError("Cell note must be 1–400 characters")
        d,_,cell=self._current()
        if key in d["note_receipts"]:
            saved=d["note_receipts"][key]
            if saved!={"cell_id":cell["id"],"text":text}: raise ValueError("Note key already used")
            return deepcopy(saved)
        if len(cell["notes"])>=MAX_NOTES_PER_CELL: raise ValueError("Cell note limit reached")
        saved={"cell_id":cell["id"],"text":text}
        cell["notes"].append(text);d["note_receipts"][key]=saved
        return deepcopy(saved)

    def claim(self,key,container_id,recipient_id,*,accessible):
        d=self._get(key)
        box=d["containers"].get(container_id)
        if not box: raise ValueError("Unknown registered dungeon container")
        if box["receipt"] is not None: return {**deepcopy(box["receipt"]),"already_claimed":True}
        _,_,cell=self._current(key)
        self._idle()
        if container_id not in cell["container_ids"] or not accessible: raise ValueError("Container must be accessible in current cell")
        if recipient_id not in d["party_ids"] or self.d.actor(recipient_id).hp_current<=0: raise ValueError("Living dungeon party member required")
        if self.sync(cell) not in {"quiet","cleared"}: raise ValueError("Resolve this cell's enemies before opening loot")
        result=self.d.loot.roll_container_loot(box["type"],d["region_id"],"dungeon-v2:"+key,container_id,
                        strict_region=True,planned_rarity=box["rarity"])
        recipient=self.d._pc(recipient_id);summary=add_loot_to_character(recipient,result)
        receipt={"dungeon_key":key,"cell_id":cell["id"],"container_id":container_id,"recipient_id":recipient_id,
                 "region_id":d["region_id"],"rarity":box["rarity"],"loot":result.to_dict(),"summary":summary,"already_claimed":False}
        box["receipt"]=receipt
        return deepcopy(receipt)

    def summary(self,d):
        for cell in d["cells"].values(): self.sync(cell)
        seen=sum(c["visited"] for c in d["cells"].values())
        encounters=[c for c in d["cells"].values() if c["enemy_ids"]]
        defeated=sum(c["status"]=="cleared" for c in encounters)
        opened=sum(b["receipt"] is not None for b in d["containers"].values())
        status="unexplored" if not seen else "cleared" if seen==d["cell_count"] and defeated==len(encounters) else "fully_explored" if seen==d["cell_count"] else "partially_explored"
        active_ids = {r["character_id"] for r in self.d.campaign["characters"]["roster"]}
        return {"exploration_status":status,"party_available":set(d["party_ids"]) <= active_ids,
                "visited_cells":seen,"total_cells":d["cell_count"],
                "cleared_encounters":defeated,"total_encounters":len(encounters),
                "opened_containers":opened,"total_containers":len(d["containers"]),
                "boss_defeated":d["cells"][d["boss_cell"]]["status"]=="cleared" if d["boss_cell"] else None}

    def look(self):
        d,cursor,cell=self._current()
        self.sync(cell)
        actors=[self.d.actor(i) for i in cell["enemy_ids"]]
        party=[self.d.actor(i) for i in d["party_ids"]]
        def assess(room):
            if room["status"]=="cleared": return None
            exits=self.d.encounters.get(room.get("encounter_key"),{}).get("exits",{})
            return danger_rules.appraisal(party,[self.d.actor(i) for i in room["enemy_ids"] if i not in exits],self.d._budget)
        return {"danger_tier":d.get("danger_tier"),"appraisal":assess(cell),
                "approaches":{n:assess(d["cells"][n]) for n in cell["links"]},
                "key":d["key"],"name":d["name"],"type":d["type_title"],"region_id":d["region_id"],
                "current_cell":deepcopy(cell),"retreat_to":cursor["from_cell"],
                "visible_exits":[{"cell_id":c,"visited":d["cells"][c]["visited"]} for c in cell["links"]],
                "containers":[{k:v for k,v in d["containers"][i].items() if k!="receipt"} |
                    {"opened":d["containers"][i]["receipt"] is not None} for i in cell["container_ids"]],
                "enemy_state":[{"id":a.id,"name":a.name,"hp":a.hp_current,
                                "hp_max":a.hp_max,"ac":a.ac,"level":a.level} for a in actors],
                **self.summary(d),
                "rest_hours":d.get("rest_hours",0)}

    def sheet(self,key):
        d=self._get(key)
        summary=self.summary(d)
        return {**deepcopy(d),"summary":summary,"active_cursor":deepcopy(self.gs.get("active_dungeon")) if
                (self.gs.get("active_dungeon") or {}).get("key")==key else None}

    def context(self):
        d,cur,cell=self._current()
        look=self.look()
        # Fixed prompt block: compact full ground-truth graph (DM-only), plus
        # precise local state; do not narrate unseen cell contents.
        warnings=", ".join(n for n,a in look["approaches"].items() if a and a["warn_before_commitment"])
        graph="; ".join(f"{n}:{'/'.join(c['links'])}({c['kind']},{c['status']}{',seen' if c['visited'] else ''})" for n,c in d["cells"].items())
        enemies=", ".join(f"{a['name']} {a['id']} HP {a['hp']}/{a['hp_max']} AC {a['ac']}" for a in look["enemy_state"]) or "none"
        boxes=", ".join(f"{x['id']} ({x['label']}, {x['rarity']}, {'opened' if x['opened'] else 'unopened'})" for x in look["containers"]) or "none"
        notes=" | ".join(cell["notes"][-3:]) or "none"
        return (f"## Active dungeon: {d['name']} [{d['key']}] (authoritative DM-only map)\n"
                f"Type: {d['type_title']}; {d['setting']}; {d['size']}; fictional. Anchor: {d['anchor']['name'] if d.get('anchor') else d['region_id']}. Current cell {cell['id']} {cell['label']}; "
                f"status {cell['status']}; exits {', '.join(cell['links'])}; retreat to {cur['from_cell']}.\n" +
                (f"Signal danger before advancing toward {warnings}. Offer retreat.\n" if warnings else "") +
                f"Room: {cell.get('description','')}\n"
                f"Enemies: {enemies}. Containers: {boxes}. Notes: {notes}. Rest hours {d.get('rest_hours',0)}.\n"
                f"Ground-truth links (cell:neighbors): {graph}.\n"
                "Do not invent cells, enemies, exits or treasure. Use /dungeonlook, /dungeonmap <key>, "
                "/dungeonmove <move-key> <cell>, /dungeonfight <key> <room>, /dungeonloot <key> <container-id>. "
                "Do not reveal unexplored contents, unopened rarity or future enemies to players. Narration never changes this map.")
