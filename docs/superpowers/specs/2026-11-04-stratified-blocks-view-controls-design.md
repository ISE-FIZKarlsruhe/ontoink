# Stratified Blocks layout, Show checklist and saved views

Status: approved 2026-11-04 ("perfect, implement them, don't focus on paper").
Origin: GitHub issue #7 (TaDiRAH SKOS vocabulary renders 1.4 million px wide).

## Why

Large ontologies are unreadable in OntoInk today, and every customisation is lost on refresh.

- **#7 root cause.** The parser emits one node per literal triple. TaDiRAH's 168 concepts become 7,992 nodes, 7,778 of them literals. Dagre lays out all of them before level-of-detail (LOD) hides the literals, and `setLodLevel` only runs `preset`. As a result, L2's 46 visible nodes span 1,418,910 × 395 px, and Fit cannot reach them because `minZoom` is 0.05.
- **Re-layout alone is not enough.** Dagre on only the 215 visible nodes still gives 33,031 × 1,093 px (30:1). Any layering puts all 123 depth-2 concepts on one rank.
- **Users cannot keep a view.** They cannot hide just instances or just data properties, cannot tune a layout, and lose everything on refresh.

## Goals

1. **Show checklist.** Independent show/hide per category: Classes, Hierarchy (subClassOf), Instances, Object properties, rdf:type, Data properties & literals, OWL restrictions, SHACL, Inferred. Each row shows its count. The old L0–L6 levels remain as one-click presets.
2. **Layout settings.** A ⚙ next to the layout picker opens the current algorithm's own parameters. Changes apply live; Reset restores defaults.
3. **Saved views.**
   - A view = what is shown, the algorithm and its parameters, the nodes the user dragged ("pinned"), folded/unfolded subtrees, style preset and viewport.
   - It is remembered per page and graph in `localStorage`, so a refresh keeps it.
   - **Save view** downloads `<name>.ontoink-view.json`; **Load view** uploads one. A fingerprint warns when the ontology changed.
   - MkDocs authors can ship a default with the fence key `view: path/to/file.json`.
   - **Reset view** clears the local copy.
4. **Stratified Blocks layout** (new algorithm, value `stratified`):
   1. *Sibling blocks shaped to the screen.* Hierarchy children stack into short columns under their parent, and child blocks wrap into rows. A global row-width limit is searched so the whole drawing best fits the target aspect ratio (default: the canvas). Depth reads top to bottom.
   2. *Coupled bands.* The T-Box (classes, layered by the hierarchy) sits above the A-Box. Each instance forest is anchored under its most specific visible class. A class's width in the T-Box is inflated to its instance block's width. A-Box blocks are placed by skyline packing at their class's x, so nothing overlaps.
   3. *Readability budget.* If labels would render below a floor (default 9 px) at fit-to-screen, subtrees fold into tiles. A tile is the root node with "▸ · N hidden", unfolded breadth-first until the budget is spent. Tapping a tile unfolds it, re-runs the layout with the same row width, and animates the change. Folded descendants are `display: none`, so they also drop out of PNG/SVG export.
5. **Issue #7 fixes, independent of the algorithm.**
   - Big graphs are constructed with `preset`, and the first layout runs after LOD and clustering settle, on visible elements only.
   - `_autoClusterByNamespace` no longer lays out during init.
   - Changing visibility re-runs the layout.
   - Expanding or collapsing a namespace group re-runs the layout instead of dropping members into a √n grid.
   - The minimum zoom lowers itself so Fit always reaches every node.
   - Literal-heavy big graphs open with data properties & literals hidden.

## Non-goals

- Paper work: the novelty check, the benchmark corpus and a user study.
- Changing how the parser emits literal nodes. Folding literals into badges is a separate change.
- New layout libraries (ELK, fCoSE). Everything here is in-house JavaScript with no dependencies.

## Decisions (user)

- Controls go in the toolbar (mockup option A), not a docked panel.
- A saved view = recipe + pinned nodes, not every coordinate. Everything else is recomputed, so a view survives small ontology edits.
- All three Stratified Blocks parts ship together.

## Decisions (builder's call)

- **The controls are injected by JavaScript at instance init** (`_installViewControls`), not added to the eight duplicated toolbar copies. It finds `.ov-layout-select` and the LOD `<select>` inside the container. The LOD select stays in the DOM, hidden, so existing code that syncs it keeps working.
- **Visibility = LOD floor ≤ level AND category enabled.** Ticking a category raises the level to that category's introduction level, so predicate-level `hide_at_level` policies still apply.
- **Default algorithm.** Small graphs (< 500 nodes) keep Dagre, for parity with existing docs. Graphs at or above 500 nodes default to Stratified Blocks.
- **Hierarchy predicates** are a parameter (CURIEs; a `^` prefix means the subject is the parent). Default: `rdfs:subClassOf, skos:broader, ^skos:narrower`.
- **Unparented, untyped nodes** (e.g. TaDiRAH's legacy closeMatch IRIs) attach as satellites under their first placed neighbour instead of floating away.
- **Compound nodes** (cluster hulls) are laid out recursively as one sized block.
- **The old whole-graph position cache** is no longer applied when a saved view exists. Pinned nodes replace it.
- **Namespace derivation** cuts at `?` before splitting at `/`/`#`, so query-string IRIs share a namespace.

## Decisions made while building (from the browser checks)

- **Visibility is read from `style('display')`, not `ele.visible()`.** Cytoscape keeps answering "hidden" for an element whose `display: none` class was just removed, so layouts after a fold skipped most of the graph (`_shown`).
- **Tiles are laid out twice.**
  - The first pass decides the folds, using a font-sized estimate of a tile (15 × font wide, +1.6 × font tall).
  - The tiles are then labelled and measured, and a second pass with the same folds re-searches the row width.
- **The budget is binary-searched, not just shrunk,** so no more is folded than the floor requires.
- **Satellites fold before structure.** Literal values and untyped neighbours (TaDiRAH's mapping IRIs) are second-tier: a concept shows "▸ 46 values" rather than staying closed.
- **Opening or folding by hand freezes the current folds** (`manualFolds`), so only that tile changes. Opening reveals one level (`stepOpen`), and its children arrive folded. Show changes and setting changes return to the automatic budget.
- **Tiles keep their place among their siblings,** so opening one replaces it in place.
- **Pins are kept per layout** (`pinnedByLayout`): a position in Dagre's space means nothing in Stratified's. `pinned` in the file is the current layout's pins.
- **Recipe changes are written to `localStorage` at once.** Only pan and zoom are debounced, and pending writes flush on `pagehide`.
- **A-Box blocks may land beside an earlier block** when that is higher than straight below, scored as height + ½ · distance from the class. A small block (a concept scheme) is not pushed under a wide one.
- **The "Focused on … (most connected)" dimming is skipped** under Stratified and when a saved view restored the viewport.
- **The whole-graph position cache was removed**, not just bypassed.

## Testing

- Node unit tests for the pure layout core: no overlaps, parents above children, T-Box above A-Box, aspect near target, determinism, folding.
- Pytest: the fence `view:` key and toolbar markup.
- A headless-browser check on TaDiRAH: fit scale, overlaps, Show toggles, Save/Load round trip.
