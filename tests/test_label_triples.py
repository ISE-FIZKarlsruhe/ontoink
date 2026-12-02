"""A label is drawn once: as its node's name, not again as a literal hanging off the node.

Issue #10: in the playground's example, `ex:alice`, `ex:bob` and `ex:acme` are shown by their
`rdfs:label`s - "Alice", "Bob", "Acme Corp" - and each label was drawn a second time, as a literal
node joined to its own node by an `rdfs:label` edge. "Showing the triple for the RDFS label is
uninformative and only makes more clutter. I would suggest hiding these triples by default."

The node already carries the label, so the triple is not drawn. Every label stays on the node, in
its data, the other languages included. A fence that wants the triples back says
`predicates: {show_label_triples: true}`; one that folds labels into badges still does.
"""
from __future__ import annotations

import tempfile
from pathlib import Path

from ontoink.ttl_parser import parse_ttl_to_cytoscape

# The playground's own example (demo/docs/playground.md).
PLAYGROUND = """\
@prefix ex:   <http://example.org/> .
@prefix rdfs: <http://www.w3.org/2000/01/rdf-schema#> .
@prefix owl:  <http://www.w3.org/2002/07/owl#> .

ex:Person a owl:Class ; rdfs:label "Person" .
ex:Organization a owl:Class ; rdfs:label "Organization" .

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


def _parse(ttl: str, policy: dict | None = None) -> dict:
    fh = tempfile.NamedTemporaryFile(mode="w", suffix=".ttl", delete=False, encoding="utf-8")
    fh.write(ttl)
    fh.close()
    try:
        return parse_ttl_to_cytoscape(fh.name, policy=policy)
    finally:
        Path(fh.name).unlink(missing_ok=True)


def _literals(graph: dict) -> list:
    return sorted(n["data"]["label"] for n in graph["nodes"] if n["data"]["type"] == "Literal")


def _label_edges(graph: dict) -> list:
    return [e["data"] for e in graph["edges"] if e["data"].get("iri") == LABEL]


def _node(graph: dict, iri: str) -> dict:
    return next(n["data"] for n in graph["nodes"] if n["data"].get("iri") == iri)


def test_the_playground_draws_no_label_twice():
    graph = _parse(PLAYGROUND)

    assert _literals(graph) == []
    assert _label_edges(graph) == []


def test_each_node_still_shows_its_label():
    graph = _parse(PLAYGROUND)

    assert _node(graph, "http://example.org/alice")["label"] == "Alice"
    assert _node(graph, "http://example.org/acme")["label"] == "Acme Corp"


def test_every_label_stays_on_the_node_with_its_language():
    graph = _parse("""\
@prefix ex: <http://example.org/> .
@prefix rdfs: <http://www.w3.org/2000/01/rdf-schema#> .
ex:alice a ex:Person ; rdfs:label "Alice"@en , "Alicia"@es .
""")
    alice = _node(graph, "http://example.org/alice")

    assert sorted((l["value"], l["lang"]) for l in alice["labels"]) == [("Alice", "en"), ("Alicia", "es")]
    assert _literals(graph) == []


def test_other_literals_are_still_drawn():
    graph = _parse(PLAYGROUND.replace('rdfs:label "Alice" ;', 'rdfs:label "Alice" ; ex:age 30 ;'))

    assert _literals(graph) == ["30"]


def test_a_fence_can_ask_for_the_label_triples():
    graph = _parse(PLAYGROUND, policy={"predicates": {"show_label_triples": True}})

    assert "Alice" in _literals(graph)
    assert len(_label_edges(graph)) == 5


def test_a_fences_choice_reaches_the_page():
    # The editor's Update graph builds in the browser: it reads the choice off the page.
    assert _parse(PLAYGROUND, policy={"predicates": {"show_label_triples": True}})[
        "showLabelTriples"] is True
    assert "showLabelTriples" not in _parse(PLAYGROUND), "the default output is unchanged"


def test_a_fence_that_folds_labels_into_badges_still_does():
    graph = _parse(PLAYGROUND, policy={"predicates": {"fold_into_badge": ["rdfs:label"]}})
    badge = graph["node_badges"]["http://example.org/alice"]

    assert [a["value"] for a in badge["annotations"]] == ["Alice"]
    assert _literals(graph) == []
