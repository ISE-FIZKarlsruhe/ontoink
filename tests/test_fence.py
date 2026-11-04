"""Tests for the fence handler."""

from pathlib import Path

from ontoink.fence import render_ontoink, reset_counter

FIXTURES = Path(__file__).parent / "fixtures"


def test_render_produces_html():
    reset_counter()
    render_ontoink.docs_dir = str(FIXTURES.parent)

    source = f"source: fixtures/sample-data.ttl\nshape: fixtures/sample-shape.ttl"
    result = render_ontoink(source, "ontoink", "ontoink", {}, None)

    assert "ontoink-container" in result
    assert "data-ontoink-graph" in result
    assert "ov-toolbar" in result
    assert "ov-canvas" in result


def test_render_increments_id():
    reset_counter()
    render_ontoink.docs_dir = str(FIXTURES.parent)
    source = "source: fixtures/sample-data.ttl"

    r1 = render_ontoink(source, "ontoink", "ontoink", {}, None)
    r2 = render_ontoink(source, "ontoink", "ontoink", {}, None)

    assert "ontoink-graph-0" in r1
    assert "ontoink-graph-1" in r2


def test_render_error_on_missing_file():
    reset_counter()
    render_ontoink.docs_dir = str(FIXTURES.parent)
    source = "source: nonexistent.ttl"
    result = render_ontoink(source, "ontoink", "ontoink", {}, None)

    assert "ov-error" in result


def test_render_includes_editor_panel():
    reset_counter()
    render_ontoink.docs_dir = str(FIXTURES.parent)
    source = "source: fixtures/sample-data.ttl\neditor: true"
    result = render_ontoink(source, "ontoink", "ontoink", {}, None)

    assert "ov-editor-panel" in result
    assert "Edit &amp; Validate" in result


def test_render_includes_search_input():
    reset_counter()
    render_ontoink.docs_dir = str(FIXTURES.parent)
    source = "source: fixtures/sample-data.ttl"
    result = render_ontoink(source, "ontoink", "ontoink", {}, None)

    assert "ov-search-input" in result
    assert "ov-layout-select" in result


def test_render_includes_new_toolbar_buttons():
    reset_counter()
    render_ontoink.docs_dir = str(FIXTURES.parent)
    source = "source: fixtures/sample-data.ttl"
    result = render_ontoink(source, "ontoink", "ontoink", {}, None)

    assert "toggleStats" in result
    assert "togglePathFinder" in result
    assert "toggleSparql" in result
    assert "ov-minimap" in result
    assert "ov-stats-panel" in result
    assert "ov-pathfinder-panel" in result
    assert "ov-sparql-panel" in result


def test_render_reasoning_button():
    reset_counter()
    render_ontoink.docs_dir = str(FIXTURES.parent)
    source = "source: fixtures/sample-data.ttl"
    result = render_ontoink(source, "ontoink", "ontoink", {}, None)

    assert "toggleReasoning" in result


def test_render_reasoning_disabled():
    reset_counter()
    render_ontoink.docs_dir = str(FIXTURES.parent)
    source = "source: fixtures/sample-data.ttl\nreasoning: false"
    result = render_ontoink(source, "ontoink", "ontoink", {}, None)

    assert "toggleReasoning" not in result


def test_render_includes_layout_selector():
    reset_counter()
    render_ontoink.docs_dir = str(FIXTURES.parent)
    source = "source: fixtures/sample-data.ttl"
    result = render_ontoink(source, "ontoink", "ontoink", {}, None)

    assert "ov-layout-select" in result
    assert "changeLayout" in result
    assert "dagre" in result.lower()


def test_render_includes_abstract_button():
    reset_counter()
    render_ontoink.docs_dir = str(FIXTURES.parent)
    source = "source: fixtures/sample-data.ttl"
    result = render_ontoink(source, "ontoink", "ontoink", {}, None)

    assert "abstractView" in result


def test_render_includes_coverage_and_sparql():
    reset_counter()
    render_ontoink.docs_dir = str(FIXTURES.parent)
    source = "source: fixtures/sample-data.ttl"
    result = render_ontoink(source, "ontoink", "ontoink", {}, None)

    assert "showCoverage" in result or "toggleStats" in result
    assert "ov-sparql-panel" in result


def _graph_blob(html):
    """Decode the base64 graph payload the fence embeds in the container."""
    import base64
    import json
    import re

    m = re.search(r'data-ontoink-graph="([^"]+)"', html)
    assert m, "no data-ontoink-graph attribute in the rendered HTML"
    return json.loads(base64.b64decode(m.group(1)).decode("utf-8"))


def test_pixel_ratio_option_reaches_the_graph_payload():
    """``pixel_ratio: N`` must survive into the JSON the runtime reads.

    The runtime picks a ratio automatically (device ratio capped at 2, or 1 for
    graphs >= 500 nodes); this fence key is the author's override in either
    direction. Without the propagation it would be silently ignored.
    """
    reset_counter()
    render_ontoink.docs_dir = str(FIXTURES.parent)
    source = "source: fixtures/sample-data.ttl\npixel_ratio: 3"
    data = _graph_blob(render_ontoink(source, "ontoink", "ontoink", {}, None))

    assert data["pixel_ratio"] == 3.0


def test_pixel_ratio_absent_by_default_and_ignores_garbage():
    reset_counter()
    render_ontoink.docs_dir = str(FIXTURES.parent)

    plain = _graph_blob(render_ontoink("source: fixtures/sample-data.ttl", "ontoink", "ontoink", {}, None))
    assert "pixel_ratio" not in plain

    reset_counter()
    bad = _graph_blob(
        render_ontoink("source: fixtures/sample-data.ttl\npixel_ratio: huge", "ontoink", "ontoink", {}, None)
    )
    assert "pixel_ratio" not in bad


# ── view / layout / lod keys (saved views, issue #7) ─────────────────────


def test_view_key_ships_a_saved_view_to_the_runtime(tmp_path):
    import json
    import shutil

    reset_counter()
    shutil.copy(FIXTURES / "sample-data.ttl", tmp_path / "data.ttl")
    view = {"ontoink_view": 1, "layout": {"algorithm": "stratified"}, "show": {"dataProps": False}}
    (tmp_path / "data.ontoink-view.json").write_text(json.dumps(view), encoding="utf-8")
    render_ontoink.docs_dir = str(tmp_path)
    html = render_ontoink("source: data.ttl\nview: data.ontoink-view.json", "ontoink", "ontoink", {}, None)
    assert _graph_blob(html)["viewDefault"] == view


def test_view_key_rejects_files_that_are_not_views(tmp_path, caplog):
    import shutil

    reset_counter()
    shutil.copy(FIXTURES / "sample-data.ttl", tmp_path / "data.ttl")
    (tmp_path / "bad.json").write_text('{"hello": 1}', encoding="utf-8")
    render_ontoink.docs_dir = str(tmp_path)
    html = render_ontoink("source: data.ttl\nview: bad.json\n", "ontoink", "ontoink", {}, None)
    assert "viewDefault" not in _graph_blob(html)
    assert "not an OntoInk view file" in caplog.text


def test_missing_view_file_warns_but_still_renders(tmp_path, caplog):
    import shutil

    reset_counter()
    shutil.copy(FIXTURES / "sample-data.ttl", tmp_path / "data.ttl")
    render_ontoink.docs_dir = str(tmp_path)
    html = render_ontoink("source: data.ttl\nview: nope.json\n", "ontoink", "ontoink", {}, None)
    assert "data-ontoink-graph" in html
    assert "could not read view file" in caplog.text


def test_layout_and_lod_keys_set_the_defaults(caplog):
    reset_counter()
    render_ontoink.docs_dir = str(FIXTURES.parent)
    blob = _graph_blob(render_ontoink("source: fixtures/sample-data.ttl\nlayout: Stratified\nlod: 9\n",
                                      "ontoink", "ontoink", {}, None))
    assert blob["layoutDefault"] == "stratified"
    assert blob["lod_default"] == 6
    blob = _graph_blob(render_ontoink("source: fixtures/sample-data.ttl\nlayout: spiral\n",
                                      "ontoink", "ontoink", {}, None))
    assert "layoutDefault" not in blob
    assert "unknown layout" in caplog.text
