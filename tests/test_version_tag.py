"""Each graph says which OntoInk drew it, at the right of its toolbar.

Asked for so that a reader can tell which version they are looking at - in the playground, in the
examples, on every page. The version is the one plugin.py stamps on the page as
`window.ONTOINK_VERSION`, from `ontoink.__version__`; it links to that version's release notes.
"""
from __future__ import annotations

import json
import shutil

import pytest

from .js_engine import ONTOINK_JS, extract_function, run_node

pytestmark = pytest.mark.skipif(shutil.which("node") is None, reason="Node.js is not installed")


@pytest.fixture(scope="module")
def source() -> str:
    return ONTOINK_JS.read_text(encoding="utf-8")


def tag(source: str, version) -> str:
    proc = run_node(extract_function(source, "_versionTagHtml")
                    + "\nconsole.log(JSON.stringify(_versionTagHtml(" + json.dumps(version) + ")));")
    assert proc.returncode == 0, proc.stderr
    return json.loads(proc.stdout)


def test_the_tag_names_the_version_and_links_its_release_notes(source):
    html = tag(source, "0.8.2")

    assert ">OntoInk 0.8.2</a>" in html
    assert 'href="https://github.com/ISE-FIZKarlsruhe/ontoink/releases/tag/v0.8.2"' in html
    assert 'class="ov-version"' in html


def test_no_version_no_tag(source):
    assert tag(source, "") == ""
    assert tag(source, None) == ""


def test_only_a_version_is_written_into_the_page(source):
    assert tag(source, '0.8.2"><script>alert(1)</script>') == ""


def test_every_graph_is_stamped_once(source):
    script = (extract_function(source, "_versionTagHtml") + "\n" + extract_function(source, "_stampVersion") + """
var inserted = [];
var bar = { querySelector: function () { return inserted.length ? {} : null; },
            insertAdjacentHTML: function (where, html) { inserted.push([where, html]); } };
var document = { getElementById: function () { return { querySelector: function () { return bar; } }; } };
var window = { ONTOINK_VERSION: "0.8.2" };
_stampVersion("g");
_stampVersion("g");
console.log(JSON.stringify(inserted));
""")
    proc = run_node(script)
    assert proc.returncode == 0, proc.stderr
    inserted = json.loads(proc.stdout)

    assert len(inserted) == 1
    assert inserted[0][0] == "beforeend"
    assert "OntoInk 0.8.2" in inserted[0][1]


def test_each_graph_is_stamped_as_it_starts(source):
    # _bootView starts the fence graphs, the playground and the embeds alike.
    assert "_stampVersion(id);" in extract_function(source, "_bootView")
