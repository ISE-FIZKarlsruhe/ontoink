"""Showing inferences keeps the drawing as it is.

Issue #8: "When I enable Show inferences on graph in the Reasoning panel, the diagram is rearranged,
and manually repositioned nodes return to a default layout." `setInferredOverlay` added the
inferred edges and nodes and then ran Dagre over the whole graph.

It now runs no layout. A node that only an inference brings is placed beside the drawn node it is
joined to, or, joined to none, beside the drawing's centre; nodes that share an anchor fan out
around it, clear of each other and of what is drawn. `_placeInferredNodes` does the placing: ids
and positions in, positions of the new nodes out, so it runs here under Node.
"""
from __future__ import annotations

import json
import math
import shutil

import pytest

from .js_engine import ONTOINK_JS, extract_function, run_node

pytestmark = pytest.mark.skipif(shutil.which("node") is None, reason="Node.js is not installed")


@pytest.fixture(scope="module")
def source() -> str:
    return ONTOINK_JS.read_text(encoding="utf-8")


def place(source: str, new_ids, links, positions) -> dict:
    script = (extract_function(source, "_placeInferredNodes")
              + "\nconsole.log(JSON.stringify(_placeInferredNodes("
              + json.dumps(new_ids) + ", " + json.dumps(links) + ", " + json.dumps(positions) + ")));")
    proc = run_node(script)
    assert proc.returncode == 0, proc.stderr
    return json.loads(proc.stdout)


def dist(a, b) -> float:
    return math.hypot(a["x"] - b["x"], a["y"] - b["y"])


def test_showing_inferences_runs_no_layout(source):
    body = extract_function(source, "setInferredOverlay")

    assert ".layout(" not in body
    assert "_placeInferredNodes(" in body


def test_only_the_new_nodes_get_places(source):
    placed = place(source, ["n"], [{"s": "a", "o": "n"}], {"a": {"x": 0, "y": 0}, "b": {"x": 300, "y": 0}})

    assert sorted(placed) == ["n"]


def test_a_new_node_goes_beside_the_drawn_node_it_is_joined_to(source):
    positions = {"a": {"x": 0, "y": 0}, "b": {"x": 2000, "y": 0}}
    placed = place(source, ["n"], [{"s": "b", "o": "n"}], positions)

    assert dist(placed["n"], positions["b"]) <= 250
    assert dist(placed["n"], positions["a"]) > 1500


def test_new_nodes_around_one_anchor_keep_clear_of_each_other_and_it(source):
    ids = ["n%d" % i for i in range(20)]
    placed = place(source, ids, [{"s": "a", "o": i} for i in ids], {"a": {"x": 0, "y": 0}})
    points = list(placed.values()) + [{"x": 0, "y": 0}]

    nearest = min(dist(p, q) for i, p in enumerate(points) for q in points[i + 1:])
    assert nearest >= 60


def test_a_new_node_keeps_clear_of_drawn_nodes_near_its_anchor(source):
    positions = {"a": {"x": 0.0, "y": 0.0}}
    for k in range(16):  # a ring of drawn nodes where the first places would be
        angle = 2 * math.pi * k / 16
        positions["d%d" % k] = {"x": 110 * math.cos(angle), "y": 110 * math.sin(angle)}
    placed = place(source, ["n"], [{"s": "a", "o": "n"}], positions)

    assert min(dist(placed["n"], p) for p in positions.values()) >= 60


def test_a_node_joined_only_to_a_new_node_goes_beside_that_one(source):
    positions = {"a": {"x": 0, "y": 0}, "far": {"x": 3000, "y": 3000}}
    placed = place(source, ["n1", "n2"], [{"s": "a", "o": "n1"}, {"s": "n1", "o": "n2"}], positions)

    assert dist(placed["n2"], placed["n1"]) <= 250


def test_a_node_joined_to_nothing_drawn_goes_beside_the_centre(source):
    positions = {"a": {"x": 0, "y": 0}, "b": {"x": 600, "y": 0}, "c": {"x": 300, "y": 600}}
    placed = place(source, ["x", "y"], [{"s": "x", "o": "y"}], positions)

    assert dist(placed["x"], {"x": 300, "y": 200}) <= 250


def test_the_same_graph_is_placed_the_same_way(source):
    args = (["n1", "n2", "n3"], [{"s": "a", "o": "n1"}, {"s": "a", "o": "n2"}, {"s": "n3", "o": "b"}],
            {"a": {"x": 0, "y": 0}, "b": {"x": 500, "y": 100}})

    assert place(source, *args) == place(source, *args)
