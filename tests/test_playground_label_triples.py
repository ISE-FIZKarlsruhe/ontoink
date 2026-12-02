"""The playground and Update graph draw a label once, as the Python builder does (#10).

0.8.1 stopped the Python builder drawing a node's `rdfs:label` as a literal beside the node: the
label is the node's name, and the triple is not drawn again. The playground and the editor's
*Update graph* build their graphs in the browser, from ontoink.js, and went on drawing the label
triple - in the playground's own example "Alice", "Bob" and "Acme Corp" each still appeared
twice. Both now draw what the Python builder draws.

`_playgroundGraph` builds the playground's graph - TTL in, nodes and edges out - so it runs here
under Node. `updateGraph` runs with stand-ins for the page it redraws.
"""
from __future__ import annotations

import json
import shutil

import pytest

from .js_engine import ONTOINK_JS, extract_function, run_node

pytestmark = pytest.mark.skipif(shutil.which("node") is None, reason="Node.js is not installed")

#: The playground's own example (demo/docs/playground.md).
EXAMPLE = """@prefix ex:   <http://example.org/> .
@prefix rdfs: <http://www.w3.org/2000/01/rdf-schema#> .
@prefix owl:  <http://www.w3.org/2002/07/owl#> .

ex:Person a owl:Class .
ex:Organization a owl:Class .
ex:worksFor a owl:ObjectProperty .

ex:alice a ex:Person ;
    rdfs:label "Alice" ;
    ex:worksFor ex:acme .

ex:bob a ex:Person ;
    rdfs:label "Bob" ;
    ex:worksFor ex:acme .

ex:acme a ex:Organization ;
    rdfs:label "Acme Corp" .
"""

LABEL = "http://www.w3.org/2000/01/rdf-schema#label"

#: What both builders call, lifted whole from ontoink.js.
HELPERS = ["tokenizeG", "parseTtlGraph", "collapseOwlRestrictions", "pushRestrictionEdges",
           "detectSource", "nsPrefix", "uriLabel", "litVal", "hashStr"]


@pytest.fixture(scope="module")
def source() -> str:
    return ONTOINK_JS.read_text(encoding="utf-8")


def _line(source: str, start: str) -> str:
    """A declaration of ontoink.js that is one line, whole."""
    at = source.index(start)
    return source[at:source.index("\n", at)]


def _prelude(source: str) -> str:
    return "\n".join([
        _line(source, "var OC="),
        _line(source, "var OWL_CLASS_IRI ="),
        _line(source, "var IMPLICIT_TOPS ="),
        _line(source, '["http://www.w3.org/2002/07/owl#Thing"'),
    ] + [extract_function(source, name) for name in HELPERS])


def _run(script: str):
    proc = run_node(script)
    assert proc.returncode == 0, proc.stderr
    return json.loads(proc.stdout)


def playground_graph(source: str, ttl: str) -> dict:
    return _run(_prelude(source) + "\n" + extract_function(source, "_playgroundGraph")
                + "\nconsole.log(JSON.stringify(_playgroundGraph(" + json.dumps(ttl) + ", '')));")


def updated_graph(source: str, ttl: str, show_label_triples: bool = False) -> list:
    """What Update graph puts on the diagram, read off the stand-in it adds it to."""
    page = {"shacl": []}
    if show_label_triples:
        page["showLabelTriples"] = True
    stand_ins = "\n".join([
        "var TTL = " + json.dumps(ttl) + ";",
        "var added = null;",
        "var instances = { g: { data: " + json.dumps(page) + ", cy: {",
        "  elements: function () { return { remove: function () {} }; },",
        "  add: function (els) { added = els; },",
        "  layout: function () { return { run: function () {} }; } } } };",
        "var document = { getElementById: function () { return {}; } };",
        "function getEditorValue() { return TTL; }",
        "function buildLegendOverlay() {}",
        "function buildNsOverlay() {}",
    ])
    return _run(_prelude(source) + "\n" + stand_ins + "\n" + extract_function(source, "updateGraph")
                + "\nupdateGraph('g');\nconsole.log(JSON.stringify(added));")


def _nodes(elements):
    # A node's data names its ontology as "source" too; only an edge has a target.
    return [e["data"] for e in elements if "target" not in e["data"]]


def _edges(elements):
    return [e["data"] for e in elements if "target" in e["data"]]


def test_the_playground_builds_its_graph_with_playground_graph(source):
    assert "_playgroundGraph(ttl, shapeTtl)" in extract_function(source, "playground")


def test_the_playgrounds_example_names_each_node_once(source):
    data = playground_graph(source, EXAMPLE)
    nodes = _nodes(data["nodes"])

    assert sorted(n["label"] for n in nodes if n["type"] == "Individual") == [
        "Acme Corp", "Alice", "Bob"]
    assert [n["label"] for n in nodes if n["type"] == "Literal"] == []
    assert [e for e in _edges(data["edges"]) if e["iri"] == LABEL] == []


def test_other_literals_are_still_drawn(source):
    data = playground_graph(source, EXAMPLE + 'ex:alice rdfs:comment "A person" .\n')

    assert [n["label"] for n in _nodes(data["nodes"]) if n["type"] == "Literal"] == ["A person"]


def test_a_resource_with_only_a_label_keeps_its_node(source):
    data = playground_graph(source, EXAMPLE + 'ex:lonely rdfs:label "Lonely" .\n')

    assert "Lonely" in [n["label"] for n in _nodes(data["nodes"])]


def test_update_graph_keeps_a_pages_choice_to_draw_the_label_triples(source):
    # `predicates: {show_label_triples: true}` on a fence: the Python builder draws them, and so
    # does the editor's Update graph on that page.
    elements = updated_graph(source, EXAMPLE, show_label_triples=True)

    assert sorted(n["label"] for n in _nodes(elements) if n["type"] == "Literal") == [
        "Acme Corp", "Alice", "Bob"]


def test_update_graph_names_each_node_once(source):
    elements = updated_graph(source, EXAMPLE)
    nodes = _nodes(elements)

    assert sorted(n["label"] for n in nodes if n["type"] == "Individual") == [
        "Acme Corp", "Alice", "Bob"]
    assert [n["label"] for n in nodes if n["type"] == "Literal"] == []
    assert [e for e in _edges(elements) if e["iri"] == LABEL] == []
