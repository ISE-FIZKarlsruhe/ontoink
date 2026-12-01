"""OWL's own vocabulary is not drawn as the ontology's classes or individuals.

Measured over the 322 pattern and example files of OntoBoard's library with ontoink 0.8.0, 95
files drew a term of OWL or RDF Schema as if the ontology had it:

- a property characteristic as a class, with an `rdf:type` edge from each property that has it:
  owl:FunctionalProperty in 28 files, owl:TransitiveProperty in 28, owl:SymmetricProperty,
  owl:InverseFunctionalProperty, owl:ReflexiveProperty, owl:IrreflexiveProperty and
  owl:AsymmetricProperty in the rest;
- owl:AllDisjointClasses (6 files), owl:Axiom (4) and owl:AllDifferent (1) as classes with no edge
  at all - the type of a blank node that the triple walk skips, while step 1 still took every
  `rdf:type` object for a class;
- rdfs:Datatype as a class, from `xsd:dateTime rdf:type rdfs:Datatype` (9 files);
- owl:Thing as an individual (9 files), rdfs:Literal and owl:real as individuals, an annotation
  property such as owl:versionInfo or rdfs:label as an individual.

Such a type describes the resource - "this property is transitive", "these classes are disjoint" -
and is no class of the ontology. A property's characteristics now ride on the property, as
WebVOWL writes them: "part of (transitive)"; the others are not drawn. A datatype is drawn as a
datatype, an annotation property as an annotation property, owl:Thing as a class.
"""
from __future__ import annotations

import tempfile
from pathlib import Path

from ontoink.ttl_parser import NODE_STYLES, parse_ttl_to_cytoscape

PREFIXES = """\
@prefix : <http://example.org/v#> .
@prefix owl: <http://www.w3.org/2002/07/owl#> .
@prefix rdf: <http://www.w3.org/1999/02/22-rdf-syntax-ns#> .
@prefix rdfs: <http://www.w3.org/2000/01/rdf-schema#> .
@prefix xsd: <http://www.w3.org/2001/XMLSchema#> .
"""

OWL = "http://www.w3.org/2002/07/owl#"
RDFS = "http://www.w3.org/2000/01/rdf-schema#"

CLASSES = """\
:A rdf:type owl:Class ; rdfs:label "A" .
:B rdf:type owl:Class ; rdfs:label "B" .
"""


def _parse(ttl: str) -> dict:
    fh = tempfile.NamedTemporaryFile(mode="w", suffix=".ttl", delete=False, encoding="utf-8")
    fh.write(PREFIXES + ttl)
    fh.close()
    try:
        return parse_ttl_to_cytoscape(fh.name)
    finally:
        Path(fh.name).unlink(missing_ok=True)


def _by_iri(graph: dict) -> dict:
    return {n["data"]["iri"]: n["data"] for n in graph["nodes"] if n["data"].get("iri")}


def _vocabulary_nodes(graph: dict) -> list:
    return sorted(i for i in _by_iri(graph) if i.startswith((OWL, RDFS)))


# ------------------------------------------------------- OWL's machinery, not drawn


def test_disjoint_classes_axiom_draws_no_owl_class():
    graph = _parse(CLASSES + """\
[ rdf:type owl:AllDisjointClasses ; owl:members ( :A :B ) ] .
""")

    assert _vocabulary_nodes(graph) == []
    assert graph["metrics"]["classCount"] == 2


def test_an_annotated_axiom_draws_no_owl_axiom():
    graph = _parse(CLASSES + """\
:A rdfs:subClassOf :B .
[ rdf:type owl:Axiom ; owl:annotatedSource :A ; owl:annotatedProperty rdfs:subClassOf ;
  owl:annotatedTarget :B ; rdfs:comment "why" ] .
""")

    assert _vocabulary_nodes(graph) == []


def test_all_different_draws_nothing_of_owl():
    graph = _parse(CLASSES + """\
:a rdf:type :A ; rdfs:label "a" .
:b rdf:type :A ; rdfs:label "b" .
[ rdf:type owl:AllDifferent ; owl:distinctMembers ( :a :b ) ] .
""")

    assert _vocabulary_nodes(graph) == []


def test_a_datatype_declaration_draws_no_rdfs_datatype():
    graph = _parse(CLASSES + """\
xsd:dateTime rdf:type rdfs:Datatype .
:at rdf:type owl:DatatypeProperty ; rdfs:label "at" ; rdfs:domain :A ; rdfs:range xsd:dateTime .
""")

    assert _vocabulary_nodes(graph) == []


# ------------------------------------------------- characteristics on the property


def test_a_characteristic_is_on_the_property_not_a_class():
    graph = _parse(CLASSES + """\
:partOf rdf:type owl:ObjectProperty , owl:TransitiveProperty ;
        rdfs:label "part of" ; rdfs:domain :A ; rdfs:range :A .
""")
    nodes = _by_iri(graph)
    part_of = nodes["http://example.org/v#partOf"]

    assert _vocabulary_nodes(graph) == []
    assert part_of["type"] == "ObjectProperty"
    assert part_of["label"] == "part of (transitive)"
    assert part_of["characteristics"] == ["transitive"]
    assert not [e for e in graph["edges"] if e["data"]["edgeType"] == "rdf-type"]


def test_several_characteristics_read_in_protege_s_order():
    graph = _parse(CLASSES + """\
:hasId rdf:type owl:ObjectProperty , owl:InverseFunctionalProperty , owl:FunctionalProperty ,
               owl:IrreflexiveProperty ;
       rdfs:label "has id" ; rdfs:domain :A .
""")
    has_id = _by_iri(graph)["http://example.org/v#hasId"]

    assert has_id["characteristics"] == ["functional", "inverse functional", "irreflexive"]
    assert has_id["label"] == "has id (functional, inverse functional, irreflexive)"


def test_a_restriction_on_a_transitive_property_keeps_its_plain_label():
    """The edge names the property; the characteristic belongs to the property's own node."""
    graph = _parse(CLASSES + """\
:partOf rdf:type owl:ObjectProperty , owl:TransitiveProperty ; rdfs:label "part of" .
:A rdfs:subClassOf [ rdf:type owl:Restriction ; owl:onProperty :partOf ; owl:someValuesFrom :B ] .
""")
    (edge,) = [e["data"] for e in graph["edges"] if e["data"]["edgeType"] == "owl-restriction"]

    assert edge["label"] == "∃ part of"


# ------------------------------------------------------- the right kind of node


def test_owl_thing_as_a_superclass_or_a_range_is_a_class():
    graph = _parse(CLASSES + """\
:A rdfs:subClassOf owl:Thing .
:knows rdf:type owl:ObjectProperty ; rdfs:label "knows" ; rdfs:range owl:Thing .
""")
    thing = _by_iri(graph)[OWL + "Thing"]

    assert thing["type"] == "Class"


def test_a_datatype_is_a_datatype():
    graph = _parse(CLASSES + """\
:name rdf:type owl:DatatypeProperty ; rdfs:label "name" ; rdfs:range rdfs:Literal .
:amount rdf:type owl:DatatypeProperty ; rdfs:label "amount" ; rdfs:range owl:real .
:at rdf:type owl:DatatypeProperty ; rdfs:label "at" ; rdfs:range xsd:dateTime .
""")
    nodes = _by_iri(graph)

    for iri in (RDFS + "Literal", OWL + "real", "http://www.w3.org/2001/XMLSchema#dateTime"):
        assert nodes[iri]["type"] == "Datatype", iri


def test_an_annotation_property_s_own_description_is_not_drawn():
    """The earlier report: 'it also shows all the individuals that are type of annotation
    properties, which we don't want'. A file that declares the annotation properties it uses -
    with a label, a definition - drew each as an individual: 1,047 nodes over OntoBoard's
    library. They describe the vocabulary of the annotations, not the ontology, and are not
    drawn, as WebVOWL and Protégé's graph views do not draw them."""
    graph = _parse(CLASSES + """\
:editorNote rdf:type owl:AnnotationProperty ; rdfs:label "editor note" ;
            rdfs:comment "A note for the editors." .
owl:versionInfo rdfs:label "version info" .
owl:versionInfo rdf:type owl:AnnotationProperty .
""")
    nodes = _by_iri(graph)

    assert "http://example.org/v#editorNote" not in nodes
    assert OWL + "versionInfo" not in nodes
    assert not [n for n in nodes.values() if n["type"] == "Individual"]
    assert sorted(n["label"] for n in nodes.values()) == ["A", "B"]


def test_built_in_annotation_properties_need_no_declaration():
    """OWL 2 makes rdfs:label, rdfs:comment, owl:versionInfo and the rest annotation properties
    whether a file declares them or not; two of OntoBoard's patterns describe them undeclared."""
    graph = _parse(CLASSES + """\
owl:versionInfo rdfs:label "version info" .
rdfs:comment rdfs:label "comment" .
""")
    nodes = _by_iri(graph)

    assert OWL + "versionInfo" not in nodes
    assert RDFS + "comment" not in nodes


def test_an_annotation_property_something_points_at_is_drawn_as_one():
    graph = _parse(CLASSES + """\
:editorNote rdf:type owl:AnnotationProperty ; rdfs:label "editor note" .
:A rdfs:seeAlso :editorNote .
""")
    note = _by_iri(graph)["http://example.org/v#editorNote"]

    assert note["type"] == "AnnotationProperty"
    assert note["label"] == "editor note"


def test_an_annotation_on_a_class_is_still_drawn():
    graph = _parse(CLASSES + """\
:editorNote rdf:type owl:AnnotationProperty ; rdfs:label "editor note" .
:A :editorNote "Check the definition." .
""")
    labels = sorted(e["data"]["label"] for e in graph["edges"]
                    if e["data"]["source"] == "http://example.org/v#A")

    assert "editor note" in labels


def test_a_class_that_is_also_an_annotation_property_is_drawn_as_a_class():
    graph = _parse(CLASSES + """\
:Tag rdf:type owl:Class , owl:AnnotationProperty ; rdfs:label "tag" ; rdfs:subClassOf :A .
""")

    assert _by_iri(graph)["http://example.org/v#Tag"]["type"] == "Class"


def test_the_top_properties_are_properties():
    graph = _parse(CLASSES + """\
:p rdf:type owl:ObjectProperty ; rdfs:label "p" ; rdfs:subPropertyOf owl:topObjectProperty .
:d rdf:type owl:DatatypeProperty ; rdfs:label "d" ; rdfs:subPropertyOf owl:topDataProperty .
""")
    nodes = _by_iri(graph)

    assert nodes[OWL + "topObjectProperty"]["type"] == "ObjectProperty"
    assert nodes[OWL + "topDataProperty"]["type"] == "DatatypeProperty"


def test_the_new_kinds_have_a_style_of_their_own():
    for kind in ("AnnotationProperty", "Datatype", "Class expression"):
        shape, colour = NODE_STYLES[kind]
        assert shape and colour.startswith("#"), kind
    assert NODE_STYLES["AnnotationProperty"][1] not in (
        NODE_STYLES["ObjectProperty"][1], NODE_STYLES["DatatypeProperty"][1],
        NODE_STYLES["Individual"][1])
