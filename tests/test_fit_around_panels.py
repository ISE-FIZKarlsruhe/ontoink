"""After every layout, and on Fit, the drawing is fitted around the panels (0.8.2).

The Legend, the Prefixes and the minimap lie over the canvas; a drawing fitted to the whole canvas
had nodes under them. Now every rectangle bounded by the canvas's and the panels' edges that no
panel covers is tried, and the drawing is shown as large as it can be in the best of them.
`_fitViewport` decides - canvas, panels and the drawing's box in, zoom and pan out - so it runs
here under Node.
"""
from __future__ import annotations

import json
import shutil

import pytest

from .js_engine import ONTOINK_JS, extract_function, run_node

pytestmark = pytest.mark.skipif(shutil.which("node") is None, reason="Node.js is not installed")

W, H, PAD = 1000, 500, 30


@pytest.fixture(scope="module")
def source() -> str:
    return ONTOINK_JS.read_text(encoding="utf-8")


def viewport(source: str, panels: list, bb: dict, w: int = W, h: int = H, min_zoom: float = 1e-4,
             max_zoom: float = 10) -> dict:
    proc = run_node(extract_function(source, "_fitViewport") + "\nconsole.log(JSON.stringify(_fitViewport("
                    + ", ".join(json.dumps(a) for a in (w, h, panels, bb, PAD, min_zoom, max_zoom)) + ")));")
    assert proc.returncode == 0, proc.stderr
    return json.loads(proc.stdout)


def drawing(x1: float, y1: float, x2: float, y2: float) -> dict:
    return {"x1": x1, "y1": y1, "x2": x2, "y2": y2, "w": x2 - x1, "h": y2 - y1}


def on_canvas(v: dict, bb: dict) -> dict:
    z, p = v["zoom"], v["pan"]
    return {"x1": p["x"] + z * bb["x1"], "y1": p["y"] + z * bb["y1"], "x2": p["x"] + z * bb["x2"], "y2": p["y"] + z * bb["y2"]}


def covers(a: dict, b: dict) -> bool:
    return a["x1"] < b["x2"] - 1e-6 and b["x1"] < a["x2"] - 1e-6 and a["y1"] < b["y2"] - 1e-6 and b["y1"] < a["y2"] - 1e-6


LEGEND = {"x1": 12, "y1": H - 12 - 150, "x2": 12 + 200, "y2": H - 12}
PREFIXES = {"x1": W - 12 - 250, "y1": H - 12 - 120, "x2": W - 12, "y2": H - 12}
MINIMAP = {"x1": W - 8 - 150, "y1": 8, "x2": W - 8, "y2": 108}


def test_with_no_panel_it_fits_as_cytoscape_does(source):
    bb = drawing(0, 0, 400, 200)
    v = viewport(source, [], bb)

    assert v["zoom"] == pytest.approx(min((W - 2 * PAD) / 400, (H - 2 * PAD) / 200))
    assert v["pan"] == pytest.approx({"x": (W - v["zoom"] * 400) / 2, "y": (H - v["zoom"] * 200) / 2})


@pytest.mark.parametrize("bb", [drawing(0, 0, 900, 120), drawing(0, 0, 120, 900), drawing(-50, -50, 350, 250)],
                         ids=["wide", "tall", "square"])
def test_no_panel_covers_the_drawing(source, bb):
    v = viewport(source, [LEGEND, PREFIXES, MINIMAP], bb)
    shown = on_canvas(v, bb)

    assert not any(covers(shown, p) for p in (LEGEND, PREFIXES, MINIMAP))
    assert shown["x1"] >= -1e-6 and shown["y1"] >= -1e-6 and shown["x2"] <= W + 1e-6 and shown["y2"] <= H + 1e-6


def test_a_wide_drawing_goes_above_the_panel(source):
    # Above the Legend the whole width is free, 338 high; beside it, 788 wide and the whole height.
    v = viewport(source, [LEGEND], drawing(0, 0, 800, 100))

    assert v["zoom"] == pytest.approx(min((W - 2 * PAD) / 800, (LEGEND["y1"] - 2 * PAD) / 100))


def test_a_tall_drawing_goes_beside_the_panel(source):
    v = viewport(source, [LEGEND], drawing(0, 0, 100, 800))

    assert v["zoom"] == pytest.approx(min((W - LEGEND["x2"] - 2 * PAD) / 100, (H - 2 * PAD) / 800))


def test_panels_that_leave_no_room_are_fitted_over(source):
    bb = drawing(0, 0, 400, 200)

    assert viewport(source, [{"x1": 0, "y1": 0, "x2": W, "y2": H}], bb) == viewport(source, [], bb)


def test_the_zoom_stays_within_its_limits(source):
    v = viewport(source, [LEGEND], drawing(0, 0, 10, 10), max_zoom=2)

    assert v["zoom"] == 2


def test_after_every_layout_the_drawing_is_fitted_around_the_panels(source):
    body = extract_function(source, "_afterLayout")

    assert "_fitFree(id, vis, 30," in body
    assert "cy.fit(vis" not in body and "fit: { eles: vis" not in body


def test_fit_fits_around_the_panels(source):
    assert "_fitFree(id," in extract_function(source, "fit")


def test_the_first_view_is_fitted_again_once_the_panels_are_built(source):
    # The first layout runs in _finishBoot, before the Legend, the Prefixes and the minimap exist; a
    # page opened with the Legend over the drawing.
    fence = extract_function(source, "initGraph")
    after = fence.index("initMinimap(containerId, cy);")
    assert after < fence.index("_refitAroundPanels(containerId);", after) < fence.index("autoFocusLargeGraph(")
    play = extract_function(source, "playground")
    assert play.index("buildNsOverlay(container, data);") < play.index("_refitAroundPanels(containerId);")


@pytest.mark.parametrize("viewport, fitted", [(None, True), ({"zoom": 2, "pan": {"x": 1, "y": 2}}, False)],
                         ids=["no saved viewport", "a saved viewport"])
def test_a_view_that_brings_back_its_viewport_is_left_as_it_was(source, viewport, fitted):
    proc = run_node(extract_function(source, "_refitAroundPanels") + """
var calls = [], shown = { length: 3 };
function _fitFree(id, eles, padding, animate) { calls.push([id, eles === shown, padding, animate]); }
function _shownEles() { return shown; }
var instances = { g: { cy: {}, view: { viewport: %s } } };
_refitAroundPanels("g");
console.log(JSON.stringify(calls));
""" % json.dumps(viewport))
    assert proc.returncode == 0, proc.stderr

    assert json.loads(proc.stdout) == ([["g", True, 30, False]] if fitted else [])


def test_the_opening_focus_and_show_all_are_fitted_around_the_panels(source):
    focus = extract_function(source, "autoFocusLargeGraph")
    assert "_fitFree(containerId, hood, 40, false);" in focus and "cy.fit(hood" not in focus
    show_all = extract_function(source, "resetFocus")
    assert "_fitFree(id, _shownEles(inst.cy), 30, false);" in show_all and "cy.fit(null" not in show_all


def test_a_new_layout_is_fitted_around_the_panels_it_shows(source):
    # Changing the layout shows the Legend and the Prefixes again, even closed ones. A still layout
    # (Dagre) is fitted before _runLayout returns, so they are shown first.
    body = extract_function(source, "changeLayout")

    assert body.index("buildLegendOverlay(c, inst.data)") < body.index("_runLayout(id,")
    assert body.index("buildNsOverlay(c, inst.data)") < body.index("_runLayout(id,")
