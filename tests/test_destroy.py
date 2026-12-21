"""ontoink.destroy(id): a page that switches graphs in one container leaks nothing.

Each mount used to leave document-level listeners behind (popup and overlay
dragging, the context menu and its keys), each holding the old diagram, and
the Cytoscape core and the side-store attribute stayed too. A viewer that
loads graph after graph into one panel grew with every switch. Mount listeners
now carry their container's AbortController signal, and destroy(id) aborts it,
destroys the core, clears the container and forgets the instance.
"""

from __future__ import annotations

import json
import shutil

import pytest

from tests.js_engine import ONTOINK_JS, extract_function, run_node

SOURCE = ONTOINK_JS.read_text(encoding="utf-8")

needs_node = pytest.mark.skipif(shutil.which("node") is None, reason="Node.js is not installed")


@needs_node
def test_destroy_releases_everything_a_mount_holds():
    script = "var _docAborts = {};\n" + extract_function(SOURCE, "_onDoc") + "\n" + \
        extract_function(SOURCE, "destroy") + """
    var calls = 0;
    var document = new EventTarget();
    var attrs = {"data-ontoink-side-store": "x", "data-ontoink-graph": "y"};
    var el = {id: "g1", innerHTML: "<div></div>",
              removeAttribute: function (k) { delete attrs[k]; },
              closest: function () { return el; }};
    document.getElementById = function (id) { return id === "g1" ? el : null; };
    var destroyed = false;
    var instances = {g1: {cy: {destroy: function () { destroyed = true; }}}};
    _onDoc("g1", "mousemove", function () { calls++; });     // by container id
    _onDoc(el, "mouseup", function () { calls++; });         // by an element inside it
    _onDoc("g1", "keydown", function () { calls++; });
    document.dispatchEvent(new Event("mousemove"));
    var before = calls;
    var ok = destroy("g1");
    ["mousemove", "mouseup", "keydown"].forEach(function (t) { document.dispatchEvent(new Event(t)); });
    console.log(JSON.stringify({before: before, after: calls, ok: ok, destroyed: destroyed,
      inst: "g1" in instances, attrs: Object.keys(attrs), html: el.innerHTML,
      again: destroy("nope")}));
    """
    proc = run_node(script)
    assert proc.returncode == 0, proc.stderr
    assert json.loads(proc.stdout) == {"before": 1, "after": 1, "ok": True, "destroyed": True,
                                       "inst": False, "attrs": [], "html": "", "again": False}


def test_mount_listeners_go_through_onDoc():
    for name in ("makePopupDraggable", "makeDraggable", "wireSelectionUX"):
        body = extract_function(SOURCE, name)
        assert "document.addEventListener(" not in body, name
        assert "_onDoc(" in body, name


def test_destroy_is_exported():
    assert "destroy: destroy," in SOURCE
