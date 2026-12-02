"""A layout reads the size a node is drawn at, also for a node that was hidden a moment before.

A label-sized node's size is its label's, which Cytoscape measures when it renders the node - and it
does not render a hidden one. A node a Stratified fold or a Show setting had hidden kept a size of 1 x 1
until it was drawn again, so a layout run as it came back placed it as a point: drawn, it covered its
neighbours. Measured in a browser on OntoBoard's BFO pattern: Dagre after Stratified overlapped 28 pairs
of nodes, and a Stratified setting changed overlapped up to 10, where a fresh page overlapped none.

Every layout now measures the labels after it unfolds and before it reads a size.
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


def test_the_other_layouts_measure_labels_before_they_run(source):
    body = extract_function(source, "_runLayout")
    unfold = body.index("_clearFolds(cy);")

    assert unfold < body.index("_measureLabels(cy);", unfold) < body.index("cy.layout(lo)")


def test_stratified_measures_labels_before_it_reads_a_size(source):
    body = extract_function(source, "_runStratified")
    unfold = body.index("_clearFolds(cy);")

    assert unfold < body.index("_measureLabels(cy);", unfold) < body.index("_sbArrange(")


def test_measuring_asks_cytoscape_for_fresh_sizes_not_cached_ones(source):
    # recalculateRenderedStyle(useCache): with true, Cytoscape keeps a hidden node's stale size.
    script = (extract_function(source, "_measureLabels") + """
var asked = [];
var nodes = { length: 2, recalculateRenderedStyle: function (useCache) { asked.push(useCache); } };
_measureLabels({ nodes: function () { return nodes; } });
_measureLabels({ nodes: function () { return { length: 0 }; } });
console.log(JSON.stringify(asked));
""")
    proc = run_node(script)
    assert proc.returncode == 0, proc.stderr
    assert json.loads(proc.stdout) == [False]
