"""Generate the self-contained GM atlas."""

import argparse
from collections import deque
from html import escape
from pathlib import Path
import random
import statistics
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
sys.path.insert(0, str(Path(__file__).resolve().parent))
from stress_procedural_dungeons import sample_campaign
from dm_engine.encounter_director import EncounterDirector
from dm_engine.dungeon import SIZE_BANDS, build_graph, distances

ROOT = Path(__file__).resolve().parents[1]
CASES = [
    ("house", "italia", "Italia", (5, 9, 14)),
    ("mine", "hispania_tarraconensis", "Hispania Tarraconensis", (7, 12, 18)),
    ("temple", "aethiopia_kush", "Kush", (6, 10, 16)),
    ("tower", "armenia_minor", "Armenia Minor", (7, 8, 15)),
    ("tomb", "aegyptus", "Aegyptus", (6, 11, 17)),
]


def edges(g):
    return [(u, v) for u in g for v in g[u] if int(u) < int(v)]


def routes(g):
    paths = {"1": ["1"]}
    todo = deque(["1"])
    while todo:
        u = todo.popleft()
        for v in g[u]:
            if v not in paths:
                paths[v] = paths[u] + [v]
                todo.append(v)
    return paths


def tour(g):
    """Exact minimum moves to see every vertex and return, ignoring combat.

    Edges used an odd number of times form an even-degree subgraph. Enumerate
    the <=4 possibilities via fundamental cycles, then double the minimum
    connectors needed to span the components. Each result has an Euler tour.
    """
    paths = routes(g)
    assert len(paths) == len(g)
    branches = {v: set(zip(path, path[1:])) for v, path in paths.items()}
    choices = [set()]
    for u, v in edges(g):
        if paths[u][-2:] == [v, u] or paths[v][-2:] == [u, v]:
            continue
        cycle = (branches[u] ^ branches[v]) | {(u, v)}
        choices += [s ^ cycle for s in choices]
    best = 2 * (len(g) - 1)
    for subset in choices:
        components = {v: v for v in g}
        for a, b in subset:
            x, y = components[a], components[b]
            components = {
                v: x if group == y else group for v, group in components.items()
            }
        best = min(best, len(subset) + 2 * (len(set(components.values())) - 1))
    return best


def metrics(g):
    return dict(
        rooms=len(g),
        depth=max(distances(g, "1").values()),
        loops=len(edges(g)) - len(g) + 1,
        forks=sum(len(v) == 3 for v in g.values()),
        ends=sum(len(v) == 1 for k, v in g.items() if k != "1"),
        tour=tour(g),
        diameter=max(max(distances(g, v).values()) for v in g),
    )


def survey():
    result = {}
    for size, (lo, hi) in SIZE_BANDS.items():
        samples = []
        for layout in ("axis", "gallery", "stairs", "court"):
            rng = random.Random(79)
            for _ in range(1000):
                g, _ = build_graph(rng.randint(lo, hi), size, rng, layout)
                m = metrics(g)
                assert max(map(len, g.values())) <= 3 and m["depth"] <= 7
                assert m["loops"] in (0, 1) and 1 <= m["ends"] <= 3
                assert m["forks"] >= 1 and m["tour"] <= 2 * (len(g) - 1)
                samples.append(m)
        result[size] = {
            key: [min(vals), statistics.median(vals), max(vals)]
            for key in samples[0]
            if (vals := [m[key] for m in samples])
        }
    return result


def examples():
    records = []
    for place, region, area, counts in CASES:
        for size, count in zip(SIZE_BANDS, counts):
            # Select contrasting examples, without editing a single generated cell.
            for seed in range(79, 4079):
                c, ids = sample_campaign(region, 10, seed)
                svc = EncounterDirector(c, ROOT / "data").dungeon()
                shape = svc.rng("atlas", "shape")
                shape.randint(1, 20)
                if shape.randint(*SIZE_BANDS[size]) != count:
                    continue
                site = svc.generate(
                    "atlas", place_type=place, size=size, player_ids=ids
                )
                cells = site["cells"]
                g = {k: v["links"] for k, v in cells.items()}
                m = metrics(g)
                if (place, size) in {
                    ("tower", "large"),
                    ("house", "medium"),
                    ("tomb", "small"),
                }:
                    if m["loops"]:
                        continue
                elif not m["loops"]:
                    continue
                if size == "small" and bool(site["boss_cell"]) != (
                    place in {"house", "mine", "tower"}
                ):
                    continue
                if size == "medium" and bool(site["boss_cell"]) != (place != "mine"):
                    continue
                if place == "mine" and size == "large" and m["depth"] < 7:
                    continue
                if (
                    place == "temple"
                    and size == "large"
                    and not any(v["room_rarity"] == "legendary" for v in cells.values())
                ):
                    continue
                if place == "tower" and size == "large" and m["depth"] < 6:
                    continue
                if place == "mine" and size != "large" and "Bent Pick" in site["name"]:
                    continue
                if any(r["site"]["name"] == site["name"] for r in records):
                    continue
                coords = position(g)
                if clearance(coords, g) <= 60:
                    continue
                if site["boss_cell"]:
                    assert len(routes(g)[site["boss_cell"]]) - 1 == m["depth"]
                xy = {
                    k: [round(v.real, 2), round(v.imag, 2)] for k, v in coords.items()
                }
                records.append(
                    dict(site=site, seed=seed, area=area, g=g, m=m, coords=xy)
                )
                break
            else:
                raise RuntimeError((size, place))
    return records


def clearance(pos, g):
    """Reject crossings and measure minimum center or nonincident edge distance."""

    def dot(a, b):
        return (a.conjugate() * b).real

    def side(a, b, c):
        return ((b - a).conjugate() * (c - a)).imag

    lines = edges(g)
    gap = min(abs(pos[a] - pos[b]) for a in g for b in g if a != b)
    for i, (u, v) in enumerate(lines):
        a, b = pos[u], pos[v]
        for x, y in lines[:i]:
            if {x, y} & {u, v}:
                continue
            c, d = pos[x], pos[y]
            if side(a, b, c) * side(a, b, d) < 0 and side(c, d, a) * side(c, d, b) < 0:
                return 0
        for w, p in pos.items():
            if w in (u, v):
                continue
            t = max(0, min(1, dot(p - a, b - a) / abs(b - a) ** 2))
            gap = min(gap, 1.45 * abs(p - a - t * (b - a)))
    return gap


def position(g):
    """Use the shortest-path tree for placement, drawing all saved links."""
    paths = routes(g)
    children = {v: [] for v in g}
    for v, path in paths.items():
        if len(path) > 1:
            children[path[-2]].append(v)
    leaves = sum(not links for links in children.values())
    width = 636 / (max(map(len, paths.values())) - 1)
    coords = {}
    spacing = min(248, 380 / max(1, leaves - 1))
    lanes = iter(250 + spacing * (i - (leaves - 1) / 2) for i in range(leaves))

    def visit(v):
        ys = [visit(u) for u in children[v]]
        y = sum(ys) / len(ys) if ys else next(lanes)
        coords[v] = complex(42 + width * (len(paths[v]) - 1), y)
        return y

    visit("1")
    return coords


def diagram(r, mini=False):
    pos = r["coords"]
    paths = routes(r["g"])
    drawing = [
        '<svg viewBox="0 0 720 500" aria-label="Room plan" xmlns="http://www.w3.org/2000/svg">'
    ]
    for a, b in edges(r["g"]):
        x, y = pos[a]
        u, v = pos[b]
        drawing.append(
            f'<line data-edge="{a}-{b}" x1="{x}" y1="{y}" x2="{u}" y2="{v}"/>'
        )
    for k, (x, y) in pos.items():
        cell = r["site"]["cells"][k]
        tier = cell["room_rarity"]
        kind = cell["kind"]
        color = dict(
            entry="#196761", guard="#b34e33", boss="#512837", cache="#ffe9b5"
        ).get(kind, "#fffaf0")
        ink = "white" if kind in ("guard", "entry", "boss") else "#2f3332"
        title = escape(f"{k} · {cell['label']} · {tier} · {kind}")
        tag = "" if mini else f' tabindex="0" role="button" aria-label="{title}"'
        drawing.append(
            f'<g data-route="{" ".join(paths[k])}" transform="translate({x},{y})"{tag}><title>{title}</title>'
        )
        if tier != "common":
            rim = dict(legendary="#b67704", rare="#83558b", uncommon="#497494")[tier]
            drawing.append(
                f'<circle r="27" stroke="{rim}" stroke-width="4" fill="#fffaf0"/>'
            )
        drawing.append(
            f'<rect x="-21" y="-21" width="42" height="42" rx="{21 if kind != "boss" else 6}" fill="{color}" stroke="#473e32" stroke-width="1.8"/>'
        )
        drawing.append(
            f'<text y="7" fill="{ink}" text-anchor="middle">{int(k):02d}</text>'
        )
        if cell["container_ids"]:
            drawing.append(
                '<path d="M15 6l10 10-10 10-10-10Z" stroke="#604616" stroke-width="1.7" fill="#ffc653"/>'
            )
        drawing.append("</g>")
    return "".join(drawing) + "</svg>"


def legend():
    return """<div class="legend"><span><i style="background:#196761"></i>Entrance</span>
    <span><i style="background:#fffaf0"></i>Quiet</span><span><i style="background:#b34e33"></i>Guard</span>
    <span><i style="background:#512837;border-radius:2px"></i>Boss</span>
    <span><i class="cache"></i>Cache</span><span class="rims">RINGS</span>
    <span class="uncommon">Uncommon</span><span class="rare">Rare</span><span class="legendary">Legendary</span></div>"""


def plate(i, r):
    site, m = r["site"], r["m"]
    number = f"{i + 1:02d}"
    stats = "".join(
        f"<div><b>{m[k]}</b>{label}</div>"
        for k, label in [
            ("rooms", "Rooms"),
            ("depth", "Entry depth"),
            ("diameter", "Diameter"),
            ("forks", "Junctions"),
            ("ends", "Dead ends"),
            ("tour", "Full circuit"),
        ]
    )
    rows = ""
    for k, c in site["cells"].items():
        tier = c["room_rarity"]
        label = escape(c["variant"] or c["label"])
        role = (
            "boss"
            if c["kind"] == "boss"
            else "guard"
            if c["enemy_ids"]
            else "entry"
            if k == "1"
            else "quiet"
        )
        rows += f'<button data-room="{k}" class="{tier}"><strong>{int(k):02d}</strong> {label}<small>{role}{" ◆" if c["container_ids"] else ""}</small></button>'
    prev = f"#p{i - 1}" if i else "#index"
    nxt = f"#p{i + 1}" if i < 14 else "#index"
    return f"""<article id="p{i}"><header><a href="#index">←   ATLAS</a> <span>PLINY    /    {r["area"].upper()}    ·    {site["size"].upper()}    ·    {site["layout"].upper()}</span>
    <span><a href="{prev}">‹</a> &nbsp; {number} / 15 &nbsp; <a href="{nxt}">›</a></span></header>
    <h2>{escape(site["name"])}</h2>
    <div class="body"><div><div class="diagram">{diagram(r)}</div>
    <div class="route">Select a room to trace the shortest path from the entrance.</div></div>
    <aside><h4>ROOM REGISTER</h4>{rows}</aside></div>
    <div class="stats">{stats}</div>{legend()}<footer>GM ONLY    /    SITE {number}   ·   SEED {r["seed"]}   ·   PARTY OF THREE, LEVEL 10 <a href="#index">BACK TO INDEX ↑</a></footer></article>"""


def render(records, stats):
    tiles = []
    for i, r in enumerate(records):
        if i % 3 == 0:
            tiles.append(
                f'<div class="row"><b>{r["site"]["place_type"].title()}</b> <span>{r["area"]}</span></div>'
            )
        m = r["m"]
        tiles.append(f"""<a class="tile" href="#p{i}"><em>{i + 1:02d}</em>{diagram(r, True)}
        <div>{m["rooms"]} rooms  ·  {m["depth"]} deep  ·  {"1 loop" if m["loops"] else "no loop"}  ·  {m["tour"]} moves</div></a>""")
    surveyrows = ""
    for size, vals in stats.items():
        surveyrows += (
            f"<tr><th>{size.title()}</th>"
            + "".join(
                f"<td>{vals[k][1]:g} <span>({vals[k][0]}–{vals[k][2]})</span></td>"
                for k in [
                    "rooms",
                    "depth",
                    "diameter",
                    "forks",
                    "ends",
                    "loops",
                    "tour",
                ]
            )
            + "</tr>"
        )
    return f"""<!doctype html><html lang="en"><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
    <title>Pliny · Atlas of the Underways</title><style>{STYLE}</style>
    <main id="index"><header>PLINY   /   FIELD ATLAS     <span>79 CE   ·   GM EDITION</span></header>
    <h1>Atlas of the Underways</h1>
    <p>Read from left to right. Each column is one step deeper. Choose a plan to trace the shortest route to any room.</p>
    {legend()}
    <div class="grid"><h3>Small <span>5–7 rooms</span></h3><h3>Medium <span>8–12 rooms</span></h3><h3>Large <span>13–18 rooms</span></h3>{"".join(tiles)}</div>
    <footer>LINES ARE PASSAGES   ·   DISTANCE IS MEASURED IN ROOM TRANSITIONS <a href="#survey">SEE THE 12,000-MAP SURVEY ↓</a></footer>
    </main>{"".join(plate(i, r) for i, r in enumerate(records))}
    <article id="survey"><header><a href="#index">← ATLAS</a> <span>FIELD NOTES   /   12,000 GENERATED GRAPHS</span></header>
    <h2>How far is the way back?</h2>
    <p>Median with observed range in parentheses. Each size includes 1,000 samples per layout profile.</p>
    <table><tr><th>Size</th><th>Rooms</th><th>Depth</th><th>Diameter</th><th>Junctions</th><th>Dead ends</th><th>Loops</th><th>Circuit</th></tr>{surveyrows}</table>
    <section><div><h3>Reading the plans</h3><p>One line means one bidirectional passage. Distances count moves, regardless of line length. Each graph is a schematic. Rooms have no encoded dimensions.</p>
    <p>Depth measures the farthest room from the entrance by the shortest route. Diameter measures the longest such distance between any pair. A junction has three exits. Dead ends exclude the entrance. Loops count independent cycles.</p></div>
    <div><h3>Counting the retracing</h3><p>The full circuit is the shortest walk that visits every room and returns to the entrance in room 01, ignoring combat and rests. A tree requires two trips along each passage. A single loop can save a return trip. When a boss appears, it occupies a deepest terminal room.</p>
    <p>Compare the <a href="#p5">18-room mine</a> with the <a href="#p11">15-room tower</a>. A junction gives at most two onward choices when you arrive. The mine has a loop. The tower has a fork and no loop. Boss odds are 50% for small, 80% for medium and 100% for large sites.</p></div></section>
    <footer>EXAMPLES SELECTED FOR VARIETY   ·   EQUAL PROFILE WEIGHTS IN SURVEY   ·   FICTIONAL SITES <a href="#index">INDEX ↑</a></footer></article>
    <script>{JS}</script></html>"""


STYLE = """
*{box-sizing:border-box}html{background:#d5cdbb;color:#282d2d;font-family:Georgia,serif}
body{margin:0}main,article{width:1200px;margin:20px auto;background:#fbf7eb;padding:32px 50px;position:relative}
main{height:1640px}article{height:850px}
a{color:#984328;text-decoration:none}a:hover{text-decoration:underline}
header,footer,.rims,h4,em{font:700 13px Arial;letter-spacing:2px;color:#78563b}
header,footer{display:flex;justify-content:space-between;align-items:center;white-space:pre;border-bottom:2px solid #38372f;padding-bottom:12px}
footer{position:absolute;bottom:26px;left:50px;right:50px;padding:13px 0 0;border:0;border-top:1px solid #877961;font-size:11px}
h1,h2,h3,p,h4{margin:0}h1{font-size:66px;letter-spacing:-2px;margin-top:16px;font-weight:400}
p{font:18px/1.5 Georgia;color:#545141}h2{font-weight:400;font-size:45px;padding:14px 0 17px}
.legend{display:flex;gap:26px;align-items:center;font:15px Arial;margin:18px 0 10px}
.legend i{display:inline-block;margin-right:7px;vertical-align:-2px;width:15px;height:15px;border-radius:50%;border:1px solid #473e32}
.legend .cache{transform:rotate(45deg);background:#ffc653;border-radius:0;width:12px;height:12px}
.rims{margin-left:auto;font-size:11px}.uncommon{color:#356587}.rare{color:#784479}.legendary{color:#926004}
.grid{display:grid;grid-template-columns:repeat(3,1fr);column-gap:16px;margin-top:22px}
h3{font-size:25px;font-weight:normal;color:#974225}
h3 span,.row span{font:15px Arial;color:#69634f;padding-left:8px}
.row{grid-column:1/-1;border-top:1px solid #b9b199;padding:9px 0 5px;margin-top:12px;font-size:19px}
.tile{position:relative;background:#f5eedc;color:#242923;border-radius:4px;display:block;text-align:center;height:210px}
.tile:hover{outline:2px solid #b34e33;text-decoration:none}
.tile div{font:14px Arial;word-spacing:2px}.tile svg{height:181px;width:100%}
em{position:absolute;left:8px;top:9px;color:#a8987e;font-size:11px}
svg{display:block}line{stroke:#766e59;stroke-width:6}text{font:bold 19px Arial}
.body{display:grid;grid-template-columns:720px 1fr;gap:25px}
.diagram{background:radial-gradient(#dcd3bb .9px,transparent .9px) 0 0/20px 20px,#f5eedc;border:1px solid #d7ccb5}
.diagram svg{width:100%}g[role]{cursor:pointer}.route{font:15px Arial;color:#47564f;margin:10px 0}
h4{padding:4px 0 10px}button{font:15px Arial;text-align:left;width:100%;height:28px;border:0;border-top:1px solid #e1d8c6;color:inherit;background:transparent;cursor:pointer}
button strong{font-size:13px;margin-right:9px}small{float:right;font-size:12px;color:#635a45}
button:hover,button.on{background:#e8ddc2}line.on{stroke:#078470;stroke-width:10}g.on rect,g:focus rect{stroke:#078470;stroke-width:5}
.stats{display:flex;justify-content:space-between;padding:13px 0;border-block:1px solid #c3bba5;font:15px Arial;margin-top:9px}
.stats b{font:26px Georgia;color:#984328;margin-right:8px;vertical-align:-2px}
table{width:100%;text-align:left;border-collapse:collapse;font:17px Arial;margin:30px 0}
td,th{border-bottom:1px solid #cfc4ab;padding:15px 8px}td span{color:#79684f;font-size:14px}
section{display:grid;grid-template-columns:1fr 1fr;gap:55px}section p{margin-top:12px}
@page{size:1200px 850px;margin:0}@page cover{size:1200px 1640px;margin:0}
@media print{main,article{margin:0;break-after:page}main{page:cover}article:last-of-type{break-after:auto}.route{visibility:hidden}*{print-color-adjust:exact}}
"""
JS = """
for(const page of document.querySelectorAll('article')){
  const nodes=[...page.querySelectorAll('g[data-route]')];
  for(const node of nodes){
    const path=node.dataset.route.split(' '), room=path.at(-1);
    const button=page.querySelector('button[data-room="'+room+'"]');
    function show(){
      const links=path.slice(1).map((b,i)=>[path[i],b].sort((x,y)=>x-y).join('-'));
      for(const line of page.querySelectorAll('line')) line.classList.toggle('on',links.includes(line.dataset.edge));
      for(const other of nodes) other.classList.toggle('on',path.includes(other.dataset.route.split(' ').at(-1)));
      for(const b of page.querySelectorAll('button')) b.classList.toggle('on',b===button);
      page.querySelector('.route').textContent=node.querySelector('title').textContent+'   /   '+links.length+' moves   /   '+path.join(' → ');
    }
    node.onclick=button.onclick=show;
    node.onkeydown=e=>{if(e.key==='Enter'||e.key===' '){e.preventDefault();show()}};
  }
}
"""

if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("output", type=Path)
    args = parser.parse_args()
    args.output.write_text(render(examples(), survey()), encoding="utf8")
