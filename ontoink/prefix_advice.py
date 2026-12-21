"""Advice on a graph's prefix map, from the Semantic Farm (issue #9).

"Practitioners often make mistakes and typos when creating RDF, and even more often, they choose
cryptic/uninformative CURIE prefixes." So each prefix a file declares is checked against the
Semantic Farm's OBO-context extended prefix map, bundled in `resources/prefixes/`:

- a URI that is one of a namespace's synonyms - `https://www.w3.org/2000/01/rdf-schema#` for RDF
  Schema's `http://` one - or a near miss of it, under the prefix it is registered by, is told the
  namespace's URI. Terms under another URI are other IRIs, which no tool takes for that namespace's.
- a prefix other than the namespace's preferred one - `chebi` or `c` for `CHEBI` - is told that one.

Left alone: a namespace the Semantic Farm does not know; a project's own namespace that happens to share a
registered prefix's name (a game ontology's `go`); and the name of the default prefix, `:`.

The OBO context's preferred prefixes are the resources' own: CHEBI, GO and BFO for OBO ontologies,
rdfs, owl and skos for W3C's vocabularies. The Semantic Farm's default context prefers `chebi`, the
opposite of what the issue asks. `scripts/build_prefix_map.py` rebuilds the bundled map.
"""
from __future__ import annotations

import functools
import gzip
import json
from pathlib import Path
from typing import Dict, Optional, Tuple

DATA = Path(__file__).resolve().parent / "resources" / "prefixes" / "semantic-farm-obo.epm.json.gz"


@functools.lru_cache(maxsize=1)
def _load() -> dict:
    return json.loads(gzip.decompress(DATA.read_bytes()).decode("utf-8"))


def _loose(uri: str) -> str:
    """A URI with its scheme and trailing '#' or '/' set aside, to see a near miss."""
    for scheme in ("http://", "https://"):
        if uri.startswith(scheme):
            uri = uri[len(scheme):]
            break
    return uri.rstrip("#/")


@functools.lru_cache(maxsize=1)
def _index() -> Tuple[Dict[str, dict], Dict[str, dict]]:
    by_uri: Dict[str, dict] = {}
    by_prefix: Dict[str, dict] = {}
    for record in _load()["records"]:
        by_uri.setdefault(record["uri_prefix"], record)
        for uri in record["uri_prefix_synonyms"]:
            by_uri.setdefault(uri, record)
        for prefix in [record["prefix"]] + record["prefix_synonyms"]:
            by_prefix.setdefault(prefix.casefold(), record)
    return by_uri, by_prefix


def _record_for(prefix: str, uri: str) -> Optional[dict]:
    by_uri, by_prefix = _index()
    record = by_uri.get(uri)
    if record is not None:
        return record
    # Not a URI the Semantic Farm knows: a near miss of one, written under the prefix it is registered by
    # (rdfs with https, owl without its '#'). Any other URI under a registered name is the file's own.
    record = by_prefix.get(prefix.casefold()) if prefix else None
    if record is not None and _loose(record["uri_prefix"]) == _loose(uri):
        return record
    return None


#: Namespaces named as written whatever the Semantic Farm's record says: the XML namespace is named by the
#: XML Namespaces spec without a '#', as OWL API and rdflib write it (162 of OntoBoard's 322 files).
_LEFT_AS_WRITTEN = {"http://www.w3.org/XML/1998/namespace"}


def _uri_advice(declared: str, preferred: str) -> Optional[str]:
    """The namespace's URI, when the declared one is a slip worth saying; else None.

    Said: https where the namespace is http (`https://www.w3.org/2000/01/rdf-schema#`), a lost
    closing '#' or '/' (`http://www.w3.org/2006/time`), and another way of writing it altogether.
    Not said: http where the Semantic Farm records https - for Creative Commons' and DBpedia's namespaces
    that is the form to link to, while their terms are http IRIs; telling the file to write https
    would rename every term it uses.
    """
    if declared == preferred or declared in _LEFT_AS_WRITTEN:
        return None
    if _loose(declared) != _loose(preferred):
        return preferred
    declared_https, preferred_https = declared.startswith("https://"), preferred.startswith("https://")
    if declared_https and not preferred_https:
        return preferred
    if declared_https == preferred_https and len(declared) < len(preferred):
        return preferred
    return None


def advise(declared: Dict[str, str]) -> Dict[str, dict]:
    """``{prefix: {"uri", "preferredPrefix", "preferredUri"}}`` for each declared prefix that has a
    better choice; a field is None where the declaration already has the preferred one."""
    out: Dict[str, dict] = {}
    for prefix, uri in declared.items():
        record = _record_for(prefix, uri)
        if record is None:
            continue
        preferred_uri = _uri_advice(uri, record["uri_prefix"])
        preferred_prefix = record["prefix"] if prefix and prefix != record["prefix"] else None
        if preferred_uri or preferred_prefix:
            out[prefix] = {"uri": uri, "preferredPrefix": preferred_prefix, "preferredUri": preferred_uri}
    return out


def __getattr__(name: str):
    """`SOURCE`: where the map comes from - Semantic Farm's name, the context, the URL, the day it
    was taken, the licenses and the number of records - read from the bundled map when first asked
    for, so that importing the module costs nothing."""
    if name == "SOURCE":
        return dict(_load()["source"])
    raise AttributeError(f"module {__name__!r} has no attribute {name!r}")
