"""An anonymous class expression is drawn as what it says, never as a class named by a blank node.

Reported against OntoBoard's pattern page for BFO 2020's specific dependence and inherence: the
graph showed classes called `nc2958dc181e548f287957730f1da4777b11` and nine more like it, each a
box with no edge at all. They were the domain and range of BFO's relations - for instance
"specifically dependent continuant or (independent continuant and not spatial region)" - which BFO
writes as anonymous classes:

    obo:BFO_0000194 rdfs:domain [ rdf:type owl:Class ;
                                  owl:unionOf ( obo:BFO_0000020
                                                [ owl:intersectionOf ( obo:BFO_0000004
                                                                       [ rdf:type owl:Class ;
                                                                         owl:complementOf obo:BFO_0000006 ] ) ;
                                                  rdf:type owl:Class ] ) ] .

Every subject typed `owl:Class` went into `classes`, blank nodes included, and so became a node
labelled with rdflib's name for the blank node - a new random name on every build. The triple
walk skips every triple that touches a blank node, so the box had no edge, and the metrics and
smells then counted it as an orphan class, a class without a label and a lazy class. Only the
anonymous classes that a restriction or a boolean wrapper on a named class consumed were spared.

Measured over the 322 pattern and example files of OntoBoard's library with ontoink 0.8.0: 132
such nodes in 35 files; and five files whose ontology header is itself a blank node gave the
graph a blank node's name as the ontology's IRI.

An anonymous class expression in a place a reader needs - a property's domain or range, a class's
superclass, equivalent or disjoint class, a restriction's filler - is now one node labelled in
Manchester syntax, named by what it says so that the same expression is one node wherever it is
used, and joined to the named resource by the edge the axiom states. A nested one is part of its
parent's label. Neither ever becomes a class: classes are named.
"""
from __future__ import annotations

import re
import tempfile
from pathlib import Path

from ontoink.ttl_parser import NODE_STYLES, parse_ttl_to_cytoscape

PREFIXES = """\
@prefix : <http://example.org/a#> .
@prefix owl: <http://www.w3.org/2002/07/owl#> .
@prefix rdf: <http://www.w3.org/1999/02/22-rdf-syntax-ns#> .
@prefix rdfs: <http://www.w3.org/2000/01/rdf-schema#> .
@prefix xsd: <http://www.w3.org/2001/XMLSchema#> .
@prefix dcterms: <http://purl.org/dc/terms/> .
"""

# rdflib's names for blank nodes: "n" + a uuid's hex + "b" + a counter from the Turtle parser,
# "N" + a uuid's hex from BNode(); ontoink prefixes some with "bn_" or "_:".
BLANK = re.compile(r"(bn_|_:)?(n[0-9a-f]{32}b[0-9]+|N[0-9a-f]{32})")

CLASSES = """\
:SDC rdf:type owl:Class ; rdfs:label "specifically dependent continuant" .
:IC rdf:type owl:Class ; rdfs:label "independent continuant" .
:SR rdf:type owl:Class ; rdfs:label "spatial region" .
"""

# BFO 2020's own shape: the same expression is the domain of one relation and the range of its
# inverse.
BFO_SHAPE = CLASSES + """\
:specificallyDependsOn rdf:type owl:ObjectProperty ;
    rdfs:label "specifically depends on" ;
    owl:inverseOf :specificallyDependedOnBy ;
    rdfs:domain [ rdf:type owl:Class ;
                  owl:unionOf ( :SDC
                                [ owl:intersectionOf ( :IC
                                                       [ rdf:type owl:Class ; owl:complementOf :SR ] ) ;
                                  rdf:type owl:Class ] ) ] .
:specificallyDependedOnBy rdf:type owl:ObjectProperty ;
    rdfs:label "specifically depended on by" ;
    rdfs:range [ rdf:type owl:Class ;
                 owl:unionOf ( :SDC
                               [ owl:intersectionOf ( :IC
                                                      [ rdf:type owl:Class ; owl:complementOf :SR ] ) ;
                                 rdf:type owl:Class ] ) ] .
"""

THE_EXPRESSION = "specifically dependent continuant or (independent continuant and not spatial region)"


def _parse(ttl: str) -> dict:
    fh = tempfile.NamedTemporaryFile(mode="w", suffix=".ttl", delete=False, encoding="utf-8")
    fh.write(PREFIXES + ttl)
    fh.close()
    try:
        return parse_ttl_to_cytoscape(fh.name)
    finally:
        Path(fh.name).unlink(missing_ok=True)


def _nodes(graph: dict) -> list:
    return [n["data"] for n in graph["nodes"]]


def _expressions(graph: dict) -> list:
    return [n for n in _nodes(graph) if n.get("type") == "Class expression"]


def _edges_to(graph: dict, node_id: str) -> list:
    return [e["data"] for e in graph["edges"] if e["data"]["target"] == node_id]


def _blank_names(value) -> list:
    """Every blank node's name anywhere in a parse result - nodes, edges, metrics, smells."""
    found = []
    if isinstance(value, dict):
        for v in value.values():
            found += _blank_names(v)
    elif isinstance(value, list):
        for v in value:
            found += _blank_names(v)
    elif isinstance(value, str):
        found += [m.group(0) for m in BLANK.finditer(value)]
    return found


# ------------------------------------------------------------------ the report


def test_no_class_is_named_by_a_blank_node():
    graph = _parse(BFO_SHAPE)
    classes = [n["label"] for n in _nodes(graph) if n.get("type") == "Class"]

    assert sorted(classes) == ["independent continuant", "spatial region",
                               "specifically dependent continuant"], classes


def test_no_blank_node_name_reaches_the_page_at_all():
    """Not in a node, an edge, the metrics, the smells or the ontology's metadata."""
    graph = _parse(BFO_SHAPE)
    shown = {k: v for k, v in graph.items() if k not in ("rawTtl", "shapeTtl")}

    assert _blank_names(shown) == []


def test_a_domain_expression_is_one_node_labelled_in_manchester_syntax():
    graph = _parse(BFO_SHAPE)
    expressions = _expressions(graph)

    assert [e["label"] for e in expressions] == [THE_EXPRESSION]


def test_the_same_expression_is_one_node_with_the_domain_and_the_range_edge():
    graph = _parse(BFO_SHAPE)
    (expression,) = _expressions(graph)
    edges = _edges_to(graph, expression["id"])

    assert sorted((e["source"], e["label"]) for e in edges) == [
        ("http://example.org/a#specificallyDependedOnBy", "rdfs:range"),
        ("http://example.org/a#specificallyDependsOn", "rdfs:domain"),
    ]


def test_an_expression_node_is_named_by_what_it_says_the_same_on_every_build():
    """rdflib names blank nodes afresh on every parse; the node's id must not follow it."""
    first = [e["id"] for e in _expressions(_parse(BFO_SHAPE))]
    second = [e["id"] for e in _expressions(_parse(BFO_SHAPE))]

    assert first == second
    assert first and first[0].startswith("expr_")


def test_an_expression_has_a_style_and_no_iri():
    graph = _parse(BFO_SHAPE)
    (expression,) = _expressions(graph)
    shape, colour = NODE_STYLES["Class expression"]

    assert expression["shape"] == shape and expression["color"] == colour
    assert expression["iri"] == ""
    assert expression["anonymous"] is True


# ------------------------------------------------------------- where they sit


def test_a_superclass_complement_points_at_its_expression():
    graph = _parse(CLASSES + """\
:Material rdf:type owl:Class ; rdfs:label "material" ;
    rdfs:subClassOf [ rdf:type owl:Class ; owl:complementOf :SR ] .
""")
    (expression,) = _expressions(graph)

    assert expression["label"] == "not spatial region"
    (edge,) = _edges_to(graph, expression["id"])
    assert edge["source"] == "http://example.org/a#Material"
    assert edge["edgeType"] == "subclass"


def test_a_superclass_union_is_an_expression_not_its_members_below_the_class():
    """C ⊑ A ⊔ B says nothing about A ⊑ C; drawing A and B below C would state it."""
    graph = _parse(CLASSES + """\
:Bearer rdf:type owl:Class ; rdfs:label "bearer" ;
    rdfs:subClassOf [ rdf:type owl:Class ; owl:unionOf ( :IC :SDC ) ] .
""")
    (expression,) = _expressions(graph)
    assert expression["label"] == "independent continuant or specifically dependent continuant"

    bearer = "http://example.org/a#Bearer"
    below_bearer = [e["data"]["source"] for e in graph["edges"]
                    if e["data"]["target"] == bearer and e["data"]["edgeType"] == "subclass"]
    assert below_bearer == []


def test_an_equivalent_union_still_draws_its_named_members_below_the_class():
    """C ≡ A ⊔ B does make A and B subclasses of C, as 0.6.2 draws them."""
    graph = _parse(CLASSES + """\
:Entity rdf:type owl:Class ; rdfs:label "entity" ;
    owl:equivalentClass [ rdf:type owl:Class ; owl:unionOf ( :IC :SDC ) ] .
""")
    entity = "http://example.org/a#Entity"
    below = sorted(e["data"]["source"] for e in graph["edges"]
                   if e["data"]["target"] == entity and e["data"].get("owlBoolean") == "⊔")

    assert below == ["http://example.org/a#IC", "http://example.org/a#SDC"]
    assert _expressions(graph) == []


def test_an_anonymous_member_of_an_equivalent_union_is_an_expression_below_the_class():
    graph = _parse(CLASSES + """\
:Entity rdf:type owl:Class ; rdfs:label "entity" ;
    owl:equivalentClass [ rdf:type owl:Class ;
                          owl:unionOf ( :SDC [ rdf:type owl:Class ; owl:complementOf :SR ] ) ] .
""")
    (expression,) = _expressions(graph)
    assert expression["label"] == "not spatial region"

    (edge,) = [e["data"] for e in graph["edges"] if e["data"]["source"] == expression["id"]]
    assert edge["target"] == "http://example.org/a#Entity"
    assert edge["owlBoolean"] == "⊔"


def test_a_restriction_on_an_expression_points_at_it_not_back_at_the_class():
    """It used to be drawn as a self-loop, which reads as a cardinality restriction."""
    graph = _parse(CLASSES + """\
:hasPart rdf:type owl:ObjectProperty ; rdfs:label "has part" .
:Whole rdf:type owl:Class ; rdfs:label "whole" ;
    rdfs:subClassOf [ rdf:type owl:Restriction ;
                      owl:onProperty :hasPart ;
                      owl:someValuesFrom [ rdf:type owl:Class ; owl:unionOf ( :IC :SDC ) ] ] .
""")
    (expression,) = _expressions(graph)
    assert expression["label"] == "independent continuant or specifically dependent continuant"

    (edge,) = [e["data"] for e in graph["edges"] if e["data"]["edgeType"] == "owl-restriction"]
    assert edge["source"] == "http://example.org/a#Whole"
    assert edge["target"] == expression["id"]
    assert edge["label"] == "∃ has part"


def test_a_disjoint_expression_is_drawn():
    graph = _parse(CLASSES + """\
:SR owl:disjointWith [ rdf:type owl:Class ; owl:unionOf ( :IC :SDC ) ] .
""")
    (expression,) = _expressions(graph)
    (edge,) = _edges_to(graph, expression["id"])

    assert edge["source"] == "http://example.org/a#SR"
    assert edge["label"] == "owl:disjointWith"


# ------------------------------------------------------------- the rendering


def test_restrictions_inside_an_expression_read_as_manchester_syntax():
    graph = _parse(CLASSES + """\
:hasPart rdf:type owl:ObjectProperty ; rdfs:label "has part" .
:locatedIn rdf:type owl:ObjectProperty ; rdfs:label "located in" .
:hasName rdf:type owl:DatatypeProperty ; rdfs:label "has name" .
:p rdf:type owl:ObjectProperty ; rdfs:label "p" ;
   rdfs:domain [ rdf:type owl:Class ;
                 owl:intersectionOf (
                     :IC
                     [ rdf:type owl:Restriction ; owl:onProperty :hasPart ; owl:allValuesFrom :SDC ]
                     [ rdf:type owl:Restriction ; owl:onProperty :locatedIn ; owl:minCardinality "1"^^xsd:nonNegativeInteger ]
                     [ rdf:type owl:Restriction ; owl:onProperty :hasName ;
                       owl:qualifiedCardinality "2"^^xsd:nonNegativeInteger ; owl:onDataRange xsd:string ]
                 ) ] .
""")
    (expression,) = _expressions(graph)

    assert expression["label"] == ("independent continuant and (has part only specifically dependent "
                                   "continuant) and (located in min 1) and (has name exactly 2 xsd:string)")


def test_an_enumeration_reads_as_its_members():
    graph = _parse("""\
:red rdfs:label "red" . :green rdfs:label "green" .
:colour rdf:type owl:ObjectProperty ; rdfs:label "colour" ;
    rdfs:range [ rdf:type owl:Class ; owl:oneOf ( :red :green ) ] .
""")
    (expression,) = _expressions(graph)

    assert expression["label"] == "{red, green}"


def test_an_inverse_property_in_a_restriction_reads_as_inverse():
    graph = _parse(CLASSES + """\
:hasPart rdf:type owl:ObjectProperty ; rdfs:label "has part" .
:p rdf:type owl:ObjectProperty ; rdfs:label "p" ;
   rdfs:range [ rdf:type owl:Restriction ;
                owl:onProperty [ owl:inverseOf :hasPart ] ;
                owl:someValuesFrom :IC ] .
""")
    (expression,) = _expressions(graph)

    assert expression["label"] == "inverse (has part) some independent continuant"


# ------------------------------------------------------- what reads them after


def test_metrics_and_smells_count_no_expression_as_a_class():
    graph = _parse(BFO_SHAPE)
    (expression,) = _expressions(graph)
    metrics = graph["metrics"]

    for key in ("orphanClasses", "missingLabels", "shaclUncoveredClasses"):
        assert expression["id"] not in metrics.get(key, []), key
    assert metrics["classCount"] == 3
    for smell in graph.get("smells", []):
        assert expression["id"] not in smell.get("entities", []), smell["id"]


def test_an_anonymous_ontology_header_has_no_iri_but_keeps_its_title():
    graph = _parse("""\
[ rdf:type owl:Ontology ;
  dcterms:title "Specific Dependence And Inherence" ] .
""" + CLASSES)
    meta = graph["ontologyMetadata"]

    assert meta["iri"] == ""
    assert meta["title"] == "Specific Dependence And Inherence"


def test_a_smell_about_an_anonymous_ontology_names_it_by_its_title():
    """OntoBoard's smarthome pattern: "No License Declared", for an ontology called
    `nfa728e3d52f74adb9e1878b61a225cfdb1`."""
    graph = _parse("""\
[ rdf:type owl:Ontology ; dcterms:title "Smart home" ] .
""" + CLASSES)
    (smell,) = [s for s in graph["smells"] if s["id"] == "no-license"]

    assert smell["entities"] == [{"iri": "", "label": "Smart home"}]
