## OntoInk 0.8.0

Large ontologies become readable, and a view you set up survives a refresh. This release started from [#7](https://github.com/ISE-FIZKarlsruhe/ontoink/issues/7): TaDiRAH, a SKOS vocabulary of only 168 concepts, rendered 1.4 million pixels wide.

### Fixed — #7, and why re-running Dagre was not enough

**Measured cause:**
- The parser emits one node per literal value, so TaDiRAH's 168 concepts became 7,992 nodes, 7,778 of them literals (5,915 are `dc:contributor` values).
- Dagre laid all of them out, twice: in the Cytoscape constructor, and again after namespace grouping.
- Only then did the level of detail hide the literals, and nothing laid the survivors out again.
- At L2 the 46 visible nodes spanned 1,418,910 × 395 px. Fit needed zoom 0.0006 against a fixed floor of 0.05, so most of the drawing could never be reached.

**What changed:**
- Every render path constructs with `preset` and runs a single layout after clustering and visibility settle, on the visible subgraph only.
- The zoom floor lowers itself when a drawing needs it.
- Expanding a namespace group no longer drops its members into a √n grid.
- Query-string IRIs (`…/index.php?tema=10&/discovering`) no longer form a namespace each.
- Literal-heavy graphs that are otherwise modest open without their literals.

**Re-running Dagre on just the 215 visible nodes still gives 33,031 × 1,093 px.** Any layered layout puts all 123 depth-2 concepts on one rank, so the real fix needed a different layout.

### Added — the Stratified layout

`layout: stratified`, and the default from 500 nodes up. It has three parts:

1. **Sibling blocks shaped to the screen.** Children stack into short columns under their parent, and child blocks wrap into rows. The row width is searched so the whole drawing fits the canvas, and parents stay above their children.
2. **Two bands.** Classes (T-Box) sit above instances (A-Box), and each instance forest hangs under its most specific class. A class's slot widens to its instance block, and blocks are placed by skyline, so nothing overlaps by construction.
3. **A readability budget.** Subtrees that would render below a floor (9 px by default) fold into tiles, such as *contentAnalysis ▸ 4 narrower · 231 values*.
   - Tiles unfold breadth-first.
   - Attached literal values and mapping IRIs fold before structure, so a concept's 46 values never keep the concept itself closed.
   - Clicking a tile opens one level in place without re-folding anything else; right-click folds a subtree.

Which predicates count as hierarchy is a setting. The default is `rdfs:subClassOf, skos:broader, ^skos:narrower`, so SKOS vocabularies are laid out as hierarchies, not as networks.

**On TaDiRAH,** the result fits a 1,400 px canvas with zero overlaps and labels at a readable size. It opens in under ten seconds; before, the page was still blocked when a 30-second load timeout expired.

The core, `_sbLayout`, is a pure function — no Cytoscape, no DOM — and is tested under Node.

### Added — Show checklist, layout settings, saved views

- **Show ▾** replaces the LOD dropdown. It has one checkbox per kind, with counts:
  - classes, hierarchy, instances
  - object properties, `rdf:type`, annotation properties
  - data properties & literals
  - OWL restrictions, SHACL, inferred

  L0–L6 remain as presets, and predicate-level `hide_at_level` policies still apply.
- **⚙** next to the layout picker holds every layout's settings, applied as you change them, with a Reset.
- **Saved views.**
  - A view records what is shown, the layout and its settings, the nodes you dragged or arranged (kept per layout), folded tiles, grouping, the style preset and the viewport.
  - It is remembered per page, graph and ontology version in your browser.
  - **Save view** and **Load view** move it as a `.ontoink-view.json` file, warning when it was saved for a different version of the ontology. **Reset view** forgets it.
- **New fence keys.** `view:` ships a view with your documentation, and `layout:` and `lod:` choose the first layout and level.

The controls are added by the runtime to every toolbar — fences, `ontoink.embed()`, the playground and the tool pages — so no page markup changes.

### Fixed — dropdown items vanished under the mouse

Options were painted white so the list stayed readable under a dark site theme. The browser's hover highlight keeps that background but uses white text, so the hovered item disappeared. The selects now ask for a light colour scheme instead.

### Upgrading

- **The LOD dropdown is now Show ▾.** `ontoink.setLodLevel()` still works.
- **Graphs of 500+ nodes open with Stratified and ungrouped.** Tick **Group** for namespace groups; build-time Leiden clusters are unaffected. `layout: dagre` restores the old default per fence.
- **The whole-graph position cache is gone.** Positions saved by earlier versions (`ontoink.pos.*` in localStorage) are ignored. Nodes you move from now on are kept by the saved view.
- **New public API:** `toggleShow`, `applyShowPreset`, `setLayoutParam`, `resetLayoutParams`, `relayout`, `saveView`, `loadView`, `resetView`, `getView`, `foldNode`, `unfoldNode`, `stratifiedLayout`, `layoutSpecs`.

### Tests

- `tests/test_stratified_layout.py` has 16 cases on the layout core: no overlaps, parents above children, T-Box above A-Box, viewport fit, determinism under shuffled input, cycles, satellites, folding, the readability budget, one-level opening and in-place opening.
- `tests/test_fence.py` adds the `view:`, `layout:` and `lod:` keys.
- The runtime was also checked in a headless browser on TaDiRAH, a synthetic OWL ontology (85 classes, 400 instances), a small example and every demo page.

Full suite: 357 passed, 4 skipped.
