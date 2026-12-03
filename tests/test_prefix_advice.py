"""The prefix map is checked against the Semantic Farm, and a better choice is said.

Issue #9: "practitioners often make mistakes and typos when creating RDF, and even more often, they
choose cryptic/uninformative CURIE prefixes" - for instance `https://www.w3.org/2000/01/rdf-schema#`
for `rdfs`, where `http://` is right, or `chebi` where the upstream resource prefers `CHEBI`.

The map is the Semantic Farm's OBO context (`obo.epm.json`), bundled with the package: each namespace's
preferred prefix and URI, with the synonyms it is also written with. Its preferred prefixes are the
resources' own - `CHEBI`, `GO`, `BFO`; `rdfs`, `owl`, `skos` - which are the issue's two examples;
the Semantic Farm's default context (`bioregistry.epm.json`) prefers `chebi`, the opposite of the second.

What is said:
- a URI written as one of a namespace's synonyms, or as a near miss of it - `https` for `http`, a
  missing `#` - is told the namespace's URI: terms under it are other IRIs, which tools do not take
  for RDF Schema's;
- a prefix other than the namespace's preferred one is told that one;
- an unknown namespace, a project namespace that shares a registered prefix's name, and the default
  prefix's name are left alone.
It is in the result as `prefixAdvice`, as two smells, and on the prefix legend.
"""
from __future__ import annotations

import json
import shutil
import tempfile
from pathlib import Path

import pytest

from ontoink import prefix_advice
from ontoink.ttl_parser import parse_ttl_to_cytoscape

from .js_engine import ONTOINK_JS, extract_function, run_node

PREFIXES = """\
@prefix owl: <http://www.w3.org/2002/07/owl#> .
@prefix ex: <http://example.org/> .
"""


def _parse(ttl: str) -> dict:
    fh = tempfile.NamedTemporaryFile(mode="w", suffix=".ttl", delete=False, encoding="utf-8")
    fh.write(ttl + "\nex:A a owl:Class .\n")
    fh.close()
    try:
        return parse_ttl_to_cytoscape(fh.name)
    finally:
        Path(fh.name).unlink(missing_ok=True)


# ------------------------------------------------------------ the issue's two examples


def test_rdfs_under_https_is_told_its_http_uri():
    graph = _parse("@prefix rdfs: <https://www.w3.org/2000/01/rdf-schema#> .\n" + PREFIXES)

    assert graph["prefixAdvice"] == {"rdfs": {
        "uri": "https://www.w3.org/2000/01/rdf-schema#",
        "preferredPrefix": None,
        "preferredUri": "http://www.w3.org/2000/01/rdf-schema#",
    }}


def test_chebi_is_told_CHEBI():
    graph = _parse("@prefix chebi: <http://purl.obolibrary.org/obo/CHEBI_> .\n" + PREFIXES)

    assert graph["prefixAdvice"] == {"chebi": {
        "uri": "http://purl.obolibrary.org/obo/CHEBI_",
        "preferredPrefix": "CHEBI",
        "preferredUri": None,
    }}


# ------------------------------------------------------------------ what else is said


def test_a_cryptic_prefix_for_a_known_namespace_is_told_the_preferred_one():
    advice = prefix_advice.advise({"c": "http://purl.obolibrary.org/obo/CHEBI_"})

    assert advice["c"]["preferredPrefix"] == "CHEBI"


def test_a_near_miss_of_a_registered_uri_is_told_the_uri():
    advice = prefix_advice.advise({"owl": "http://www.w3.org/2002/07/owl"})

    assert advice["owl"]["preferredUri"] == "http://www.w3.org/2002/07/owl#"


def test_an_http_namespace_is_never_told_https():
    """The Semantic Farm records https for Creative Commons' and DBpedia's namespaces, as the form to link
    to; their terms are http IRIs, and data written with https would name other terms. Measured on
    OntoBoard's patterns: `cc:` in 6 files, DBpedia's ontology in 3. The prefix advice stands."""
    advice = prefix_advice.advise({"ns": "http://creativecommons.org/ns#",
                                   "ontology": "http://dbpedia.org/ontology/"})

    assert advice["ns"]["preferredUri"] is None and advice["ns"]["preferredPrefix"] == "cc"
    assert advice["ontology"]["preferredUri"] is None and advice["ontology"]["preferredPrefix"] == "dbo"


def test_the_xml_namespace_is_left_as_the_xml_namespaces_spec_writes_it():
    """OWL API and rdflib write `xml: <http://www.w3.org/XML/1998/namespace>`, which is that
    namespace's name; the Semantic Farm's record ends in '#'. It was 162 of OntoBoard's 322 files."""
    assert prefix_advice.advise({"xml": "http://www.w3.org/XML/1998/namespace"}) == {}


def test_preferred_prefixes_and_uris_are_left_alone():
    assert prefix_advice.advise({
        "CHEBI": "http://purl.obolibrary.org/obo/CHEBI_",
        "rdfs": "http://www.w3.org/2000/01/rdf-schema#",
        "owl": "http://www.w3.org/2002/07/owl#",
        "obo": "http://purl.obolibrary.org/obo/",
        "dcterms": "http://purl.org/dc/terms/",
    }) == {}


def test_an_unknown_namespace_is_left_alone():
    assert prefix_advice.advise({"ex": "http://example.org/"}) == {}


def test_a_project_namespace_sharing_a_registered_name_is_left_alone():
    """`go` is Gene Ontology's prefix; a game ontology may use it for its own namespace."""
    assert prefix_advice.advise({"go": "http://example.org/game/"}) == {}


def test_the_default_prefix_is_never_told_to_take_a_name():
    assert prefix_advice.advise({"": "http://purl.obolibrary.org/obo/CHEBI_"}) == {}


# ------------------------------------------------------------------ where it is said


def test_the_advice_is_two_smells():
    graph = _parse("@prefix rdfs: <https://www.w3.org/2000/01/rdf-schema#> .\n"
                   "@prefix chebi: <http://purl.obolibrary.org/obo/CHEBI_> .\n" + PREFIXES)
    smells = {s["id"]: s for s in graph["smells"]}

    uri = smells["prefix-uri-not-standard"]
    assert uri["severity"] == "warning"
    assert uri["entities"] == [{"iri": "", "label": "rdfs: https://www.w3.org/2000/01/rdf-schema# "
                                                  "→ http://www.w3.org/2000/01/rdf-schema#"}]
    name = smells["prefix-not-preferred"]
    assert name["severity"] == "info"
    assert name["entities"] == [{"iri": "", "label": "chebi: → CHEBI:"}]


def test_a_clean_prefix_map_has_no_such_smell():
    graph = _parse("@prefix rdfs: <http://www.w3.org/2000/01/rdf-schema#> .\n" + PREFIXES)

    assert graph["prefixAdvice"] == {}
    assert not [s for s in graph["smells"] if s["id"].startswith("prefix-")]


@pytest.mark.skipif(shutil.which("node") is None, reason="Node.js is not installed")
def test_the_prefix_legend_marks_advised_prefixes_and_shows_an_advised_built_in():
    source = ONTOINK_JS.read_text(encoding="utf-8")
    script = (extract_function(source, "esc") + "\n" + extract_function(source, "_nsTagsHtml")
              + "\nconsole.log(_nsTagsHtml("
              + json.dumps({"chebi": "http://purl.obolibrary.org/obo/CHEBI_"}) + ", "
              + json.dumps({"chebi": "http://purl.obolibrary.org/obo/CHEBI_"}) + ", "
              + json.dumps({
                  "chebi": {"uri": "http://purl.obolibrary.org/obo/CHEBI_", "preferredPrefix": "CHEBI",
                            "preferredUri": None},
                  "rdfs": {"uri": "https://www.w3.org/2000/01/rdf-schema#", "preferredPrefix": None,
                           "preferredUri": "http://www.w3.org/2000/01/rdf-schema#"}})
              + "));")
    proc = run_node(script)
    assert proc.returncode == 0, proc.stderr
    html = proc.stdout

    assert "<b>chebi:</b>" in html and "→ CHEBI:" in html
    assert "<b>rdfs:</b>" in html and "→ http://www.w3.org/2000/01/rdf-schema#" in html
    assert "Semantic Farm" in html
    assert "Bioregistry" not in html


# ------------------------------------------------------------------ the map itself


def test_the_map_is_semantic_farms_obo_context_and_says_its_licences():
    """Semantic Farm: "The manually curated portions of these data are available under the CC0 1.0
    Universal License. Aggregated data are redistributed under their original licenses." """
    source = prefix_advice.SOURCE

    assert source["name"] == "Semantic Farm"
    assert source["context"] == "obo"
    assert source["license"].startswith("CC0-1.0")
    assert "original licenses" in source["license"]
    assert source["records"] > 2000


def test_the_map_ships_in_the_wheel():
    pyproject = (Path(__file__).resolve().parents[1] / "pyproject.toml").read_text(encoding="utf-8")

    assert '"resources/prefixes/*"' in pyproject
