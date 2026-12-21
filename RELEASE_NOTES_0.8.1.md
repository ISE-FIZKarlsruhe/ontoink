## OntoInk 0.8.1

The graph shows what the ontology has, and nothing twice. Classes named by blank nodes, OWL's own vocabulary drawn as classes, annotation properties drawn as individuals and labels drawn beside their own nodes are gone. Showing inferences no longer rearranges the diagram ([#8](https://github.com/ISE-FIZKarlsruhe/ontoink/issues/8)), and the prefix map is checked against the Semantic Farm ([#9](https://github.com/ISE-FIZKarlsruhe/ontoink/issues/9)).

### Fixed — anonymous classes were drawn as classes named by a blank node

**Reported against OntoBoard's pattern page for BFO 2020's specific dependence and inherence.** The graph showed ten classes such as `nc2958dc181e548f287957730f1da4777b11`, each a box with no edge. They were the domains and ranges of BFO's relations, which BFO writes as anonymous classes:

```turtle
obo:BFO_0000194 rdfs:domain [ rdf:type owl:Class ;
                              owl:unionOf ( obo:BFO_0000020
                                            [ owl:intersectionOf ( obo:BFO_0000004
                                                                   [ rdf:type owl:Class ;
                                                                     owl:complementOf obo:BFO_0000006 ] ) ;
                                              rdf:type owl:Class ] ) ] .
```

**Measured cause:**
- Step 1 put every subject typed `owl:Class` into `classes`, blank nodes included, so each became a node labelled with rdflib's name for the blank node, a new name on every build.
- The triple walk skips every triple that touches a blank node, so the node had no edge.
- The metrics and smells then counted it as an orphan class, a class without a label and a lazy class.

**What changed:** an anonymous class expression where a reader needs it is now one `Class expression` node labelled in Manchester syntax: *specifically dependent continuant or (independent continuant and not spatial region)*. That covers:
- a property's domain and range;
- a class's superclass, equivalent class and disjoint class;
- a restriction's filler.

The same expression is one node wherever it is used, and its id comes from its structure, so it is the same on every build.

**Three faults of the same code went with it:**
- A restriction on a class expression was drawn as a self-loop; it now points at the expression.
- `C ⊑ A ⊔ B` was drawn as A ⊑ C and B ⊑ C, which the ontology does not say.
- An ontology header without an IRI gave the metadata panel and the *No License Declared* smell a blank node's name.

### Fixed — OWL's own vocabulary was drawn as the ontology's classes and individuals

- **Property characteristics** such as `owl:TransitiveProperty` were classes, with an `rdf:type` edge from every property that has them. They now ride on the property, as WebVOWL writes them: *part of (transitive)*.
- **`owl:AllDisjointClasses`, `owl:Axiom`, `owl:AllDifferent` and `rdfs:Datatype`** were classes. They are not drawn.
- **Annotation properties** were individuals: "it also shows all the individuals that are type of annotation properties, which we don't want". Their own descriptions are not drawn; one that something points at is drawn as an `AnnotationProperty`.
- **Datatypes, `owl:Thing` and the top properties** are drawn as datatypes, a class and properties.

### Fixed — showing inferences rearranged the diagram ([#8](https://github.com/ISE-FIZKarlsruhe/ontoink/issues/8))

*Show inferences on graph* added the inferred edges and nodes, then ran Dagre over the whole graph. Every node moved, including those placed by hand. It now runs no layout:
- a node that only an inference brings goes beside the drawn node it is joined to, or beside the drawing's centre;
- it sits on rings kept clear of everything drawn;
- nothing already drawn moves.

### Added — the prefix map is checked against the Semantic Farm ([#9](https://github.com/ISE-FIZKarlsruhe/ontoink/issues/9))

Each prefix a file declares is checked against the Semantic Farm's OBO-context extended prefix map, bundled with the package: 2,499 records, retrieved 2026-12-01.

**What is said:**
- **A URI that is another way of writing a namespace's, or a slip of it**, is told the namespace's URI. Examples are `https://www.w3.org/2000/01/rdf-schema#` for RDF Schema's `http`, and OWL-Time without its `#`. This is a warning: terms under such a URI are other IRIs, which no tool takes for the namespace's.
- **A prefix other than the namespace's preferred one** is told that one. Examples are `chebi` for `CHEBI`, a tool's `ns1:` for `obo:`, and `terms:` for `dcterms:`. This is an info.

**What is left alone:**
- an unknown namespace;
- a project namespace that shares a registered prefix's name, such as a game ontology's `go`;
- the default prefix;
- the XML namespace, as the XML Namespaces spec writes it;
- `http` where the Semantic Farm links with `https`: the terms of Creative Commons and DBpedia are `http` IRIs, so `https` would rename them.

**Why the OBO context rather than the `bioregistry.epm.json` the issue links:** its preferred prefixes are the resources' own, `CHEBI` for OBO ontologies and `rdfs` for W3C's vocabularies, which are the issue's two examples. The default context prefers `chebi`.

**Where it shows:** two smells in the statistics panel, and the prefix legend, where an advised prefix carries the better choice in amber. In the JSON it is `prefixAdvice`.

**Licence:** The Semantic Farm's curated data are CC0; its aggregated data come under their original licenses (`NOTICE`). `scripts/build_prefix_map.py` rebuilds the map from a newer export, with the same bytes for the same input.

### Changed — a label is drawn once ([#10](https://github.com/ISE-FIZKarlsruhe/ontoink/issues/10))

A node's `rdfs:label` is its name, and was also drawn as a literal beside the node. In the playground, "Alice", "Bob" and "Acme Corp" each appeared twice. The triple is no longer drawn; every label stays on the node, in its `labels`, other languages too. To draw the triples as before, a fence sets `predicates: {show_label_triples: true}`; a policy that folds labels into badges still does.

### CI

- **The Python 3.9 job runs on Ubuntu 24.04.** `ubuntu-latest` became Ubuntu 26.04, which has no Python 3.9, so this release's first CI run failed before testing anything. The package still supports 3.9.
- **`fail-fast` is off**, so one version's failure no longer cancels the others.

### Scale, measured over the 322 pattern and example files of OntoBoard's library

| | 0.8.0 | 0.8.1 |
|---|---:|---:|
| Nodes named by a blank node | 132, in 35 files | 0 |
| Files with a blank node's name as the ontology's IRI, in the metrics, in the smells | 5, 35, 36 | 0, 0, 0 |
| Class expressions | – | 104 |
| Annotation properties drawn as individuals | 1,047 | 0 |
| Label literals drawn beside their own nodes | 4,024 | 0 |
| Classes, individuals | 2,549, 2,786 | 2,337, 1,681 |
| Nodes, edges | 16,670, 17,514 | 10,409, 12,316 |
| Files with prefix advice | – | 56 |

All 322 graphs change; none fails to parse.

### Compatibility

- `NODE_STYLES` gains `Class expression` and `AnnotationProperty`. They are drawn with their own shape and colour, listed in the legend, and shown with the instances under **Show ▾**.
- A property node's label carries its characteristics, which are also in its `characteristics`. An edge that names the property keeps the plain name.
- Label triples are no longer drawn by default. `predicates: {show_label_triples: true}` restores them.
- The parse result gains `prefixAdvice`, and a node gains `labels`.

### Tests

63 new tests:
- `tests/test_anonymous_classes.py` (18);
- `tests/test_owl_vocabulary_nodes.py` (16);
- `tests/test_inferred_overlay_layout.py` (8), which runs the placement under Node;
- `tests/test_prefix_advice.py` (15), including the legend's markup under Node;
- `tests/test_label_triples.py` (6).

Each reported shape is reduced to a few lines, and each guard pins what did not change.
