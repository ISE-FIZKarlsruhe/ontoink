## OntoInk 0.8.2

Nothing in the graph lies on anything else anymore. After every layout, nodes that overlap are moved apart, each edge label finds a free place along its own edge, and the drawing is fitted around the Legend, the Prefixes and the minimap. Exported PNG and SVG pictures look like the page. The playground and *Update graph* draw a label once, as 0.8.1 said they did, and each graph says which OntoInk drew it.

### Fixed — things in the graph lay on each other

Reported for the Stratified layout and its settings: nodes on nodes, edge labels on nodes, and the panels over the drawing. Measured on seven graphs: OntoBoard's BFO dependence pattern and its worked example, OntoInk's three reasoning examples, the playground's sample and the new Semantic Farm example. Each was laid out in 18 steps: every layout at its defaults and at its tightest spacing, and Stratified with its node, level and band gaps at their least and its readability floor off.

| Over all 126 steps | 0.8.1 | 0.8.2 |
|---|---:|---:|
| Overlapping node pairs | 843 | 0 |
| Edge labels on another node | 1,485 | 0 |
| Edge labels on their own edge's ends | 1,007 | 0 |
| Edge labels on another label | 1,048 | 0 |
| Nodes under a panel | 217 | 0 |
| Edge labels tucked away, shown on hover | 0 | 773 of 1,579 |

**Nodes**

- **A node shown again was laid out as a point.**
  - A Stratified fold or a *Show* change hides nodes, and Cytoscape kept a hidden node's last size as current.
  - It came back 1 × 1, and the next layout placed it as a point, on its neighbours.
  - Every layout now measures the nodes afresh. On OntoBoard's BFO dependence pattern, Dagre after Stratified went from 19 overlapping pairs to 2.
- **Every layout ends by moving overlapping nodes apart.**
  - Cytoscape's own layouts (Tree, Grid, Circle, Concentric and Force) size a node by its shape and not its label. Any layout overlaps once a size it was given is wrong.
  - The last pass takes each node's box with its label, as drawn. It uses Dwyer, Marriott and Stuckey's node overlap removal (*Fast Node Overlap Removal*, Graph Drawing 2005).
  - Nodes in one row, or for which sideways is the shorter way, are kept apart along x. Then every two still overlapping are kept apart along y, which leaves none. Each pass moves the nodes as little as it can.
  - A node you placed by hand does not move. A cluster moves as one box, with everything it holds.
  - It runs up to 3,000 nodes. Five worst cases of 3,000 nodes, such as all in one column or all on one spot, take 0.12 to 0.41 s each.

**Edge labels**

- After every layout, after a style switch and when you drop a node, each edge label takes the nearest free place along its own edge, the labels with the least room first.
- Where its edge has no free place, the label is tucked away. It shows while its edge is hovered or selected.
- **On short edges that is many labels.** At Stratified's default settings, 69% of these graphs' edge labels are tucked. A label turned with a vertical edge is about 90 px long, and Stratified's levels are 34 px apart. At their defaults Dagre tucks 16%, Tree 3%, Grid 31%, Circle 0%, Concentric 23% and Force 32%.

**Panels**

- After every layout and on **Fit**, the drawing is fitted into the part of the canvas that the Legend, the Prefixes and the minimap leave free. That is where they are now, including where you dragged them.
- Changing the layout shows the Legend and the Prefixes before it fits, so a panel you had closed does not come back over the drawing.
- **A page opens fitted around them too.** The first layout fitted the drawing before the Legend, the Prefixes and the minimap were built: OntoBoard's BFO pattern opened with the Legend over its last node. The opening focus on the most connected node, for graphs of more than 30 nodes, and its **Show All** fit around them as well.

### Fixed — exported pictures did not look like the page

Reported: in a downloaded PNG, the Legend and the Prefixes came out small, or not as the page shows them.

- **The PNG was the whole drawing at twice its own size and more,** with the boxes at their page size in a margin below it. The further the page showed the drawing zoomed out, the smaller the boxes came out against it. The SVG put them below the canvas too.
- **Both are now the canvas as the page shows it,** with the Legend and the Prefixes where they lie on it, at one scale. A drawing cut by the canvas's edge, or with something under a panel, is fitted around the panels first, as **Fit** does, and your own view comes back after. The minimap is not drawn.
- The PNG's long edge is near 3,000 px, with the drawing in it at no less than twice its own size, within the browser's canvas limits.
- **A box ends just below its last row.** The Legend's box was drawn by a formula that ended it 48 px below its last row.
- **The Legend shows each kind's own colour.** It took a kind's colour from the last node of that kind. When that node was a folded Stratified tile, classes were pale blue in the Legend of every export, and on the page once its Legend was built again.
- **The SVG's Legend draws every kind's icon as the page does.** It drew none for object properties or class expressions.

### Fixed — the playground and Update graph drew a label twice ([#10](https://github.com/ISE-FIZKarlsruhe/ontoink/issues/10))

0.8.1's notes said a label is drawn once and named the playground. That fix was in the Python builder only. The playground and *Update graph* build their graph in the browser, and still drew every `rdfs:label` as a literal beside its node: "Alice", "Bob" and "Acme Corp" twice each.

They now draw a label once too. A fence's `predicates: {show_label_triples: true}` now reaches the page, so *Update graph* also draws the triples when the fence asks for them.

### Added — which OntoInk drew the graph

Each graph's toolbar ends with a muted *OntoInk 0.8.2*, which links to that version's release notes. It shows in the playground, in the examples and on every page.

### Added — an example of the Semantic Farm prefix advice

*Examples → Semantic Farm Prefixes* draws a water sample whose prefixes carry the Semantic Farm's advice in the prefix legend: `rdfs:` under `https`, `terms:` and `chebi:`.

### Compatibility

- An edge label may sit elsewhere along its edge, or be hidden until its edge is hovered or selected. The rules that draw this are added to every style preset, and the edge's data carries it: `oiLabelMx`, `oiLabelMy`, `oiLabelTucked` and `oiLabelPeek`.
- A fitted drawing leaves room for the panels, so it may be a little smaller than before.
- A PNG or SVG export is the canvas as shown, with the Legend and the Prefixes on it, not the whole drawing with the boxes below. `ontoink.exportPNG(id, scale)` still takes a scale, now of the canvas.
- The parse result has `showLabelTriples` when a fence asks for label triples.

### Tests

87 new tests:
- `tests/test_separate_overlaps.py` (19): the solver and the overlap removal under Node, and clusters and pins on a headless Cytoscape;
- `tests/test_edge_label_places.py` (21): the label placing under Node, and the rules that draw it on a headless Cytoscape;
- `tests/test_fit_around_panels.py` (15);
- `tests/test_export_like_the_page.py` (17): the export's scale, when it fits first, the boxes' heights and the Legend's colours;
- `tests/test_layout_label_sizes.py` (3), `tests/test_version_tag.py` (5) and `tests/test_playground_label_triples.py` (6), plus one in `tests/test_label_triples.py`.
