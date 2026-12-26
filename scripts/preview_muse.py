"""Render a self-contained example using an invented PC and no campaign storage."""

from pathlib import Path
from dm_engine.encounter_director import EncounterDirector
from dm_engine.muse import sections, render


def preview():
    row = dict(
        character_id="demo",
        character_name="Meryt",
        character_class="augeo",
        character_level=5,
        character_subclass="circle_of_the_moon",
        character_race="aegyptii",
        ability_scores=dict(
            strength=10,
            dexterity=14,
            constitution=14,
            intelligence=12,
            wisdom=16,
            charisma=10,
        ),
        hp_current=21,
        hp_max=38,
        spells=["cura_iumenti", "signum_aquae"],
        spell_slots={"1": [2, 4]},
        equipment=["pugio"],
        inventory=[dict(item_id="rations", quantity=3)],
        wealth=dict(coins=dict(denarius=8)),
    )
    d = EncounterDirector(
        dict(
            campaign_id="demo",
            settings=dict(starting_region="aegyptus"),
            game_state=dict(current_region="aegyptus", master_seed=79),
            characters=dict(roster=[row]),
        ),
        Path(__file__).resolve().parents[1] / "data",
    )
    a = d.actor("demo")
    card = render(a, *sections(d, a, row), "html")
    return (
        """<!doctype html><html lang="en"><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>Pliny · Muse campaign examples</title>
<style>
*{box-sizing:border-box} body{background:#efeee8;color:#222f2e;font:16px/1.55 system-ui;margin:0}main{max-width:680px;margin:auto;padding:22px 14px}
h1,h2{font:normal 28px/1.15 Georgia,serif;margin:10px 0}h1{font-size:35px} article{background:white;border:1px solid #deddd3;border-radius:14px;padding:clamp(12px,4vw,26px);margin:20px 0}
small{color:#87522e;text-transform:uppercase;letter-spacing:.13em;font-weight:bold;font-size:11px}label{display:block;padding:11px;border:1px solid #ccdad6;border-radius:9px;margin:8px 0;cursor:pointer}
label:has(:checked){border-color:#246653;background:#edf8f1}input{accent-color:#246653;margin-right:9px}aside{background:#fff9e9;padding:12px;border-left:4px solid #99602f;border-radius:8px}p{margin:12px 0}span{display:block;padding-left:29px;font-size:14px;color:#475752}
</style><main><small>Pliny · Aegyptus · 79 CE</small><h1>Along the Canopic Way</h1>
Synthetic examples · selections stay on this page.
<article><small>01 / Character creation</small><h2>Choose a calling</h2>
<label><input type="radio" name="build"><b>A · Augeo</b><span>Read the riverbanks for signs of life. Learn local beast forms at level two.</span></label>
<label><input type="radio" name="build"><b>B · Miles</b><span>Hold the quay with shield and blade. Choose a fighting style at level one.</span></label>
<p>Reply with your choice, or ask to see the other callings.</p><aside><b>Character Status · Draft</b><br>Meryt · Aegyptus · Calling undecided</aside></article>
<article><small>02 / Private combat post</small><h2>Ambush at the granary</h2><p>Two raiders crowd you against the painted door. The first raises a spear. The second reaches for the bolt.</p>
<label><input type="radio" name="target"><b>A · Spearman</b><span>5 ft · Beside the grain sacks</span></label>
<label><input type="radio" name="target"><b>B · Raider at the door</b><span>5 ft · Reaching for the bolt</span></label>
<p>Who do you strike with your pugio? Reply with the target or describe another move.</p>"""
        + card
        + """</article><article><small>03 / Party post · shared with permission</small><p>The river gate is open. Who goes first?</p>"""
        + render(a, [], [], [], "html")
        + "</article></main></html>"
    )


if __name__ == "__main__":
    print(preview())
