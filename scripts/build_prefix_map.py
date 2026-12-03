"""Builds the prefix map `ontoink.prefix_advice` reads (issue #9): the Semantic Farm's OBO-context
extended prefix map, cut to what the advice needs and gzipped into
`ontoink/resources/prefixes/semantic-farm-obo.epm.json.gz`.

The OBO context is used because its preferred prefixes are the resources' own - CHEBI, GO, BFO for
OBO ontologies; rdfs, owl, skos for the W3C vocabularies - which is what issue #9 asks for;
the Semantic Farm's default context (`bioregistry.epm.json`) prefers `chebi`.

Usage:
    python scripts/build_prefix_map.py PATH/TO/obo.epm.json RETRIEVED-DATE

where obo.epm.json is
https://github.com/biopragmatics/bioregistry/raw/refs/heads/main/exports/contexts/obo.epm.json
downloaded on RETRIEVED-DATE (YYYY-MM-DD). The output is the same bytes for the same input.
"""
from __future__ import annotations

import gzip
import json
import sys
from pathlib import Path

URL = "https://github.com/biopragmatics/bioregistry/raw/refs/heads/main/exports/contexts/obo.epm.json"
LICENSE = ("CC0-1.0 for the Semantic Farm's manually curated data; aggregated data are redistributed under "
           "their original licenses")
TARGET = Path(__file__).resolve().parents[1] / "ontoink" / "resources" / "prefixes" / "semantic-farm-obo.epm.json.gz"


def main(source: str, retrieved: str) -> None:
    records = json.loads(Path(source).read_text(encoding="utf-8"))
    kept = [{
        "prefix": r["prefix"],
        "uri_prefix": r["uri_prefix"],
        "prefix_synonyms": sorted(r.get("prefix_synonyms") or []),
        "uri_prefix_synonyms": sorted(r.get("uri_prefix_synonyms") or []),
    } for r in records if r.get("prefix") and r.get("uri_prefix")]
    kept.sort(key=lambda r: (r["prefix"].casefold(), r["prefix"]))
    payload = {
        "source": {"name": "Semantic Farm", "context": "obo", "url": URL, "retrieved": retrieved,
                   "license": LICENSE, "records": len(kept)},
        "records": kept,
    }
    data = json.dumps(payload, ensure_ascii=False, separators=(",", ":"), sort_keys=True).encode("utf-8")
    TARGET.parent.mkdir(parents=True, exist_ok=True)
    TARGET.write_bytes(gzip.compress(data, compresslevel=9, mtime=0))
    print(f"{len(kept)} records, {len(data):,} bytes of JSON, {TARGET.stat().st_size:,} gzipped: {TARGET}")


if __name__ == "__main__":
    main(*sys.argv[1:3])
