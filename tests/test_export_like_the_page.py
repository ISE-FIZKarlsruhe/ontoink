"""A downloaded PNG or SVG looks like the graph on the page (0.8.2).

Reported: the Legend and the Prefixes came out small, or not as the page shows them. The PNG was the
whole drawing at twice its own size and more, with the boxes at their page size in a margin below
it, so the further a drawing was zoomed out on the page, the smaller its boxes came out. The SVG put
them below the canvas too, and drew no icon for most kinds of node.

Now both are the canvas as the page shows it, with the Legend and the Prefixes where they lie on
it, all at one scale. A drawing cut by the canvas's edge, or lying under a panel, is fitted around
the panels first, as Fit does, and the reader's own view comes back after.
"""
from __future__ import annotations

import json
import shutil

import pytest

from .js_engine import ONTOINK_JS, extract_function, run_node

pytestmark = pytest.mark.skipif(shutil.which("node") is None, reason="Node.js is not installed")


@pytest.fixture(scope="module")
def source() -> str:
    return ONTOINK_JS.read_text(encoding="utf-8")


def call(source: str, name: str, *args, prelude: str = ""):
    proc = run_node(prelude + extract_function(source, name) + "\nconsole.log(JSON.stringify(" + name + "("
                    + ", ".join(json.dumps(a) for a in args) + ")));")
    assert proc.returncode == 0, proc.stderr
    return json.loads(proc.stdout)


LIMITS = "var EXPORT_TARGET_PX = 3000, EXPORT_MAX_SIDE = 14000, EXPORT_MAX_AREA = 60e6;\n"


# ── How large ────────────────────────────────────────────────────────────


def test_the_export_is_large_enough_to_print(source):
    # The canvas as shown, its long edge near 3000 px.
    assert call(source, "_exportViewScale", 686, 900, 1, 1, None, prelude=LIMITS) == pytest.approx(3.33)


def test_a_drawing_zoomed_out_on_the_page_is_still_drawn_at_twice_its_size(source):
    assert call(source, "_exportViewScale", 686, 900, 0.25, 1, None, prelude=LIMITS) == pytest.approx(8)


def test_the_browsers_canvas_limits_hold(source):
    s = call(source, "_exportViewScale", 686, 900, 0.05, 1, None, prelude=LIMITS)

    assert 686 * 900 * s * s <= 60e6, "a scale rounded up would pass the limit"
    assert s == pytest.approx(9.85, abs=0.02)


def test_the_screens_pixel_ratio_is_divided_out(source):
    assert call(source, "_exportViewScale", 686, 900, 1, 2, None, prelude=LIMITS) == pytest.approx(1.67)


def test_a_scale_asked_for_is_used(source):
    assert call(source, "_exportViewScale", 686, 900, 0.05, 1, 4, prelude=LIMITS) == 4


# ── When the view is fitted first ────────────────────────────────────────

PANELS = [{"x1": 12, "y1": 757, "x2": 273, "y2": 888}, {"x1": 439, "y1": 821, "x2": 674, "y2": 888}]


def test_a_drawing_on_the_canvas_and_clear_of_the_panels_is_exported_as_shown(source):
    boxes = [{"x1": 100, "y1": 50, "x2": 300, "y2": 120}, {"x1": 300, "y1": 600, "x2": 500, "y2": 700}]

    assert call(source, "_cutOrCovered", boxes, 686, 900, PANELS) is False


def test_a_drawing_cut_by_the_canvas_edge_is_fitted_first(source):
    boxes = [{"x1": 100, "y1": 50, "x2": 300, "y2": 120}, {"x1": 600, "y1": 300, "x2": 720, "y2": 340}]

    assert call(source, "_cutOrCovered", boxes, 686, 900, PANELS) is True


def test_a_node_under_a_panel_is_fitted_first(source):
    boxes = [{"x1": 100, "y1": 50, "x2": 300, "y2": 120}, {"x1": 200, "y1": 740, "x2": 320, "y2": 780}]

    assert call(source, "_cutOrCovered", boxes, 686, 900, PANELS) is True


# ── The boxes ────────────────────────────────────────────────────────────

STUB_CTX = """
var texts = [];
var ctx = new Proxy({}, { get: function (t, k) {
  if (k === "fillText") return function (s, x, y) { texts.push([s, x, y]); };
  if (k === "measureText") return function (s) { return { width: String(s).length * 6 }; };
  if (k in t) return t[k];
  return function () {};
}, set: function (t, k, v) { t[k] = v; return true; } });
"""
LEGEND_DATA = {"nodes": [{"data": {"type": t, "color": "#ccc"}} for t in ("Class", "Literal", "ObjectProperty", "Class expression")],
               "edges": [{"data": {"edgeType": t}} for t in ("data-property", "subclass", "object-property")]}
NS_DATA = {"activeNamespaces": {"skos": "http://www.w3.org/2004/02/skos/core#", "ex": "http://example.org/",
                                "obo": "http://purl.obolibrary.org/obo/"}}


def box_and_last_row(source: str, name: str, data: dict, dom_h=None):
    script = (STUB_CTX + extract_function(source, "drawRoundRect") + "\n" + extract_function(source, name) + "\n"
              + ("var EDGE_DEFS_EXPORT = {};\n" if name == "drawLegendBox" else "")
              + "var h = " + name + "(ctx, " + json.dumps(data) + ", 0, 0, 1, 260" + (", %s" % dom_h if dom_h else "") + ");\n"
              "console.log(JSON.stringify({ h: h, last: Math.max.apply(null, texts.map(function (t) { return t[2]; })) }));")
    proc = run_node(script)
    assert proc.returncode == 0, proc.stderr
    return json.loads(proc.stdout)


def test_the_legend_box_ends_just_below_its_last_row(source):
    r = box_and_last_row(source, "drawLegendBox", LEGEND_DATA)

    assert r["last"] + 3 <= r["h"] <= r["last"] + 25, r


def test_the_legend_box_is_as_tall_as_on_the_page_but_never_cuts_a_row(source):
    taller = box_and_last_row(source, "drawLegendBox", LEGEND_DATA, dom_h=200)
    shorter = box_and_last_row(source, "drawLegendBox", LEGEND_DATA, dom_h=60)

    assert taller["h"] == 200
    assert shorter["h"] >= shorter["last"] + 3


def test_the_prefixes_box_ends_just_below_its_last_row(source):
    r = box_and_last_row(source, "drawNsBox", NS_DATA)

    assert r["last"] + 3 <= r["h"] <= r["last"] + 15, r


def test_the_prefixes_box_is_as_tall_as_on_the_page_but_never_cuts_a_row(source):
    taller = box_and_last_row(source, "drawNsBox", NS_DATA, dom_h=120)
    shorter = box_and_last_row(source, "drawNsBox", NS_DATA, dom_h=30)

    assert taller["h"] == 120
    assert shorter["h"] >= shorter["last"] + 3


# ── The Legend's colours ─────────────────────────────────────────────────

CYTOSCAPE_JS = ONTOINK_JS.parent / "vendor" / "cytoscape.min.js"


def live_colours(source: str, elements: list) -> dict:
    """getLiveStyles on a headless Cytoscape whose nodes take their colour from data, with the view rules."""
    script = (
        "const _src = require('fs').readFileSync(" + json.dumps(str(CYTOSCAPE_JS)) + ", 'utf8');\n"
        "const _m = { exports: {} };\nnew Function('module','exports',_src)(_m, _m.exports);\n"
        "const cytoscape = _m.exports;\n" + extract_function(source, "_viewOverlayRules") + "\n"
        + extract_function(source, "getLiveStyles") + "\nvar instances = {};\n"
        "var cy = cytoscape({ headless: true, styleEnabled: true, layout: { name: 'preset' }, elements: " + json.dumps(elements) + ",\n"
        "  style: [{ selector: 'node', style: { 'background-color': 'data(color)', shape: 'rectangle' } }].concat(_viewOverlayRules()) });\n"
        "instances.g = { cy: cy };\n"
        "process.stdout.write(JSON.stringify(getLiveStyles({ id: 'g' }).typeColors), function () { process.exit(0); });\n")
    proc = run_node(script)
    assert proc.returncode == 0, proc.stderr
    return json.loads(proc.stdout)


PINK, TILE = "rgb(244,114,182)", "rgb(224,242,254)"


def test_the_legend_takes_a_kinds_own_colour_not_a_folded_tiles(source):
    # A Stratified fold makes a class a pale blue tile; the last class drawn was one, and the Legend of
    # the exports said classes are pale blue.
    colours = live_colours(source, [
        {"data": {"id": "a", "type": "Class", "color": "#f472b6"}},
        {"data": {"id": "b", "type": "Class", "color": "#f472b6"}, "classes": "oi-tile oi-fold-tile"}])

    assert colours["Class"] == PINK


def test_a_kind_drawn_only_as_tiles_keeps_what_its_nodes_show(source):
    colours = live_colours(source, [
        {"data": {"id": "b", "type": "Class", "color": "#f472b6"}, "classes": "oi-tile oi-fold-tile"}])

    assert colours["Class"] == TILE


# ── The two exports ──────────────────────────────────────────────────────


def test_the_png_is_the_canvas_as_shown_with_the_panels_where_they_lie(source):
    body = extract_function(source, "exportPNG")

    assert "full:false" in body and "full:true" not in body
    assert "_exportFit(id)" in body and "_panelRects(id)" in body
    # Where they lie on the page, at the picture's one scale k; a box drawn taller than on the page,
    # for its rows, is kept inside the picture.
    assert "drawLegendBox(ctx,exportData,panels.legend.x*k,inside(panels.legend.y*k,lh),k," in body
    assert "drawNsBox(ctx,exportData,panels.prefixes.x*k,inside(panels.prefixes.y*k,nh),k," in body
    assert "cy.viewport(restore)" in body, "the reader's own view comes back"


def test_the_svg_is_the_canvas_as_shown_with_the_panels_where_they_lie(source):
    body = extract_function(source, "exportSVG")

    assert "_exportFit(id)" in body and "_panelRects(id)" in body
    assert "origH+margin" not in body, "no margin below the canvas"
    assert "cy.viewport(restore)" in body, "the reader's own view comes back"


def test_the_svg_legend_draws_every_kind_of_node_as_the_page_does(source):
    body = extract_function(source, "exportSVG")

    assert "shapeIconSvg(" in body and "arrowIconSvg(" in body
