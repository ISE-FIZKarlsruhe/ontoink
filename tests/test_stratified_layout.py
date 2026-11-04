"""The Stratified Blocks layout core (`_sbLayout` in ontoink.js), run under Node.

`_sbLayout` is pure — node boxes and relations in, centre positions out — so
it is lifted out of the browser bundle the same way the shape-induction engine
is (see js_engine.py) and checked against the properties the layout promises:
nothing overlaps, parents sit above their children, the T-Box band sits above
the A-Box band, the drawing fits a viewport-shaped box instead of growing into
one endless row (GitHub issue #7), the result is deterministic, and subtrees
fold into tiles when the screen cannot show them readably.
"""

from __future__ import annotations

import json
import random
import shutil

import pytest

from .js_engine import ONTOINK_JS, extract_function, run_node

pytestmark = pytest.mark.skipif(shutil.which("node") is None, reason="Node.js is not installed")


@pytest.fixture(scope="module")
def engine() -> str:
    return extract_function(ONTOINK_JS.read_text(encoding="utf-8"), "_sbLayout")


def layout(engine: str, graph: dict, opts: dict | None = None) -> dict:
    script = (
        engine
        + "\nconst fs = require('fs');"
        + "\nconst arg = JSON.parse(fs.readFileSync(process.argv[2], 'utf8'));"
        + "\nconsole.log(JSON.stringify(_sbLayout(arg.graph, arg.opts)));"
    )
    import os
    import tempfile

    fd, path = tempfile.mkstemp(suffix=".json")
    with os.fdopen(fd, "w", encoding="utf-8") as fh:
        json.dump({"graph": graph, "opts": opts or {}}, fh)
    try:
        proc = run_node(script, path)
    finally:
        os.unlink(path)
    assert proc.returncode == 0, proc.stderr
    return json.loads(proc.stdout)


# ── fixtures ──────────────────────────────────────────────────────────────


def tadirah_like() -> dict:
    """A SKOS-shaped graph: two classes, 7 top concepts, 36 middle, 123 leaves.

    Same depth histogram as TaDiRAH (7 / 36 / 123), which is what makes a
    layered layout 123 nodes wide.
    """
    nodes = [
        {"id": "C", "w": 110, "h": 30, "band": "T", "label": "skos:Concept"},
        {"id": "S", "w": 150, "h": 30, "band": "T", "label": "skos:ConceptScheme"},
        {"id": "scheme", "w": 90, "h": 30, "band": "A", "label": "scheme"},
    ]
    hier, types, links = [], [["scheme", "S"]], []
    mids_per_top = [5, 6, 5, 5, 5, 5, 5]
    leaf_count = 0
    for t in range(7):
        top = f"top{t}"
        nodes.append({"id": top, "w": 100, "h": 30, "band": "A", "label": top})
        types.append([top, "C"])
        links.append([top, "scheme"])
        for m in range(mids_per_top[t]):
            mid = f"{top}_m{m}"
            nodes.append({"id": mid, "w": 120, "h": 30, "band": "A", "label": mid})
            hier.append([mid, top])
            types.append([mid, "C"])
            n_leaves = 4 if leaf_count + 4 <= 123 else max(0, 123 - leaf_count)
            for k in range(n_leaves):
                leaf = f"{mid}_l{k}"
                nodes.append({"id": leaf, "w": 130, "h": 30, "band": "A", "label": leaf})
                hier.append([leaf, mid])
                types.append([leaf, "C"])
                leaf_count += 1
    return {"nodes": nodes, "hier": hier, "types": types, "links": links}


def boxes(graph: dict, result: dict) -> dict:
    size = {n["id"]: (n["w"], n["h"]) for n in graph["nodes"]}
    out = {}
    for nid, p in result["positions"].items():
        w, h = size[nid]
        out[nid] = (p["x"] - w / 2, p["y"] - h / 2, p["x"] + w / 2, p["y"] + h / 2)
    return out


def overlaps(bx: dict) -> list:
    items = sorted(bx.items(), key=lambda kv: kv[1][0])
    bad = []
    for i, (a, A) in enumerate(items):
        for b, B in items[i + 1:]:
            if B[0] >= A[2]:
                break
            if A[0] < B[2] and B[0] < A[2] and A[1] < B[3] and B[1] < A[3]:
                bad.append((a, b))
    return bad


# ── tests ─────────────────────────────────────────────────────────────────


def test_wide_shallow_hierarchy_fits_a_screen_without_overlap(engine):
    g = tadirah_like()
    r = layout(engine, g, {"viewport": {"w": 1600, "h": 900}})
    assert set(r["positions"]) == {n["id"] for n in g["nodes"]}
    bx = boxes(g, r)
    assert overlaps(bx) == []
    aspect = r["width"] / r["height"]
    assert 0.9 <= aspect <= 3.2, aspect
    # One layered row of the 123 leaves alone would be ~123 * 144 px wide.
    assert r["width"] < 123 * 144 / 4
    assert r["scale"] > 0.5


def test_parents_sit_above_children_and_tbox_above_abox(engine):
    g = tadirah_like()
    r = layout(engine, g, {"viewport": {"w": 1600, "h": 900}})
    pos = r["positions"]
    for child, parent in g["hier"]:
        assert pos[child]["y"] > pos[parent]["y"], (child, parent)
    bx = boxes(g, r)
    tbottom = max(bx[i][3] for i in ("C", "S"))
    atop = min(b[1] for i, b in bx.items() if i not in ("C", "S"))
    assert tbottom < atop


def test_deterministic_and_independent_of_input_order(engine):
    g = tadirah_like()
    a = layout(engine, g, {"viewport": {"w": 1600, "h": 900}})
    shuffled = dict(g)
    shuffled["nodes"] = g["nodes"][:]
    random.Random(7).shuffle(shuffled["nodes"])
    shuffled["hier"] = g["hier"][::-1]
    b = layout(engine, shuffled, {"viewport": {"w": 1600, "h": 900}})
    assert a["positions"] == b["positions"]


def test_cycles_and_dangling_relations_do_not_break_it(engine):
    g = {
        "nodes": [
            {"id": "a", "w": 50, "h": 20, "band": "T"},
            {"id": "b", "w": 50, "h": 20, "band": "T"},
            {"id": "c", "w": 50, "h": 20, "band": "T"},
        ],
        "hier": [["a", "b"], ["b", "c"], ["c", "a"], ["a", "missing"], ["a", "a"]],
        "types": [["x", "a"]],
        "links": [["a", "nowhere"]],
    }
    r = layout(engine, g)
    assert set(r["positions"]) == {"a", "b", "c"}
    assert overlaps(boxes(g, r)) == []


def test_instance_block_sits_under_its_most_specific_class(engine):
    nodes = [
        {"id": "Agent", "w": 80, "h": 24, "band": "T"},
        {"id": "Person", "w": 80, "h": 24, "band": "T"},
        {"id": "Researcher", "w": 100, "h": 24, "band": "T"},
        {"id": "Project", "w": 80, "h": 24, "band": "T"},
        {"id": "Dataset", "w": 80, "h": 24, "band": "T"},
        {"id": "alice", "w": 60, "h": 24, "band": "A"},
        {"id": "p1", "w": 60, "h": 24, "band": "A"},
    ] + [{"id": f"d{i}", "w": 60, "h": 24, "band": "A"} for i in range(12)]
    g = {
        "nodes": nodes,
        "hier": [["Person", "Agent"], ["Researcher", "Person"]],
        "types": [["alice", "Person"], ["alice", "Researcher"], ["p1", "Project"]]
        + [[f"d{i}", "Dataset"] for i in range(12)],
        "links": [["alice", "p1"]],
    }
    r = layout(engine, g, {"viewport": {"w": 1200, "h": 800}})
    pos = r["positions"]
    assert abs(pos["alice"]["x"] - pos["Researcher"]["x"]) < 1
    assert overlaps(boxes(g, r)) == []
    # Dataset's 12 instances form a compact block, not a 12-wide row.
    ds = [pos[f"d{i}"] for i in range(12)]
    assert len({round(p["y"]) for p in ds}) >= 2


def test_untyped_satellites_hang_under_their_neighbour(engine):
    g = tadirah_like()
    g["nodes"].append({"id": "legacy", "w": 140, "h": 30, "band": "A", "label": "zz-legacy"})
    g["links"].append(["legacy", "top3_m1"])
    r = layout(engine, g, {"viewport": {"w": 1600, "h": 900}})
    pos = r["positions"]
    assert pos["legacy"]["y"] > pos["top3_m1"]["y"]
    assert abs(pos["legacy"]["x"] - pos["top3_m1"]["x"]) < 400
    assert overlaps(boxes(g, r)) == []


def test_unreadable_subtrees_fold_into_tiles(engine):
    g = tadirah_like()
    r = layout(engine, g, {"viewport": {"w": 600, "h": 400}, "minScale": 0.9})
    assert r["folded"], "a 600x400 screen cannot show 170 readable boxes"
    hidden = set(r["hidden"])
    assert hidden and not (hidden & set(r["positions"]))
    shown = len(r["positions"])
    tiled = sum(sum(t.values()) for t in r["tiles"].values())
    assert shown + tiled == len(g["nodes"])
    assert r["scale"] >= 0.9 or len(r["positions"]) <= 10
    # folding is breadth-first: the top concepts are never hidden
    for t in range(7):
        assert f"top{t}" in r["positions"]


def test_user_unfold_wins_over_the_budget(engine):
    g = tadirah_like()
    first = layout(engine, g, {"viewport": {"w": 600, "h": 400}, "minScale": 0.9})
    target = sorted(first["folded"])[0]
    again = layout(engine, g, {"viewport": {"w": 600, "h": 400}, "minScale": 0.9, "unfolded": [target]})
    assert target not in again["folded"]
    kids = [c for c, p in g["hier"] if p == target]
    assert kids and all(k in again["positions"] for k in kids)


def test_count_mode_hides_instances_behind_their_class(engine):
    g = tadirah_like()
    r = layout(engine, g, {"instances": "count"})
    assert set(r["positions"]) == {"C", "S"}
    assert r["tiles"]["C"]["instances"] == len(g["nodes"]) - 3
    assert r["tiles"]["S"]["instances"] == 1


def test_fixed_row_width_is_respected(engine):
    g = tadirah_like()
    r = layout(engine, g, {"rowWidth": 900})
    assert r["rowWidth"] == 900
    assert overlaps(boxes(g, r)) == []


def test_empty_graph(engine):
    r = layout(engine, {"nodes": []})
    assert r["positions"] == {} and r["hidden"] == []


def with_literals(graph: dict, per_node: int = 40) -> dict:
    """Hang `per_node` literal values off every middle concept, like TaDiRAH's
    dc:contributor / prefLabel / definition values (one node per value)."""
    g = {k: list(v) for k, v in graph.items()}
    for n in list(graph["nodes"]):
        if "_m" in n["id"] and "_l" not in n["id"]:
            for i in range(per_node):
                lit = f"{n['id']}#v{i}"
                g["nodes"].append({"id": lit, "w": 90, "h": 24, "band": "A", "label": lit, "kind": "literal"})
                g["links"].append([n["id"], lit])
    return g


def test_literal_values_fold_before_structure(engine):
    g = with_literals(tadirah_like())
    r = layout(engine, g, {"viewport": {"w": 1600, "h": 900}, "minScale": 0.75})
    # 36 middle concepts x 40 values cannot all be shown readably, but the
    # values must not stop the hierarchy itself from opening.
    for t in range(7):
        assert f"top{t}" in r["positions"]
    assert sum(1 for k in r["positions"] if "_m" in k and "_l" not in k and "#" not in k) >= 20
    values = sum(t["values"] for t in r["tiles"].values())
    assert values > 0 and set(r["satFolded"]) <= set(r["folded"])
    shown = len(r["positions"])
    assert shown + sum(sum(t.values()) for t in r["tiles"].values()) == len(g["nodes"])
    assert r["scale"] >= 0.75


def test_satellite_fold_is_reproducible_in_a_second_pass(engine):
    g = with_literals(tadirah_like())
    first = layout(engine, g, {"viewport": {"w": 1600, "h": 900}, "minScale": 0.75})
    again = layout(engine, g, {"viewport": {"w": 1600, "h": 900}, "folded": first["fullyFolded"],
                               "satFolded": first["satFolded"], "rowWidth": first["rowWidth"]})
    assert again["folded"] == first["folded"]
    assert set(again["positions"]) == set(first["positions"])


def test_count_mode_still_folds_unreadable_classes(engine):
    nodes, hier = [], []
    for t in range(6):
        nodes.append({"id": f"T{t}", "w": 120, "h": 30, "band": "T"})
        for m in range(6):
            nodes.append({"id": f"T{t}_{m}", "w": 120, "h": 30, "band": "T"})
            hier.append([f"T{t}_{m}", f"T{t}"])
            for k in range(4):
                nodes.append({"id": f"T{t}_{m}_{k}", "w": 120, "h": 30, "band": "T"})
                hier.append([f"T{t}_{m}_{k}", f"T{t}_{m}"])
    inst = [{"id": f"i{i}", "w": 60, "h": 20, "band": "A"} for i in range(300)]
    types = [[f"i{i}", f"T{i % 6}_{i % 6}_{i % 4}"] for i in range(300)]
    g = {"nodes": nodes + inst, "hier": hier, "types": types, "links": []}
    r = layout(engine, g, {"viewport": {"w": 900, "h": 600}, "minScale": 0.8, "instances": "count"})
    assert r["folded"], "186 classes do not fit 900x600 at 80%"
    assert r["scale"] >= 0.8
    assert not any(k.startswith("i") for k in r["positions"])


def test_opening_a_tile_reveals_one_level(engine):
    g = tadirah_like()
    # everything folded under the class, then the reader opens top2 only
    r = layout(engine, g, {"folded": ["C"]})
    assert r["folded"] == ["C"]
    r = layout(engine, g, {"folded": [], "unfolded": ["C", "top2"], "stepOpen": ["C", "top2"]})
    mids = [c for c, p in g["hier"] if p == "top2"]
    assert all(m in r["positions"] for m in mids)
    # the middle concepts arrive folded, their leaves hidden
    assert set(mids) <= set(r["folded"])
    assert not any("_l" in k for k in r["positions"])
    # the other top concepts arrive folded too (one level, not the subtree)
    assert "top3" in r["positions"] and "top3" in r["folded"]


def test_opening_a_tile_keeps_its_place_among_siblings(engine):
    kids = list("ABCDE")
    nodes = [{"id": "P", "w": 80, "h": 24, "band": "T"}]
    hier = []
    for k in kids:
        nodes.append({"id": k, "w": 80, "h": 24, "band": "T"})
        hier.append([k, "P"])
        for i in range(3):
            nodes.append({"id": f"{k}{i}", "w": 60, "h": 24, "band": "T"})
            hier.append([f"{k}{i}", k])
    g = {"nodes": nodes, "hier": hier}
    closed = layout(engine, g, {"folded": kids, "rowWidth": 5000})
    opened = layout(engine, g, {"folded": [k for k in kids if k != "C"], "unfolded": ["C"], "rowWidth": 5000})
    order = lambda r: sorted(kids, key=lambda k: r["positions"][k]["x"])
    assert order(closed) == kids and order(opened) == kids
    assert all(f"C{i}" in opened["positions"] for i in range(3))
