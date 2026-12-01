## OntoInk 0.8.1

The graph shows what the ontology has, and nothing it does not. Classes named by blank nodes, OWL's own vocabulary drawn as classes, and annotation properties drawn as individuals are gone.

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
- Only anonymous classes consumed by a restriction or a boolean wrapper on a named class were spared.

**What changed:** an anonymous class expression where a reader needs it is now one `Class expression` node labelled in Manchester syntax: *specifically dependent continuant or (independent continuant and not spatial region)*. That covers:
- a property's domain and range;
- a class's superclass, equivalent class and disjoint class;
- a restriction's filler.

The same expression is one node wherever it is used. Its id is made from its structure, with full IRIs, so it is the same on every build. A nested expression is part of its parent's label.

**Three faults of the same code went with it:**
- A restriction whose filler is a class expression, `C ⊑ ∃ has part.(A ⊔ B)`, was drawn as a self-loop, which reads as a cardinality restriction. It now points at the expression.
- `C ⊑ A ⊔ B` was drawn as A ⊑ C and B ⊑ C, which the ontology does not say. Only an equivalent union puts its members below the class.
- An ontology header without an IRI gave the metadata panel, and the *No License Declared* smell, a blank node's name for the ontology.

### Fixed — OWL's own vocabulary was drawn as the ontology's classes and individuals

**Measured cause:** step 1 took the type of every resource for a class, and everything not a class or a declared object or datatype property fell through to "Individual". So:
- **Property characteristics were classes.** `owl:TransitiveProperty`, `owl:FunctionalProperty` and five more had an `rdf:type` edge from every property that has them. They now ride on the property, as WebVOWL writes them: *part of (transitive)*, in Protégé's order, and in the node's `characteristics`.
- **`owl:AllDisjointClasses`, `owl:Axiom`, `owl:AllDifferent` and `rdfs:Datatype` were classes**, the first three with no edge at all. They are not drawn.
- **Annotation properties were individuals.** A file that declares the annotation properties it uses, with a label or a definition, drew each one as an individual. Their own description is not drawn any more, as WebVOWL and Protégé's graph views do not draw it. An annotation property something points at is drawn as an `AnnotationProperty` node. A punned IRI that is also a class or another property is drawn as that.
- **Datatypes, `owl:Thing` and the top properties were individuals.** They are datatypes, classes and properties.

### Scale, measured over the 322 pattern and example files of OntoBoard's library

| | 0.8.0 | 0.8.1 |
|---|---:|---:|
| Nodes named by a blank node | 132, in 35 files | 0 |
| Files with a blank node's name as the ontology's IRI, in the metrics, in the smells | 5, 35, 36 | 0, 0, 0 |
| Classes | 2,549 | 2,337 |
| Class expressions | – | 104 |
| Individuals | 2,786 | 1,681 |
| Annotation properties drawn as individuals | 1,047 | 0 |
| ∃ and ∀ restriction self-loops | 85 | 49, each a class restricted to itself |
| Nodes, edges | 16,670, 17,514 | 14,433, 16,340 |

162 of the 322 graphs change; none fails to parse.

### Compatibility

- `NODE_STYLES` gains `Class expression` (a pale rounded rectangle) and `AnnotationProperty` (a violet hexagon).
- The browser code is unchanged. Both kinds are drawn with their own shape and colour, listed in the legend, and shown with the instances under **Show ▾**, as property nodes already are.
- A property node's label carries its characteristics, so *part of* reads *part of (transitive)*. They are also listed in the node's `characteristics`, and an edge that names the property keeps the plain name.

### Tests

`tests/test_anonymous_classes.py` (18) and `tests/test_owl_vocabulary_nodes.py` (16).
- Each reported shape is reduced to a few lines of Turtle.
- Every place an expression can hang, and the Manchester rendering of unions, intersections, complements, enumerations, restrictions and inverse properties.
- A stable id across two parses; the metrics, smells and ontology metadata free of blank-node names.
- Each vocabulary term in each of its roles.
- The guards: a real individual stays an individual, an annotation on a class is still drawn, a punned class stays a class, and a restriction edge keeps the property's plain name.
