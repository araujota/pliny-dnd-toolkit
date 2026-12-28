"""Export fictional GM examples; never mutates or creates a saved campaign."""
from __future__ import annotations
import argparse
import json
from pathlib import Path
import sys
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/"src"))
sys.path.insert(0,str(ROOT/"scripts"))
from dm_engine.encounter_director import EncounterDirector
from stress_procedural_dungeons import sample_campaign, FACTORY

def render(output: Path,json_output: Path):
    lines=["# 32 procedural dungeon examples from the Pliny world",
           "", "Generated directly by the engine, not pre-authored campaign instances. All are **fictional** sites inspired by regional places, material culture and mythology circa 79 CE.",
           "Sample setup: three level-6 characters, seed 79, region-specific template forced for illustration; size is rolled and any boss occupies a deepest terminal room. During play choose place_type for a known site. GM-only: never reveal unvisited rooms or unopened treasure rarity to the player.",
           "Each row is one cell; links are actual bidirectional passage IDs, HP/AC are frozen at generation; the listed rarity is a promised grade, not a pre-rolled item.",
           "", "## Regional overview", "", "| Region | Dungeon name | Size / cells | Encounters | Boss | Containers |", "|---|---|---|---:|---|---:|"]
    examples={}
    for region in FACTORY.world.ids("region"):
        campaign,party=sample_campaign(region,6,79)
        director=EncounterDirector(campaign,ROOT/"data")
        # A concrete nearby site is a narrative anchor, never the actual
        # historic site itself (e.g., do not turn the Meroe temple into loot).
        anchor=director.world.region_bible(region)["location_ids"][0]
        row=director.dungeon().generate("example",type_id=region+"_dungeon",player_ids=party,location_id=anchor)
        examples[region]=row
        display=director.world.region_bible(region)["name"]
        boss=row["cells"][row["boss_cell"]]["planned_enemies"][0]["name"] if row["boss_cell"] else "None"
        lines.append(f"| {display} | {row['name']} | {row['size']} / {row['cell_count']} | {sum(bool(c['enemy_ids']) for c in row['cells'].values())} | {boss} | {len(row['containers'])} |")
    for index,(region,row) in enumerate(examples.items(),1):
        title=FACTORY.world.region_bible(region)["name"]
        lines += ["",f"## {index}. {title}: {row['name']}","",
                  f"**{row['size'].title()}, {row['cell_count']} cells.** Nearby anchor: {row['anchor']['name']} (fictional dungeon, not the real site). Setting: {row['setting']}.",
                  f"Party at creation: 3 × level 6. Entry: cell 1. Boss: "+(f"cell {row['boss_cell']}." if row["boss_cell"] else "none."),
                  "", "| Cell / type | Links | Fixed occupants (level, HP/AC) | Planned loot grade |", "|---|---|---|---|"]
        for id,c in row["cells"].items():
            enemy=[]
            for a in c["planned_enemies"]:
                tag="**Boss** " if a["boss"] else ""
                kind=a["rank"] if a["kind"]=="creature" else a["class_id"]
                enemy.append(f"{tag}{a['name']} ({kind}, L{a['level']}, {a['hp']}/{a['ac']})")
            loot=[f"{row['containers'][b]['label']}: {row['containers'][b]['rarity'].replace('_',' ')}" for b in c["container_ids"]]
            lines.append(f"| {id}: {c['label']} | {', '.join(c['links'])} | {'; '.join(enemy) or 'None'} | {'; '.join(loot) or 'None'} |")
        if any(c["budget_warning"] for c in row["cells"].values()):
            lines.append("\nSome cells have a budget warning: locally appropriate creatures/characters did not fully meet the heuristic target. The engine does not inflate creature stats to compensate.")
    output.write_text("\n".join(lines)+"\n",encoding="utf8")
    json_output.write_text(json.dumps(examples,indent=2,ensure_ascii=False)+"\n",encoding="utf8")
    print(f"Exported {len(examples)} examples with {sum(d['cell_count'] for d in examples.values())} total cells to {output} and {json_output}")

if __name__=="__main__":
    parser=argparse.ArgumentParser()
    parser.add_argument("--markdown",type=Path,required=True)
    parser.add_argument("--json",type=Path,required=True)
    args=parser.parse_args();render(args.markdown,args.json)
