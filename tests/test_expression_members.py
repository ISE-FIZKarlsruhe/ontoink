"""Expression nodes list the named IRIs they mention.

An entity that occurs only inside an anonymous class expression is drawn as
part of one ``expr_…`` node, whose ``iri`` is empty and whose label is
Manchester syntax. A page that wants to highlight that entity (say, the
reused entities of a pattern) had nothing to match. ``data.members`` lists the
named IRIs inside the expression, at any depth, without the OWL, RDF, RDFS
and XSD vocabulary. The drawing does not change.
"""

from __future__ import annotations

from ontoink.ttl_parser import parse_ttl_to_cytoscape

TTL = """@prefix ex: <http://ex.org/> . @prefix owl: <http://www.w3.org/2002/07/owl#> .
@prefix rdfs: <http://www.w3.org/2000/01/rdf-schema#> .
ex:A a owl:Class ; rdfs:subClassOf [ a owl:Restriction ; owl:onProperty ex:p ;
    owl:someValuesFrom [ a owl:Class ; owl:unionOf ( ex:B ex:C ) ] ] .
ex:p a owl:ObjectProperty . ex:B a owl:Class . ex:C a owl:Class ."""


def test_expression_nodes_list_the_iris_they_mention(tmp_path, monkeypatch):
    monkeypatch.setenv("ONTOINK_REASONER", "none")
    f = tmp_path / "x.ttl"
    f.write_text(TTL, encoding="utf-8")
    ex = [n["data"] for n in parse_ttl_to_cytoscape(str(f))["nodes"]
          if n["data"]["id"].startswith("expr_")]
    assert ex and all(isinstance(d.get("members"), list) for d in ex)
    assert any({"http://ex.org/B", "http://ex.org/C"} <= set(d["members"]) for d in ex)
    for d in ex:
        assert not [m for m in d["members"] if m.startswith("http://www.w3.org/")]
