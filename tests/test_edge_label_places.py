"""Edge labels keep off the nodes and off each other (0.8.2).

After every layout - and after a style switch or a node dropped by hand - each edge label takes the
nearest place along its own edge that covers no node and no label placed before it, the labels with
the least room first. Where its edge has no such place the label is tucked away, and it shows while
its edge is hovered or selected. `_placeLabels` decides - boxes in, moves out - so it runs here under
Node; the two stylesheet rules that draw its decisions run on a real, headless Cytoscape.
"""
from __future__ import annotations

import json
import random
import shutil

import pytest

from .js_engine import ONTOINK_JS, extract_function, run_node

pytestmark = pytest.mark.skipif(shutil.which("node") is None, reason="Node.js is not installed")

GAP = 2
CYTOSCAPE_JS = ONTOINK_JS.parent / "vendor" / "cytoscape.min.js"


@pytest.fixture(scope="module")
def source() -> str:
    return ONTOINK_JS.read_text(encoding="utf-8")


def node_json(script: str):
    proc = run_node(script)
    assert proc.returncode == 0, proc.stderr
    return json.loads(proc.stdout)


def place(source: str, labels: list, obstacles: list, gap: int = GAP) -> dict:
    return node_json(extract_function(source, "_placeLabels") + "\nconsole.log(JSON.stringify(_placeLabels("
                     + json.dumps(labels) + ", " + json.dumps(obstacles) + ", " + str(gap) + ")));")


def box(x: float, y: float, w: float, h: float) -> dict:
    return {"x1": x - w / 2, "y1": y - h / 2, "x2": x + w / 2, "y2": y + h / 2}


def label(id_: str, x: float, y: float, w: float = 60, h: float = 16, ux: float = 1.0, uy: float = 0.0,
          reach: float = 100) -> dict:
    return dict(box(x, y, w, h), id=id_, ux=ux, uy=uy, reach=reach)


def moved_box(l: dict, out: dict) -> dict:
    dx, dy = out["moved"].get(l["id"], [0, 0])
    return {"x1": l["x1"] + dx, "y1": l["y1"] + dy, "x2": l["x2"] + dx, "y2": l["y2"] + dy}


def covers(a: dict, b: dict) -> bool:
    return a["x1"] < b["x2"] and b["x1"] < a["x2"] and a["y1"] < b["y2"] and b["y1"] < a["y2"]


# ── Where each label goes ────────────────────────────────────────────────


def test_a_label_clear_of_everything_stays_where_it_is(source):
    assert place(source, [label("e", 0, 0)], [box(200, 0, 50, 30)]) == {"moved": {}, "tucked": []}


def test_a_label_on_a_node_slides_along_its_edge_to_the_nearest_free_place(source):
    # A level edge whose label lies on a node 40 wide: clear of it 30 + 20 + 2 either way.
    l = label("e", 0, 0, reach=100)
    out = place(source, [l], [box(0, 0, 40, 40)])
    dx, dy = out["moved"]["e"]

    assert dy == 0, "along its edge"
    assert 52 <= abs(dx) < 52 + 8, "the nearest free place"
    assert not covers(moved_box(l, out), box(0, 0, 40 + 2 * GAP, 40 + 2 * GAP))


def test_a_label_slides_back_along_its_edge_when_ahead_is_taken(source):
    out = place(source, [label("e", 0, 0, reach=100)], [box(0, 0, 40, 40), box(70, 0, 60, 40)])
    dx, dy = out["moved"]["e"]

    assert dy == 0 and -60 < dx <= -52


def test_a_slanted_label_slides_along_its_slanted_edge(source):
    out = place(source, [label("e", 0, 0, ux=0.6, uy=0.8, reach=150)], [box(0, 0, 40, 40)])
    dx, dy = out["moved"]["e"]

    assert dx * 0.8 == pytest.approx(dy * 0.6)


def test_a_label_never_leaves_its_edge(source):
    # Clear of the node only 82 away, and its edge leaves it 30 either way.
    out = place(source, [label("e", 0, 0, reach=30)], [box(0, 0, 100, 40)])

    assert out == {"moved": {}, "tucked": ["e"]}


def test_two_labels_on_one_spot_do_not_cover_each_other(source):
    labels = [label("a", 0, 0), label("b", 0, 0)]
    out = place(source, labels, [])

    assert len(out["moved"]) == 1 and out["tucked"] == []
    assert not covers(moved_box(labels[0], out), moved_box(labels[1], out))


def test_the_label_with_the_least_room_keeps_its_place(source):
    out = place(source, [label("roomy", 0, 0, reach=100), label("tight", 0, 0, reach=0)], [])

    assert "tight" not in out["moved"] and "tight" not in out["tucked"]
    assert "roomy" in out["moved"]


def test_a_tucked_label_leaves_its_place_to_the_others(source):
    # "boxed" lies on a node and may not move: it is tucked. "late" lies on boxed's place, not on the
    # node, and keeps its own place.
    out = place(source, [label("boxed", 0, 0, reach=0), label("late", 30, 0, reach=10)], [box(-40, 0, 40, 40)])

    assert out["tucked"] == ["boxed"]
    assert out["moved"] == {}


def test_the_result_does_not_depend_on_the_input_order(source):
    rnd = random.Random(4)
    labels = [label("e%02d" % i, rnd.uniform(0, 300), rnd.uniform(0, 300), ux=0.6, uy=0.8,
                    reach=rnd.choice([0, 20, 80])) for i in range(30)]
    obstacles = [box(rnd.uniform(0, 300), rnd.uniform(0, 300), 50, 30) for _ in range(15)]
    shuffled = labels[:]
    random.Random(9).shuffle(shuffled)

    assert place(source, labels, obstacles) == place(source, shuffled, obstacles)


def test_no_label_placed_covers_a_node_or_another_label(source):
    rnd = random.Random(12)
    labels = [label("e%02d" % i, rnd.uniform(0, 400), rnd.uniform(0, 400), ux=1.0, uy=0.0,
                    reach=rnd.uniform(0, 120)) for i in range(40)]
    obstacles = [box(rnd.uniform(0, 400), rnd.uniform(0, 400), 60, 30) for _ in range(20)]
    out = place(source, labels, obstacles)
    shown = [moved_box(l, out) for l in labels if l["id"] not in out["tucked"]]

    assert out["tucked"], "some have nowhere to go"
    assert not any(covers(s, o) for s in shown for o in obstacles)
    assert not any(covers(shown[i], shown[j]) for i in range(len(shown)) for j in range(i + 1, len(shown)))


# ── How the decisions are drawn ──────────────────────────────────────────


def styled(source: str, data: dict, select: bool = False) -> dict:
    """An edge's label style on a headless Cytoscape with the base edge rule and the view rules."""
    script = (
        "const _src = require('fs').readFileSync(" + json.dumps(str(CYTOSCAPE_JS)) + ", 'utf8');\n"
        "const _m = { exports: {} };\nnew Function('module','exports',_src)(_m, _m.exports);\n"
        "const cytoscape = _m.exports;\n" + extract_function(source, "_viewOverlayRules") + "\n"
        "var cy = cytoscape({ headless: true, styleEnabled: true, layout: { name: 'preset' },\n"
        "  elements: [{ data: { id: 'a' } }, { data: { id: 'b' } }, { data: Object.assign({ id: 'e', source: 'a', target: 'b', label: 'rdfs:range' }, "
        + json.dumps(data) + ") }],\n"
        "  style: [{ selector: 'edge', style: { label: 'data(label)', 'text-margin-y': -10, 'text-background-opacity': 0.9 } }]\n"
        "    .concat(_viewOverlayRules()) });\n"
        "var e = cy.getElementById('e');\n" + ("e.select();\n" if select else "") +
        "var out = { mx: e.pstyle('text-margin-x').pfValue, my: e.pstyle('text-margin-y').pfValue,\n"
        "  text: e.pstyle('text-opacity').value, background: e.pstyle('text-background-opacity').value };\n"
        "process.stdout.write(JSON.stringify(out), function () { process.exit(0); });\n")
    return node_json(script)


def test_a_label_left_alone_is_drawn_by_the_stylesheet(source):
    assert styled(source, {}) == {"mx": 0, "my": -10, "text": 1, "background": 0.9}


def test_a_slid_label_is_drawn_where_it_was_slid(source):
    out = styled(source, {"oiLabelMx": 12, "oiLabelMy": -4})

    assert (out["mx"], out["my"]) == (12, -4)


def test_a_tucked_label_is_not_drawn(source):
    out = styled(source, {"oiLabelTucked": True})

    assert (out["text"], out["background"]) == (0, 0)


def test_a_tucked_label_shows_while_its_edge_is_hovered(source):
    out = styled(source, {"oiLabelTucked": True, "oiLabelPeek": True})

    assert (out["text"], out["background"]) == (1, 0.9)


def test_a_tucked_label_shows_while_its_edge_is_selected(source):
    out = styled(source, {"oiLabelTucked": True}, select=True)

    assert (out["text"], out["background"]) == (1, 0.9)


# ── When ─────────────────────────────────────────────────────────────────


def test_labels_are_placed_after_every_layout_once_the_nodes_are_apart(source):
    body = extract_function(source, "_afterLayout")

    assert body.index("_removeOverlaps(id);") < body.index("_placeEdgeLabels(id);")


def test_labels_are_placed_again_after_a_style_switch(source):
    body = extract_function(source, "applyStylePreset")

    assert body.index("cy.style(stylesheet);") < body.index("_placeEdgeLabels(id);")


def test_labels_are_placed_again_when_a_node_is_dropped(source):
    body = extract_function(source, "_installViewControls")
    drop = body.index('cy.on("dragfree", "node"')

    assert "_placeEdgeLabels(id);" in body[drop:body.index("\n", drop)]


def test_every_graph_shows_a_tucked_label_on_hover(source):
    assert "_wireLabelPeek(cy);" in extract_function(source, "_installViewControls")


# ── On a drawn graph ─────────────────────────────────────────────────────
# Headless Cytoscape measures no text, so no label is placed here; what is checked is what the
# glue does around the placing. Cytoscape's removeData leaves an element's style as it was: a label
# tucked once stayed transparent after its flag was gone, so the next placing passed it by.


def on_graph(source: str, edges: list, body: str) -> dict:
    script = (
        "const _src = require('fs').readFileSync(" + json.dumps(str(CYTOSCAPE_JS)) + ", 'utf8');\n"
        "const _m = { exports: {} };\nnew Function('module','exports',_src)(_m, _m.exports);\n"
        "const cytoscape = _m.exports;\n"
        + "\n".join(extract_function(source, f) for f in ("_viewOverlayRules", "_placeLabels", "_placeEdgeLabels", "_wireLabelPeek"))
        + "\nvar instances = {};\n"
        "var cy = cytoscape({ headless: true, styleEnabled: true, layout: { name: 'preset' },\n"
        "  elements: [{ data: { id: 'a' }, position: { x: 0, y: 0 } }, { data: { id: 'b' }, position: { x: 300, y: 0 } }]\n"
        "    .concat(" + json.dumps(edges) + ".map(function (d) { return { data: Object.assign({ source: 'a', target: 'b', label: 'p' }, d) }; })),\n"
        "  style: [{ selector: 'edge', style: { label: 'data(label)', 'text-margin-y': -10, 'text-background-opacity': 0.9 } }]\n"
        "    .concat(_viewOverlayRules()) });\n"
        "instances.g = { cy: cy };\n"
        "function drawn(id) { var e = cy.getElementById(id); return { text: e.pstyle('text-opacity').value,\n"
        "  mx: e.pstyle('text-margin-x').pfValue, my: e.pstyle('text-margin-y').pfValue }; }\n"
        + body +
        "\nprocess.stdout.write(JSON.stringify(out), function () { process.exit(0); });\n")
    return node_json(script)


def test_placing_again_clears_what_was_placed_before(source):
    out = on_graph(source, [{"id": "t", "oiLabelTucked": True}, {"id": "s", "oiLabelMx": 30, "oiLabelMy": 5}],
                   "_placeEdgeLabels('g'); var out = { t: drawn('t'), s: drawn('s') };")

    assert out["t"]["text"] == 1, "the label tucked before is drawn again"
    assert (out["s"]["mx"], out["s"]["my"]) == (0, -10), "the label slid before is back at its own place"


def test_a_tucked_label_shows_while_hovered_and_hides_again_after(source):
    out = on_graph(source, [{"id": "t", "oiLabelTucked": True}],
                   "_wireLabelPeek(cy); var e = cy.getElementById('t'), out = {};\n"
                   "out.before = drawn('t'); e.emit('mouseover'); out.over = drawn('t'); e.emit('mouseout'); out.after = drawn('t');")

    assert [out["before"]["text"], out["over"]["text"], out["after"]["text"]] == [0, 1, 0]
