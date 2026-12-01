from unittest import mock

import pytest

import ckan.plugins.toolkit as tk
from ckan import model
from ckan.tests import factories

from ckanext.hierarchy import helpers


def _make_child(child, parent):
    model.Session.add(
        model.Member(group=model.Group.get(child["id"]), table_id=parent["id"], table_name="group", capacity="parent")
    )
    model.Session.commit()


@pytest.fixture
def tree():
    """org-b and org-a at the top (A has children), A1 and A2 under A, A1a under A1."""
    a = factories.Organization(name="org-a", title="A", extras=[{"key": "longname", "value": "Long A"}])
    b = factories.Organization(name="org-b", title="B")
    a2 = factories.Organization(name="a2", title="A2")
    a1 = factories.Organization(name="a1", title="A1")
    a1a = factories.Organization(name="a1a", title="A1a")
    _make_child(a1, a)
    _make_child(a2, a)
    _make_child(a1a, a1)
    return {"a": a, "b": b, "a1": a1, "a2": a2, "a1a": a1a}


@pytest.mark.usefixtures("clean_db")
class TestGroupTreeLevel:
    def test_top_level(self, tree):
        nodes = helpers.group_tree_level("organization")
        assert [(n["name"], n["has_children"]) for n in nodes] == [("org-a", True), ("org-b", False)]
        assert nodes[0]["longname"] == "Long A"
        assert nodes[1]["longname"] == ""

    def test_children(self, tree):
        nodes = helpers.group_tree_level("organization", tree["a"]["id"])
        assert [(n["name"], n["has_children"]) for n in nodes] == [("a1", True), ("a2", False)]

    def test_leaf(self, tree):
        assert helpers.group_tree_level("organization", tree["a2"]["id"]) == []

    def test_deleted_child_is_ignored(self, tree):
        tk.get_action("organization_delete")({"ignore_auth": True}, {"id": "a1a"})
        nodes = helpers.group_tree_level("organization", tree["a"]["id"])
        assert [(n["name"], n["has_children"]) for n in nodes] == [("a1", False), ("a2", False)]

    def test_other_type_is_ignored(self, tree):
        factories.Group(name="some-group")
        assert [n["name"] for n in helpers.group_tree_level("organization")] == ["org-a", "org-b"]
        assert [n["name"] for n in helpers.group_tree_level("group")] == ["some-group"]

    def test_does_not_query_search_index(self, tree):
        with mock.patch("ckan.lib.search.query.PackageSearchQuery.run") as run:
            helpers.group_tree_level("organization")
            helpers.group_tree_level("organization", tree["a"]["id"])
        run.assert_not_called()


@pytest.mark.usefixtures("clean_db", "with_plugins")
class TestChildrenView:
    def test_children(self, tree, app):
        body = app.get(tk.h.url_for("hierarchy.children", id=tree["a"]["id"])).body
        assert 'id="node_a1"' in body
        assert 'id="node_a2"' in body
        assert 'id="node_a1a"' not in body
        # a1 has children, so it can be opened; a2 is a plain link
        assert tk.h.url_for("hierarchy.children", id=tree["a1"]["id"]) in body
        assert 'href="/organization/a2"' in body

    def test_by_name(self, tree, app):
        body = app.get(tk.h.url_for("hierarchy.children", id="org-a")).body
        assert 'id="node_a1"' in body

    def test_longnames(self, tree, app):
        _make_child(
            factories.Organization(name="org-c", title="C", extras=[{"key": "longname", "value": "Long C"}]), tree["b"]
        )
        url = tk.h.url_for("hierarchy.children", id="org-b")
        assert "Long C (C)" not in app.get(url).body
        assert "Long C (C)" in app.get(url, query_string={"longnames": "1"}).body

    def test_not_found(self, app):
        app.get(tk.h.url_for("hierarchy.children", id="not-there"), status=404)


@pytest.mark.usefixtures("clean_db", "with_plugins", "with_request_context")
class TestLazyTreeSnippet:
    def test_renders_top_level_only(self, tree):
        html = tk.render_snippet(
            "hierarchy/snippets/lazy_tree.html", {"group_type": "organization", "use_longnames": True}
        )
        assert 'id="node_org-a"' in html
        assert 'id="node_org-b"' in html
        assert 'id="node_a1"' not in html
        assert "Long A (A)" in html
        assert 'hx-trigger="toggle once"' in html
        assert tk.h.url_for("hierarchy.children", id=tree["a"]["id"], longnames=1) in html
