# The prefix map behind the prefix advice

`semantic-farm-obo.epm.json.gz` is the Semantic Farm's extended prefix map in its OBO context, cut to the
four fields the advice reads (prefix, URI prefix, and their synonyms). `ontoink.prefix_advice`
reads it to tell a declared prefix or URI that has a better choice (issue #9).

- **Source:** https://github.com/biopragmatics/bioregistry/raw/refs/heads/main/exports/contexts/obo.epm.json,
  retrieved 2026-12-01: 2,499 records.
- **License:** The Semantic Farm's manually curated data are under CC0 1.0 Universal. Its aggregated data
  are redistributed under their original licenses (https://github.com/biopragmatics/bioregistry).
- **Why the OBO context:** its preferred prefixes are the resources' own: `CHEBI`, `GO`, and `BFO` for OBO
  ontologies; `rdfs`, `owl`, and `skos` for W3C's vocabularies. The Semantic Farm's default context
  (`bioregistry.epm.json`) prefers `chebi`.
- **Rebuild:** `python scripts/build_prefix_map.py PATH/TO/obo.epm.json YYYY-MM-DD`. It gives the
  same bytes for the same input.
