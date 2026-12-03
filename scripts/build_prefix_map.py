# /// script
# requires-python = ">=3.14"
# dependencies = [
#     "click>=8.5.1",
#     "curies>=0.15.9",
#     "humanize>=4.17.0",
#     "requests>=2.34.2",
# ]
# ///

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
from pathlib import Path

from humanize import naturalsize
import curies
import requests
import click

LICENSE = ("CC0-1.0 for the Semantic Farm's manually curated data; aggregated data are redistributed under "
           "their original licenses")
TARGET = Path(__file__).resolve().parents[1] / "ontoink" / "resources" / "prefixes" / "semantic-farm-obo.epm.json.gz"

URL_FORMAT = "https://github.com/biopragmatics/bioregistry/raw/refs/tags/{version}/exports/contexts/obo.epm.json"
LATEST_TAG_URI = "https://api.github.com/repos/biopragmatics/bioregistry/releases/latest"
SPECIFIC_TAG_URI = "https://api.github.com/repos/biopragmatics/bioregistry/releases/tags/{version}"


@click.command()
@click.option("--version", help="Semantic Farm release, like 0.16.0. If not given, defaults to latest")
@click.option("--output", type=Path, default=TARGET)
def main(version: str | None, output: Path) -> None:
    """Retrieve and process a Semantic Farm context."""
    if version is None:
        tag_record = requests.get(LATEST_TAG_URI, timeout=5).json()
        version = tag_record["name"]
    else:
        version = "v" + version.removeprefix("v")
        tag_record = requests.get(SPECIFIC_TAG_URI.format(version=version), timeout=5).json()

    date = tag_record["published_at"]
    url = URL_FORMAT.format(version=version)

    converter = curies.load_extended_prefix_map(url)
    kept = [
        record.model_dump(exclude_none=True, exclude={"pattern"})
        for record in converter.records
    ]
    kept.sort(key=lambda r: (r["prefix"].casefold(), r["prefix"]))

    payload = {
        "source": {
            "name": "Semantic Farm",
            "context": "obo",
            "url": url,
            "retrieved": date,
            "version": version,
            "license": LICENSE,
            "records": len(kept),
        },
        "records": kept,
    }
    with gzip.open(output, "wt") as file:
        json.dump(payload, file, ensure_ascii=False, separators=(",", ":"), sort_keys=True)

    print(f"{len(kept)} records, {naturalsize(output.stat().st_size)} gzipped: {output}")


if __name__ == "__main__":
    main()
