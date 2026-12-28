"""Independent checks of the GM diagram and full circuit calculation."""

from collections import deque
import random
import re

from scripts.dungeon_atlas import diagram, metrics, routes, tour
from dm_engine.dungeon import build_graph


def brute_force_circuit(graph):
    # Search vertex + visited-set states independently of the cycle algorithm.
    queue = deque([("1", 1, 0)])
    reached = set()
    while queue:
        node, mask, moves = queue.popleft()
        if node == "1" and mask.bit_count() == len(graph):
            return moves
        if (node, mask) in reached:
            continue
        reached.add((node, mask))
        for v in graph[node]:
            queue.append((v, mask | 1 << (int(v) - 1), moves + 1))
    raise AssertionError("disconnected graph")


def test_minimum_circuit_against_exhaustive_search():
    for count, size in ((7, "small"), (10, "medium"), (13, "large")):
        for profile in ("axis", "stairs", "court", "gallery"):
            for seed in range(4):
                graph, _ = build_graph(count, size, random.Random(seed), profile)
                assert tour(graph) == brute_force_circuit(graph)


def test_svg_matches_actual_passages_and_routes():
    graph, _ = build_graph(18, "large", random.Random(7), "court")
    cells = {
        v: dict(room_rarity="common", kind="guard", label="A & B", container_ids=[])
        for v in graph
    }
    svg = diagram(
        dict(coords={v: [int(v), 0] for v in graph}, site=dict(cells=cells), g=graph)
    )
    links = re.findall(r'data-edge="(\d+)-(\d+)"', svg)
    assert len(links) == len(graph) - 1 + metrics(graph)["loops"]
    assert {frozenset(edge) for edge in links} == {
        frozenset((u, v)) for u in graph for v in graph[u]
    }
    paths = re.findall(r'data-route="([0-9 ]+)"', svg)
    assert [p.split() for p in paths] == [routes(graph)[v] for v in graph]
    assert "A &amp; B" in svg


def test_every_feasible_tree_fits_atlas():
    from dm_engine.dungeon import SIZE_BANDS, _tree_plans
    from scripts.dungeon_atlas import clearance, position

    class SelectPlan:
        def __init__(self, index):
            self.index = index

        def randint(self, low, high):
            return 100

        def choice(self, plans):
            return plans[self.index]

    for size, (lo, hi) in SIZE_BANDS.items():
        for count in range(lo, hi + 1):
            plans = _tree_plans(count)
            assert plans
            for i in range(len(plans)):
                graph, far = build_graph(count, size, SelectPlan(i))
                stats = metrics(graph)
                assert stats["loops"] == 0 and stats["tour"] == 2 * (count - 1)
                assert stats["ends"] == 2 + (count > 14)
                assert len(routes(graph)[far]) - 1 == stats["depth"] <= 7
                assert clearance(position(graph), graph) > 60
