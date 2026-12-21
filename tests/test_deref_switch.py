"""A site can turn off ontoink's look-ups of namespace ontologies.

After every mount, ontoink fetches each namespace's site (a /health check, a
registry, the namespace IRI itself) to enrich the popup's "More…" panel. That
sends every reader's IP address to dozens of third-party sites, and the
drawing does not depend on it. A site turns it off three ways:

* globally: the plugin option ``deref: false`` writes ``window.ONTOINK_DEREF = false``;
* per diagram: the fence key ``deref: false``, or ``ontoink.embed(el, {deref: false})``,
  both put ``data-deref="false"`` on the container;
* per graph: ``"deref": false`` in the graph JSON.

The default stays on.
"""

from __future__ import annotations

import json
import shutil

import pytest

from tests.js_engine import ONTOINK_JS, extract_function, run_node

SOURCE = ONTOINK_JS.read_text(encoding="utf-8")

needs_node = pytest.mark.skipif(shutil.which("node") is None, reason="Node.js is not installed")


@needs_node
def test_deref_allowed_honours_the_three_switches():
    script = extract_function(SOURCE, "derefAllowed") + """
    function el(attr) {
      return {getAttribute: function (k) { return k === "data-deref" ? attr : null; },
              closest: function () { return this; }};
    }
    function inst(attr, data) {
      return {data: data || {}, cy: {container: function () { return el(attr); }}};
    }
    var out = [];
    var window = {};
    out.push(derefAllowed(inst(null)));                       // nothing set: on
    window.ONTOINK_DEREF = false;
    out.push(derefAllowed(inst(null)));                       // global switch
    window = {};
    out.push(derefAllowed(inst("false")));                    // container attribute
    out.push(derefAllowed(inst(null, {deref: false})));       // graph JSON
    out.push(derefAllowed(null, el("false")));                // an element without an instance
    out.push(derefAllowed(null, el(null)));
    console.log(JSON.stringify(out));
    """
    proc = run_node(script)
    assert proc.returncode == 0, proc.stderr
    assert json.loads(proc.stdout) == [True, False, False, False, False, True]


def test_lookups_start_with_the_switch():
    for name in ("autoDerefNamespaces", "derefIriRemote"):
        body = extract_function(SOURCE, name)
        assert "derefAllowed(" in body, name
        first_fetch = min((i for i in (body.find("fetch"), body.find("fetchOntology")) if i >= 0),
                          default=len(body))
        assert body.index("derefAllowed(") < first_fetch, name


def test_the_popup_offers_no_web_fetch_when_off():
    body = extract_function(SOURCE, "derefIri")
    assert "derefAllowed(" in body
    # the "Fetch from web" button and the automatic fallback both depend on it
    assert body.index("derefAllowed(") < body.index("Fetch from web")


def test_embed_passes_the_option_to_the_container():
    body = extract_function(SOURCE, "embed")
    assert "data-deref" in body and "deref === false" in body


def test_fence_deref_key_reaches_the_container(monkeypatch):
    from pathlib import Path

    from ontoink.fence import render_ontoink, reset_counter

    monkeypatch.setenv("ONTOINK_REASONER", "none")
    reset_counter()
    render_ontoink.docs_dir = str(Path(__file__).parent)
    html = render_ontoink("source: fixtures/sample-data.ttl\nderef: false\n", "ontoink", "ontoink", {}, None)
    assert 'data-deref="false"' in html
    html = render_ontoink("source: fixtures/sample-data.ttl\n", "ontoink", "ontoink", {}, None)
    assert "data-deref" not in html


def test_plugin_deref_option_writes_the_global(tmp_path, monkeypatch):
    from tests.test_plugin import build_site, index_html

    monkeypatch.setenv("ONTOINK_REASONER", "none")
    page = "```ontoink\nsource: onto.ttl\n```\n"
    # the assignment the plugin injects, not the identifier: ontoink.js reads
    # window.ONTOINK_DEREF itself and is inlined verbatim into every page
    off = index_html(build_site(tmp_path / "off", page, {"deref": False}))
    assert "window.ONTOINK_DEREF=false;" in off
    on = index_html(build_site(tmp_path / "on", page))
    assert "window.ONTOINK_DEREF=false;" not in on
