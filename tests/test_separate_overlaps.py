"""After every layout, nodes that overlap are moved apart (0.8.2).

Cytoscape's own layouts - Tree, Grid, Circle, Concentric - size a node by its shape and ignore its
label, so long labels overlapped; and any layout overlapped once a size it was given was wrong.
A last pass takes every node's box with its label, as drawn, and moves overlapping ones apart:
Dwyer, Marriott and Stuckey's node overlap removal ("Fast Node Overlap Removal", Graph Drawing
2005). Boxes in a row, or for which sideways is the shorter way, are kept apart along x; then every
pair still overlapping is kept apart along y, which leaves none. Each pass solves its separation
constraints by moving the boxes as little as it can (`_solveSeparation`, the paper's
satisfy_VPSC). A pinned node is fixed; a cluster moves as one box with all it holds.

`_separateBoxes` and `_solveSeparation` run here under Node; `_removeOverlaps` runs on a real,
headless Cytoscape graph.
"""
from __future__ import annotations

import json
import random
import shutil

import pytest

from .js_engine import ONTOINK_JS, extract_function, run_node

pytestmark = pytest.mark.skipif(shutil.which("node") is None, reason="Node.js is not installed")

GAP = 8
CYTOSCAPE_JS = ONTOINK_JS.parent / "vendor" / "cytoscape.min.js"


@pytest.fixture(scope="module")
def source() -> str:
    return ONTOINK_JS.read_text(encoding="utf-8")


def node_json(script: str):
    proc = run_node(script)
    assert proc.returncode == 0, proc.stderr
    return json.loads(proc.stdout)


def separation(source: str) -> str:
    return extract_function(source, "_solveSeparation") + "\n" + extract_function(source, "_separateBoxes") + "\n"


def separate(source: str, boxes: list, gap: int = GAP) -> dict:
    return node_json(separation(source)
                     + "console.log(JSON.stringify(_separateBoxes(" + json.dumps(boxes) + ", " + str(gap) + ")));")


def solve(source: str, desired: list, weights: list, cons: list) -> list:
    return node_json(extract_function(source, "_solveSeparation") + "\nconsole.log(JSON.stringify(_solveSeparation("
                     + json.dumps(desired) + ", " + json.dumps(weights) + ", " + json.dumps(cons) + ")));")


def placed(boxes: list, positions: dict) -> list:
    out = []
    for b in boxes:
        p = positions.get(b["id"], {"x": b["x"], "y": b["y"]})
        out.append(dict(b, x=p["x"], y=p["y"]))
    return out


def overlapping(boxes: list, gap: float = GAP - 0.01) -> list:
    found = []
    for i in range(len(boxes)):
        for j in range(i + 1, len(boxes)):
            a, b = boxes[i], boxes[j]
            if (abs(a["x"] - b["x"]) < (a["w"] + b["w"]) / 2 + gap
                    and abs(a["y"] - b["y"]) < (a["h"] + b["h"]) / 2 + gap):
                found.append((a["id"], b["id"]))
    return found


# ── The solver ───────────────────────────────────────────────────────────


def test_a_broken_constraint_is_mended_half_each_way(source):
    assert solve(source, [0, 10], [1, 1], [[0, 1, 100]]) == pytest.approx([-45, 55])


def test_a_chain_is_placed_by_least_squares(source):
    # B must be 100 right of A and C 100 right of B: all three end in one block, as near their
    # wishes as least squares puts them.
    assert solve(source, [0, 10, 150], [1, 1, 1], [[0, 1, 100], [1, 2, 100]]) == pytest.approx(
        [-140 / 3, -140 / 3 + 100, -140 / 3 + 200])


def test_a_heavy_variable_stays_where_it_is(source):
    x = solve(source, [0, 10], [1e9, 1], [[0, 1, 100]])

    assert x[0] == pytest.approx(0, abs=1e-3)
    assert x[1] == pytest.approx(100, abs=1e-3)


def test_every_constraint_holds_whatever_the_graph(source):
    rnd, trials = random.Random(5), []
    for _ in range(40):
        n = rnd.randint(2, 40)
        cons = []
        for _ in range(rnd.randint(1, 3 * n)):
            a, b = sorted(rnd.sample(range(n), 2))
            cons.append([a, b, rnd.uniform(0, 80)])
        trials.append({"desired": [rnd.uniform(-200, 200) for _ in range(n)], "cons": cons})
    # One Node run for all forty graphs.
    solved = node_json(extract_function(source, "_solveSeparation") + "\nconsole.log(JSON.stringify("
                       + json.dumps(trials) + ".map(function (t) { return _solveSeparation(t.desired, "
                       "t.desired.map(function () { return 1; }), t.cons); })));")

    for trial, (t, x) in enumerate(zip(trials, solved)):
        broken = [c for c in t["cons"] if x[c[1]] - x[c[0]] < c[2] - 1e-6]
        assert broken == [], "trial %d: %s" % (trial, broken[:3])


# ── Boxes ────────────────────────────────────────────────────────────────


def test_two_boxes_side_by_side_move_apart_along_the_row(source):
    boxes = [{"id": "a", "x": 0, "y": 0, "w": 100, "h": 40},
             {"id": "b", "x": 60, "y": 4, "w": 100, "h": 40}]
    after = placed(boxes, separate(source, boxes))

    assert overlapping(after) == []
    assert after[0]["y"] == 0 and after[1]["y"] == 4, "pushed along the row, not across it"
    assert after[1]["x"] - after[0]["x"] == pytest.approx(100 + GAP)
    assert after[0]["x"] + after[1]["x"] == pytest.approx(60), "each half way"


def test_boxes_that_do_not_overlap_stay_where_they_are(source):
    boxes = [{"id": "a", "x": 0, "y": 0, "w": 100, "h": 40},
             {"id": "b", "x": 200, "y": 0, "w": 100, "h": 40},
             {"id": "c", "x": 0, "y": 100, "w": 100, "h": 40}]

    assert separate(source, boxes) == {}


def test_a_pinned_node_does_not_move(source):
    boxes = [{"id": "pinned", "x": 0, "y": 0, "w": 100, "h": 40, "fixed": True},
             {"id": "b", "x": 10, "y": 30, "w": 100, "h": 40}]
    assert overlapping(boxes), "they start overlapping"
    moved = separate(source, boxes)

    assert "pinned" not in moved
    assert "b" in moved
    assert overlapping(placed(boxes, moved)) == []


def test_a_crowd_ends_with_no_overlap(source):
    rnd = random.Random(7)
    boxes = [{"id": "n%02d" % i, "x": rnd.uniform(0, 400), "y": rnd.uniform(0, 300),
              "w": rnd.uniform(40, 190), "h": rnd.uniform(30, 90)} for i in range(60)]

    assert overlapping(boxes), "the crowd starts overlapping"
    assert overlapping(placed(boxes, separate(source, boxes))) == []


def test_the_result_does_not_depend_on_the_input_order(source):
    rnd = random.Random(11)
    boxes = [{"id": "n%02d" % i, "x": rnd.uniform(0, 200), "y": rnd.uniform(0, 150),
              "w": 80, "h": 40} for i in range(20)]
    shuffled = boxes[:]
    random.Random(3).shuffle(shuffled)

    assert separate(source, boxes) == separate(source, shuffled)


def test_boxes_on_the_same_spot_still_separate(source):
    boxes = [{"id": "a", "x": 5, "y": 5, "w": 60, "h": 30},
             {"id": "b", "x": 5, "y": 5, "w": 60, "h": 30}]

    assert overlapping(placed(boxes, separate(source, boxes))) == []


def test_a_long_row_is_spread_in_one_go_and_stays_a_row(source):
    # A Tree or Grid row whose labels are wider than the room the layout gave them.
    boxes = [{"id": "n%03d" % i, "x": i * 50, "y": 0, "w": 100, "h": 30} for i in range(300)]
    after = placed(boxes, separate(source, boxes))

    assert overlapping(after) == []
    assert all(b["y"] == 0 for b in after), "the row stays a row"
    assert sum(b["x"] for b in after) / 300 == pytest.approx(sum(b["x"] for b in boxes) / 300, abs=0.5)


WORST = r"""
function sweep(boxes, moved, gap) {
  var bs = boxes.map(function (b) { var p = moved[b.id] || b; return { x: p.x, y: p.y, hw: b.w / 2, hh: b.h / 2 }; });
  bs.sort(function (a, b) { return (a.x - a.hw) - (b.x - b.hw); });
  var c = 0;
  for (var i = 0; i < bs.length; i++) for (var j = i + 1; j < bs.length; j++) {
    if (bs[j].x - bs[j].hw >= bs[i].x + bs[i].hw + gap - 0.01) break;
    if (Math.abs(bs[i].y - bs[j].y) < bs[i].hh + bs[j].hh + gap - 0.01) c++;
  }
  return c;
}
function rnd(seed) { return function () { seed = (seed * 16807) % 2147483647; return (seed - 1) / 2147483646; }; }
var cases = {
  column: function (i) { return { x: 0, y: i * 10, w: 150, h: 30 }; },
  oneSpot: function (i) { return { x: 0, y: 0, w: 120, h: 30 }; },
  tightGrid: function (i) { return { x: (i % 55) * 60, y: Math.floor(i / 55) * 40, w: 140, h: 30 }; },
  crowd: (function () { var r = rnd(7); return function (i) { return { x: r() * 3000, y: r() * 2000, w: 40 + r() * 150, h: 30 + r() * 60 }; }; })(),
  treeRows: function (i) { return { x: (i % 300) * 90, y: Math.floor(i / 300) * 120, w: 130, h: 30 }; }
};
var out = {};
Object.keys(cases).forEach(function (name) {
  var boxes = [];
  for (var i = 0; i < 3000; i++) { var b = cases[name](i); b.id = "n" + i; boxes.push(b); }
  var t0 = process.hrtime.bigint();
  var moved = _separateBoxes(boxes, 8);
  out[name] = { ms: Number(process.hrtime.bigint() - t0) / 1e6, left: sweep(boxes, moved, 8) };
});
console.log(JSON.stringify(out));
"""


def test_the_worst_inputs_at_the_node_cap_end_with_no_overlap_and_soon(source):
    # 3000 nodes, the most _removeOverlaps takes on. The first pass of 0.8.2 pushed pairs half way
    # again and again: it took 17 s on a column and still left thousands of overlaps.
    result = node_json(separation(source) + WORST)

    for name, r in result.items():
        assert r["left"] == 0, "%s: %d overlapping pairs left" % (name, r["left"])
        assert r["ms"] < 5000, "%s took %.0f ms" % (name, r["ms"])


def test_after_every_layout_overlapping_nodes_are_moved_apart(source):
    body = extract_function(source, "_afterLayout")
    pins = body.index("_applyPins(inst);")

    assert pins < body.index("_removeOverlaps(id);", pins), "after the pinned nodes are back, before the fit"


# ── On a drawn graph ─────────────────────────────────────────────────────


def drawn(source: str, elements: list, pins: dict | None = None) -> dict:
    """_removeOverlaps on a headless Cytoscape graph of 100 x 40 nodes; every node's box after it."""
    script = (
        "const _src = require('fs').readFileSync(" + json.dumps(str(CYTOSCAPE_JS)) + ", 'utf8');\n"
        "const _m = { exports: {} };\nnew Function('module','exports',_src)(_m, _m.exports);\n"
        "const cytoscape = _m.exports;\n"
        + separation(source) + extract_function(source, "_pins") + "\n" + extract_function(source, "_removeOverlaps")
        + "\nvar instances = {};\n"
        # The preset layout keeps the positions given; without it Cytoscape puts every node at 0, 0.
        "var cy = cytoscape({ headless: true, styleEnabled: true, layout: { name: 'preset' }, elements: " + json.dumps(elements) + ",\n"
        "  style: [{ selector: 'node', style: { width: 100, height: 40, label: '' } },\n"
        "          { selector: ':parent', style: { padding: 10 } }] });\n"
        "instances.g = { cy: cy, view: { layout: { algorithm: 'dagre' }, pins: { dagre: " + json.dumps(pins or {}) + " } } };\n"
        "_removeOverlaps('g');\n"
        "var out = {};\n"
        "cy.nodes().forEach(function (n) { var b = n.boundingBox({ includeLabels: true });\n"
        "  out[n.id()] = { x: n.position('x'), y: n.position('y'), x1: b.x1, x2: b.x2, y1: b.y1, y2: b.y2 }; });\n"
        # Headless Cytoscape keeps Node's event loop alive: leave once the answer is written.
        "process.stdout.write(JSON.stringify(out), function () { process.exit(0); });\n")
    return node_json(script)


def apart(a: dict, b: dict, gap: float = GAP - 0.01) -> bool:
    return a["x2"] + gap <= b["x1"] or b["x2"] + gap <= a["x1"] or a["y2"] + gap <= b["y1"] or b["y2"] + gap <= a["y1"]


def node(id_: str, x: float, y: float, parent: str | None = None) -> dict:
    data = {"id": id_}
    if parent:
        data["parent"] = parent
    return {"group": "nodes", "data": data, "position": {"x": x, "y": y}}


def test_a_drawn_graph_ends_with_no_overlap(source):
    out = drawn(source, [node("a", 0, 0), node("b", 30, 0), node("c", 60, 10)])

    assert apart(out["a"], out["b"]) and apart(out["a"], out["c"]) and apart(out["b"], out["c"])


def test_a_pinned_node_keeps_its_place_on_the_drawn_graph(source):
    out = drawn(source, [node("a", 0, 0), node("b", 30, 0)], pins={"a": [0, 0]})

    assert (out["a"]["x"], out["a"]["y"]) == (0, 0)
    assert apart(out["a"], out["b"])


def test_a_cluster_moves_as_one_box(source):
    out = drawn(source, [{"group": "nodes", "data": {"id": "P"}}, node("p1", 0, 0, "P"), node("p2", 120, 0, "P"),
                         {"group": "nodes", "data": {"id": "Q"}}, node("q1", 60, 20, "Q"), node("q2", 180, 20, "Q")])

    assert apart(out["P"], out["Q"]), "the clusters no longer overlap"
    assert out["p2"]["x"] - out["p1"]["x"] == pytest.approx(120) and out["p2"]["y"] == pytest.approx(out["p1"]["y"])
    assert out["q2"]["x"] - out["q1"]["x"] == pytest.approx(120) and out["q2"]["y"] == pytest.approx(out["q1"]["y"])


def test_inside_a_cluster_its_members_are_moved_apart(source):
    out = drawn(source, [{"group": "nodes", "data": {"id": "R"}}, node("r1", 0, 0, "R"), node("r2", 30, 0, "R")])

    assert apart(out["r1"], out["r2"])
    assert out["R"]["x1"] <= min(out["r1"]["x1"], out["r2"]["x1"]), "the cluster grew around them"


def test_a_cluster_that_grows_keeps_clear_of_its_neighbours(source):
    # s is clear of R as drawn; once R's members are apart, R reaches s. The members go first.
    out = drawn(source, [{"group": "nodes", "data": {"id": "R"}}, node("r1", 0, 0, "R"), node("r2", 30, 0, "R"),
                         node("s", 170, 0)])

    assert apart(out["r1"], out["r2"])
    assert apart(out["R"], out["s"])


def test_a_cluster_that_holds_a_pinned_node_stays_where_it_is(source):
    out = drawn(source, [{"group": "nodes", "data": {"id": "P"}}, node("p1", 0, 0, "P"), node("p2", 120, 0, "P"),
                         node("s", 60, 20)], pins={"p1": [0, 0]})

    assert (out["p1"]["x"], out["p1"]["y"]) == (0, 0)
    assert (out["p2"]["x"], out["p2"]["y"]) == (120, 0)
    assert apart(out["P"], out["s"])
