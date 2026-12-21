# Validating CURIE and URI prefixes with the Semantic Farm

OntoInk checks each prefix a file declares against [Semantic Farm](https://semantic.farm)'s prefix
map, its OBO context, which comes bundled with OntoInk. Where a prefix could be better, it says so
in the graph's statistics and in its prefix legend. The file itself is not changed.

```ontoink
source: shapes/semantic-farm-prefixes/water-sample.ttl
height: 420px
```

## What This File Declares, and What OntoInk Says

| Prefix   | Declared as                               | OntoInk says                                                              |
|:---------|:------------------------------------------|:--------------------------------------------------------------------------|
| `rdfs:`  | `https://www.w3.org/2000/01/rdf-schema#` | **Warning:** RDF Schema's namespace is `http://www.w3.org/2000/01/rdf-schema#` |
| `terms:` | `http://purl.org/dc/terms/`               | Dublin Core Terms' preferred prefix is `dcterms`                          |
| `chebi:` | `http://purl.obolibrary.org/obo/CHEBI_`   | ChEBI's preferred prefix is `CHEBI`                                        |

The warning matters most. With `https`, `rdfs:label` in this file is another IRI, which no tool
takes for a label. So "Sample 42" and "water" do not name their nodes: they hang off them as
values, along an edge named `rdfs1:label`.

## Try It

1. Click **Stats**. Under the smells, *Namespace URI Differs From the Semantic Farm's* names `rdfs:`,
   and *Prefix Differs From the Preferred One* names `terms:` and `chebi:`.
2. Look at the prefix legend: each advised prefix shows the better choice in amber.
3. Click **Edit & Validate**, change `https` to `http` in the `rdfs:` line, and click
   **Update Graph**. "Sample 42" and "water" become the names of their nodes.

!!! note "What is left alone"
    An unknown namespace, a project namespace that happens to share a registered prefix's name,
    the default prefix, and an `http` namespace that the Semantic Farm writes with `https` get no
    advice.
